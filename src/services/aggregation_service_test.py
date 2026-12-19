import copy
import pytest
from src.services.aggregation_service import AggregationService
from web.test.mocks.configs import TEMPLATE_NOTA_CORRETAGEM


@pytest.fixture
def svc():
    return AggregationService()


@pytest.fixture
def nota_config():
    return copy.deepcopy(TEMPLATE_NOTA_CORRETAGEM["output_config"])


# ---------------------------------------------------------------------------
# weighted_avg / valor_media — usando o TEMPLATE_NOTA_CORRETAGEM (configs.py)
# ---------------------------------------------------------------------------

def test_weighted_avg_valor_media(svc, nota_config):
    items = [
        {"data": "02/12/2026", "ativo": "AXIA3", "valor_unitario": 49.87, "quantidade": 3, "valor_total": -149.61},
        {"data": "02/12/2026", "ativo": "AXIA3", "valor_unitario": 49.91, "quantidade": 1, "valor_total": -49.91},
        {"data": "02/12/2026", "ativo": "AXIA3", "valor_unitario": 49.91, "quantidade": 1, "valor_total": -49.91},
    ]
    result = svc.aggregate(items, nota_config["columns"], nota_config["group_by"])
    assert len(result) == 1
    g = result[0]
    assert g["ativo"] == "AXIA3"
    assert g["data"] == "02/12/2026"
    assert g["quantidade"] == 5
    assert round(g["valor_total"], 2) == -249.43
    assert round(g["valor_media"], 4) == 49.886
    assert "_count" not in g
    assert "valor_unitario" not in g  # não herdado (não está em columns)


def test_weighted_avg_venda_quantidade_negativa(svc, nota_config):
    items = [
        {"data": "02/09/2026", "ativo": "VALE3", "valor_total": 320.0, "quantidade": -4},
    ]
    result = svc.aggregate(items, nota_config["columns"], nota_config["group_by"])
    assert round(result[0]["valor_media"], 4) == 80.0  # 320 / -4 = -80 → abs → 80


def test_weighted_avg_sem_abs_mantem_sinal(svc, nota_config):
    """Sem abs no weighted_avg, o resultado mantém o sinal (comportamento matemático puro)."""
    cfg = copy.deepcopy(nota_config)
    # remove o "abs" do weighted_avg (replace no campo que muda)
    for col in cfg["columns"]:
        if col.get("aggregation", {}).get("operation") == "weighted_avg":
            col["aggregation"].pop("abs", None)
    items = [
        {"data": "02/09/2026", "ativo": "VALE3", "valor_total": 320.0, "quantidade": -4},
    ]
    result = svc.aggregate(items, cfg["columns"], cfg["group_by"])
    assert round(result[0]["valor_media"], 4) == -80.0  # 320 / -4 = -80 (sem abs)


# ---------------------------------------------------------------------------
# sum — default target_field (key) e target_field explícito
# ---------------------------------------------------------------------------

def test_sum_default_target_field(svc):
    items = [
        {"data": "01/10/2026", "ativo": "PETR4", "quantidade": 1},
        {"data": "01/10/2026", "ativo": "PETR4", "quantidade": 2},
    ]
    columns = [
        {"key": "data", "type": "string"},
        {"key": "ativo", "type": "string"},
        {"key": "quantidade", "type": "integer", "aggregation": {"operation": "sum"}},
    ]
    result = svc.aggregate(items, columns, ["data", "ativo"])
    assert result[0]["quantidade"] == 3


def test_sum_explicit_target_field(svc):
    items = [
        {"data": "01/10/2026", "ativo": "PETR4", "valor_total": 10.0},
        {"data": "01/10/2026", "ativo": "PETR4", "valor_total": 20.0},
    ]
    columns = [
        {"key": "data", "type": "string"},
        {"key": "ativo", "type": "string"},
        {"key": "total", "type": "float",
         "aggregation": {"operation": "sum", "target_field": "valor_total"}},
    ]
    result = svc.aggregate(items, columns, ["data", "ativo"])
    assert result[0]["total"] == 30.0


# ---------------------------------------------------------------------------
# first / last / avg — usa o nota_config com replace no campo que muda
# ---------------------------------------------------------------------------

def test_first_last_avg(svc, nota_config):
    # Adiciona as colunas first/last/avg (preco com sum para o avg funcionar)
    cfg = copy.deepcopy(nota_config)
    cfg["columns"] = [
        {"key": "data", "type": "string"},
        {"key": "ativo", "type": "string"},
        {"key": "preco", "type": "float", "aggregation": {"operation": "sum"}},
        {"key": "primeiro", "type": "float",
         "aggregation": {"operation": "first", "target_field": "preco"}},
        {"key": "ultimo", "type": "float",
         "aggregation": {"operation": "last", "target_field": "preco"}},
        {"key": "media", "type": "float", "decimals": 2,
         "aggregation": {"operation": "avg", "target_field": "preco", "decimals": 2}},
    ]
    items = [
        {"data": "02/09/2026", "ativo": "VALE3", "preco": 80.0},
        {"data": "02/09/2026", "ativo": "VALE3", "preco": 100.0},
    ]
    result = svc.aggregate(items, cfg["columns"], cfg["group_by"])
    g = result[0]
    assert g["primeiro"] == 80.0
    assert g["ultimo"] == 100.0
    assert g["media"] == 90.0


# ---------------------------------------------------------------------------
# min / max / count — colunas inline (não cobertas pelo TEMPLATE_NOTA_CORRETAGEM)
# ---------------------------------------------------------------------------

def test_min_max(svc):
    items = [
        {"data": "01/01/2026", "ativo": "X", "v": 5.0},
        {"data": "01/01/2026", "ativo": "X", "v": -2.0},
        {"data": "01/01/2026", "ativo": "X", "v": 10.0},
    ]
    columns = [
        {"key": "data", "type": "string"},
        {"key": "ativo", "type": "string"},
        {"key": "minimo", "type": "float",
         "aggregation": {"operation": "min", "target_field": "v"}},
        {"key": "maximo", "type": "float",
         "aggregation": {"operation": "max", "target_field": "v"}},
    ]
    result = svc.aggregate(items, columns, ["data", "ativo"])
    assert result[0]["minimo"] == -2.0
    assert result[0]["maximo"] == 10.0


def test_count(svc):
    items = [
        {"data": "01/01/2026", "ativo": "X"},
        {"data": "01/01/2026", "ativo": "X"},
        {"data": "01/01/2026", "ativo": "X"},
    ]
    columns = [
        {"key": "data", "type": "string"},
        {"key": "ativo", "type": "string"},
        {"key": "n", "type": "integer", "aggregation": {"operation": "count"}},
    ]
    result = svc.aggregate(items, columns, ["data", "ativo"])
    assert result[0]["n"] == 3


# ---------------------------------------------------------------------------
# validações — usando nota_config + replace no campo que muda
# ---------------------------------------------------------------------------

def test_group_by_obrigatorio_com_aggregation(svc):
    items = [{"data": "01/01/2026", "ativo": "X", "q": 1}]
    columns = [
        {"key": "data", "type": "string"},
        {"key": "ativo", "type": "string"},
        {"key": "q", "type": "integer", "aggregation": {"operation": "sum"}},
    ]
    with pytest.raises(ValueError, match="group_by é obrigatório"):
        svc.aggregate(items, columns, [])


def test_coluna_sem_aggregation_fora_do_group_by(svc, nota_config):
    # Adiciona coluna sem aggregation e fora do group_by ao columns do nota_config
    cfg = copy.deepcopy(nota_config)
    cfg["columns"].append({"key": "corretora", "type": "string"})
    items = [{"data": "01/01/2026", "ativo": "X", "corretora": "RICO"}]
    with pytest.raises(ValueError, match="não tem 'aggregation' e não está em 'group_by'"):
        svc.aggregate(items, cfg["columns"], cfg["group_by"])


def test_operacao_desconhecida(svc):
    items = [{"data": "01/01/2026", "ativo": "X", "v": 1}]
    columns = [
        {"key": "data", "type": "string"},
        {"key": "ativo", "type": "string"},
        {"key": "v", "type": "integer", "aggregation": {"operation": "inexistente"}},
    ]
    with pytest.raises(ValueError, match="Operação desconhecida"):
        svc.aggregate(items, columns, ["data", "ativo"])


def test_parametro_obrigatorio_ausente(svc):
    items = [{"data": "01/01/2026", "ativo": "X", "valor_total": 1, "quantidade": 1}]
    columns = [
        {"key": "data", "type": "string"},
        {"key": "ativo", "type": "string"},
        {"key": "valor_media", "type": "float",
         "aggregation": {"operation": "weighted_avg", "numerator": "valor_total"}},
    ]
    with pytest.raises(ValueError, match="exige os parâmetros"):
        svc.aggregate(items, columns, ["data", "ativo"])


# ---------------------------------------------------------------------------
# casos de borda
# ---------------------------------------------------------------------------

def test_sem_aggregation_retorna_items(svc):
    items = [{"data": "01/01/2026", "ativo": "X"}]
    columns = [
        {"key": "data", "type": "string"},
        {"key": "ativo", "type": "string"},
    ]
    result = svc.aggregate(items, columns, ["data", "ativo"])
    assert result == items


def test_items_vazio(svc):
    assert svc.aggregate([], [{"key": "x"}], ["x"]) == []


def test_item_nao_dict_ignorado(svc):
    items = [
        {"data": "01/01/2026", "ativo": "X", "q": 1},
        "lixo",
        {"data": "01/01/2026", "ativo": "X", "q": 2},
    ]
    columns = [
        {"key": "data", "type": "string"},
        {"key": "ativo", "type": "string"},
        {"key": "q", "type": "integer", "aggregation": {"operation": "sum"}},
    ]
    result = svc.aggregate(items, columns, ["data", "ativo"])
    assert result[0]["q"] == 3


def test_agrupamento_multiplos_grupos(svc):
    items = [
        {"data": "01/10/2026", "ativo": "PETR4", "q": 1},
        {"data": "01/10/2026", "ativo": "PETR4", "q": 2},
        {"data": "01/10/2026", "ativo": "VALE3", "q": 5},
        {"data": "02/10/2026", "ativo": "PETR4", "q": 3},
    ]
    columns = [
        {"key": "data", "type": "string"},
        {"key": "ativo", "type": "string"},
        {"key": "q", "type": "integer", "aggregation": {"operation": "sum"}},
    ]
    result = svc.aggregate(items, columns, ["data", "ativo"])
    by_key = {(r["data"], r["ativo"]): r["q"] for r in result}
    assert by_key[("01/10/2026", "PETR4")] == 3
    assert by_key[("01/10/2026", "VALE3")] == 5
    assert by_key[("02/10/2026", "PETR4")] == 3
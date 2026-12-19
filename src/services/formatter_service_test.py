import pytest
from unittest.mock import patch
from src.services.formatter_service import FormatterService
from web.test.mocks.configs import (
    MockConfigManager,
    TEMPLATE_NOTA_CORRETAGEM,
    TEMPLATE_VALIDACAO
)

@pytest.fixture
def formatter():
    return FormatterService(MockConfigManager(separator=","))


# --- TESTES DE REGRA DE SINAL ---

def test_apply_row_conditions_compra_venda(formatter):
    """
    Compra (D): valor_total negativo, quantidade positiva.
    Venda (C): valor_total positivo, quantidade negativa.
    """
    items = [
        {"ativo": "A", "d_c": "D", "valor_total": 100, "quantidade": 10},
        {"ativo": "B", "d_c": "C", "valor_total": 50, "quantidade": 5}
    ]
    
    rules = TEMPLATE_NOTA_CORRETAGEM["output_config"]["row_conditions"]
    result = formatter._apply_row_conditions(items, rules)
    
    # Compra: abs(100) = 100, depois * -1 = -100
    assert result[0]["valor_total"] == -100
    assert result[0]["quantidade"] == 10
    
    # Venda: abs(50) = 50, não inverte (d_c != D)
    assert result[1]["valor_total"] == 50
    assert result[1]["quantidade"] == -5


def test_apply_row_conditions_always_abs(formatter):
    """
    Testa o 'always: abs' quando o valor já vem negativo da IA.
    """
    items = [
        {"ativo": "A", "d_c": "D", "valor_total": -109.62, "quantidade": 2}
    ]
    
    rules = TEMPLATE_NOTA_CORRETAGEM["output_config"]["row_conditions"]
    result = formatter._apply_row_conditions(items, rules)
    
    # abs(-109.62) = 109.62, depois * -1 = -109.62
    assert result[0]["valor_total"] == -109.62
    assert result[0]["quantidade"] == 2


# --- TESTES DE AGRUPAMENTO ---

def test_aggregate_data_sum(formatter):
    items = [
        {"data": "01/01", "ativo": "A", "valor_total": -10, "quantidade": 1},
        {"data": "01/01", "ativo": "A", "valor_total": -20, "quantidade": 2},
        {"data": "02/01", "ativo": "A", "valor_total": -30, "quantidade": 3}
    ]
    config = TEMPLATE_NOTA_CORRETAGEM["output_config"]
    result = formatter._aggregate_data(items, config)
    assert len(result) == 2
    grupo_01 = next(i for i in result if i["data"] == "01/01")
    assert grupo_01["quantidade"] == 3
    assert grupo_01["valor_media"] == 10.0  # abs((-10-20)/3) = abs(-10) = 10


def test_aggregate_data_contrato_violado(formatter):
    """Testa se string na lista de itens levanta erro claro."""
    items = ["ativo", "data", "d_c"]
    config = TEMPLATE_NOTA_CORRETAGEM["output_config"]
    
    with pytest.raises(ValueError, match="Contrato violado"):
        formatter._aggregate_data(items, config)


# --- TESTES DE VALIDAÇÃO ---

def test_apply_validations_mark_error(formatter):
    items = [
        {"ativo": "ATIVO1", "valor_total": 150, "quantidade": 10},  # Vai falhar
        {"ativo": "ATIVO2", "valor_total": -50, "quantidade": 5}    # Vai passar
    ]
    
    validations = TEMPLATE_NOTA_CORRETAGEM["output_config"]["validations"]
    result, warnings = formatter._apply_validations(items, validations)
    
    assert result[0].get("aviso") == "Sinais invertidos (Verifique a IA)"
    assert "aviso" not in result[1]
    assert len(warnings) == 1


# --- TESTES DE FORMATAÇÃO ---

def test_format_table_numeric_format(formatter):
    items = [
        {"ativo": "A", "data": "01/01", "valor_media": 10.5, "quantidade": 2}
    ]
    columns = TEMPLATE_NOTA_CORRETAGEM["output_config"]["columns"]

    result = formatter._format_table(items, columns, ",")
    lines = result.split("\n")

    assert lines[0] == "ATIVO\tDATA\tVALOR UNITÁRIO\tQTD"
    assert "A" in lines[2]
    assert "10,50" in lines[2]
    assert "2" in lines[2]


# --- TESTE DE INTEGRAÇÃO ---

@patch('src.services.document_service.DocumentService.map_asset_name')
def test_format_data_integration(mock_map_asset, formatter):
    mock_map_asset.return_value = "PETR4"
    
    items = [
        {"corretora": "RICO", "ativo": "PETROBRAS", "data": "01/01", "d_c": "D", "valor_total": 100, "quantidade": 10, "valor_unitario": 10},
        {"corretora": "RICO", "ativo": "PETROBRAS", "data": "01/01", "d_c": "D", "valor_total": 200, "quantidade": 20, "valor_unitario": 10}
    ]
    
    result = formatter.format_data(items, TEMPLATE_NOTA_CORRETAGEM)
    
    assert "RICO" in result["data"]
    table = result["data"]["RICO"]
    assert "PETR4" in table
    assert "30" in table  # quantidade somada

def test_formatter_aggregate_delega_para_aggregation_service(formatter):
    """Verifica que o FormatterService delega a agregação ao AggregationService."""
    items = [
        {"data": "02/12/2026", "ativo": "AXIA3", "valor_total": -149.61, "quantidade": 3},
        {"data": "02/12/2026", "ativo": "AXIA3", "valor_total": -49.91, "quantidade": 1},
        {"data": "02/12/2026", "ativo": "AXIA3", "valor_total": -49.91, "quantidade": 1},
    ]
    output_config = {
        "group_by": ["data", "ativo"],
        "columns": [
            {"key": "data", "type": "string"},
            {"key": "ativo", "type": "string"},
            {"key": "quantidade", "type": "integer", "aggregation": {"operation": "sum"}},
            {"key": "valor_total", "type": "float", "aggregation": {"operation": "sum"}},
            {"key": "valor_media", "type": "float",
             "aggregation": {"operation": "weighted_avg", "numerator": "valor_total",
                             "denominator": "quantidade", "decimals": 4, "abs": True}},
        ],
    }
    result = formatter._aggregate_data(items, output_config)
    assert len(result) == 1
    g = result[0]
    assert g["quantidade"] == 5
    assert round(g["valor_total"], 2) == -249.43
    assert round(g["valor_media"], 4) == 49.886    
"""
Testes para isolar o erro 'NoneType' object is not subscriptable
no fluxo do FormatterService.format_data.

Hipóteses testadas:
  H1: _apply_validations recebe item com campo None (safe_vars falha)
  H2: _apply_validations recebe item=None na lista
  H3: _apply_map_asset_to_raw_items acessa item['ativo'] com item=None
  H4: _apply_transforms acessa item[chave] com item=None
  H5: _format_table acessa item[chave] com item=None
  H6: _aggregate_data retorna None em algum grupo
"""

import pytest
from unittest.mock import MagicMock, patch

from src.services.formatter_service import FormatterService


@pytest.fixture
def formatter():
    return FormatterService(MagicMock())


# --- H1: item com campo None no _apply_validations ---

def test_h1_validations_item_com_campo_none(formatter):
    """Item tem valor_total=None — o safe_vars deve ignorar (não causar NoneType)."""
    items = [
        {"ativo": "AXIA3", "data": "01/10/2026", "quantidade": 2,
         "valor_total": None, "valor_media": None, "corretora": "RICO"},
    ]
    validations = [
        {"condition": "(valor_total > 0 and quantidade > 0) or (valor_total < 0 and quantidade < 0)",
         "action": "mark_error", "message": "Sinais invertidos"}
    ]
    # Deve rodar sem exceção (o safe_vars ignora None)
    result, warnings = formatter._apply_validations(items, validations)
    assert isinstance(result, list)
    assert len(result) == 1


# --- H2: item=None na lista do _apply_validations ---

def test_h2_validations_item_none_na_lista(formatter):
    """items contém None — o for item in items deve falhar com NoneType."""
    items = [None]
    validations = [
        {"condition": "valor_total > 0", "action": "mark_error", "message": "x"}
    ]
    with pytest.raises(Exception) as exc_info:
        formatter._apply_validations(items, validations)
    # Se for NoneType, confirma H2
    print(f"H2 exception: {type(exc_info.value).__name__}: {exc_info.value}")


# --- H3: _apply_map_asset_to_raw_items com item=None ---

def test_h3_map_asset_item_none(formatter):
    """items contém None — o map_asset acessa item['ativo'] → NoneType."""
    items = [None]
    map_asset_cols = ["ativo"]
    with pytest.raises(Exception) as exc_info:
        formatter._apply_map_asset_to_raw_items(items, map_asset_cols)
    print(f"H3 exception: {type(exc_info.value).__name__}: {exc_info.value}")


# --- H4: _apply_transforms com item=None ---

def test_h4_transforms_item_none(formatter):
    """items contém None — o transform acessa item[chave] → NoneType."""
    items = [None]
    transforms = {"ativo": {"type": "map_asset"}}
    with pytest.raises(Exception) as exc_info:
        formatter._apply_transforms(items, transforms)
    print(f"H4 exception: {type(exc_info.value).__name__}: {exc_info.value}")


# --- H5: _format_table com item=None ---

def test_h5_format_table_item_none(formatter):
    """items contém None — o format_table acessa item.get(chave) → AttributeError."""
    items = [None]
    columns = [
        {"header": "ATIVO", "key": "ativo", "type": "string"},
        {"header": "QTD", "key": "quantidade", "type": "integer"},
    ]
    with pytest.raises(Exception) as exc_info:
        formatter._format_table(items, columns, ",")
    print(f"H5 exception: {type(exc_info.value).__name__}: {exc_info.value}")


# --- H6: _aggregate_data retorna None em algum grupo ---

def test_h6_aggregate_retorna_none(formatter):
    """Verifica se o AggregationService retorna None em algum grupo."""
    items = [
        {"data": "01/10/2026", "ativo": "AXIA3", "quantidade": 2,
         "valor_total": 109.62, "valor_unitario": 54.81},
        {"data": "01/10/2026", "ativo": "AXIA3", "quantidade": 1,
         "valor_total": 54.81, "valor_unitario": 54.81},
    ]
    output_config = {
        "group_by": ["data", "ativo"],
        "columns": [
            {"key": "data", "type": "string"},
            {"key": "ativo", "type": "string"},
            {"key": "quantidade", "type": "integer",
             "aggregation": {"operation": "sum"}},
            {"key": "valor_total", "type": "float",
             "aggregation": {"operation": "sum"}, "hidden": True},
            {"key": "valor_media", "type": "float", "decimals": 2,
             "aggregation": {"operation": "weighted_avg",
                             "numerator": "valor_total",
                             "denominator": "quantidade",
                             "decimals": 4, "abs": True}},
        ],
    }
    result = formatter._aggregate_data(items, output_config)
    assert len(result) == 1
    g = result[0]
    assert g is not None
    assert g["valor_total"] == 164.43
    assert g["quantidade"] == 3
    assert round(g["valor_media"], 4) == 54.81


# --- H7: fluxo completo (format_data) com os dados reais do log ---

def test_h7_format_data_fluxo_completo(formatter):
    """Reproduz o format_data com os itens do log (26 transações) e o output_config real."""
    items = [
        {"ativo": "AXIA ENERGIA ON NM", "data": "01/10/2026", "d_c": "D",
         "quantidade": 2, "valor_unitario": 54.81, "valor_total": 109.62, "corretora": "RICO"},
        {"ativo": "BBSEGURIDADE ON NM", "data": "01/10/2026", "d_c": "D",
         "quantidade": 1, "valor_unitario": 39.22, "valor_total": 39.22, "corretora": "RICO"},
        {"ativo": "CPFL ENERGIA ON NM", "data": "02/09/2026", "d_c": "C",
         "quantidade": 3, "valor_unitario": 45.8, "valor_total": 137.4, "corretora": "RICO"},
    ]
    output_config = {
        "array_key": "transacoes",
        "root_fields": ["corretora"],
        "group_by": ["data", "ativo"],
        "columns": [
            {"header": "ATIVO", "key": "ativo", "type": "string"},
            {"header": "DATA", "key": "data", "type": "string"},
            {"header": "VALOR UNITÁRIO", "key": "valor_media", "type": "float", "decimals": 2,
             "aggregation": {"operation": "weighted_avg", "numerator": "valor_total",
                             "denominator": "quantidade", "decimals": 4, "abs": True}},
            {"header": "QTD", "key": "quantidade", "type": "integer",
             "aggregation": {"operation": "sum"}},
            {"header": "VALOR TOTAL", "key": "valor_total", "type": "float", "decimals": 2,
             "aggregation": {"operation": "sum"}, "hidden": True},
        ],
        "row_conditions": {
            "quantidade": {"source": "d_c", "equals": "C", "action": "* -1"},
            "valor_total": {"always": {"action": "abs"}, "source": "d_c",
                            "equals": "D", "action": "* -1"},
        },
        "column_transforms": {"ativo": {"type": "map_asset"}},
        "validations": [
            {"condition": "(valor_total > 0 and quantidade < 0) or (valor_total < 0 and quantidade > 0)",
             "action": "mark_error", "message": "Sinais invertidos"}
        ],
    }
    template_data = {"output_config": output_config}

    with patch('src.services.document_service.DocumentService.map_asset_name') as mock_map:
        mock_map.side_effect = lambda x: {"AXIA ENERGIA ON NM": "AXIA3",
                                          "BBSEGURIDADE ON NM": "BBSE3",
                                          "CPFL ENERGIA ON NM": "CPFE3"}.get(x, x)
        result = formatter.format_data(items, template_data)

    assert "data" in result
    assert "RICO" in result["data"]
    table = result["data"]["RICO"]
    assert "ATIVO" in table
    assert "AXIA3" in table
    assert "54,81" in table
    assert "VALOR TOTAL" not in table  # hidden não aparece
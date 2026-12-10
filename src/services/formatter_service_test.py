import pytest
from unittest.mock import patch
from src.services.formatter_service import FormatterService
from mocks.configs import (
    MockConfigManager,
    TEMPLATE_NOTA_CORRETAGEM,
    TEMPLATE_EMAIL,
    TEMPLATE_VALIDACAO
)

@pytest.fixture
def formatter():
    return FormatterService(MockConfigManager(separator=","))


# --- TESTES DE REGRA DE SINAL (row_conditions) ---

def test_apply_row_conditions_compra_venda(formatter):
    """
    Testa se as regras de sinal são aplicadas corretamente:
    - Compra (D): valor negativo, quantidade positiva.
    - Venda (C): valor positivo, quantidade negativa.
    """
    items = [
        {"ativo": "A", "d_c": "D", "valor": 100, "quantidade": 10},
        {"ativo": "B", "d_c": "C", "valor": 50, "quantidade": 5}
    ]
    
    rules = TEMPLATE_NOTA_CORRETAGEM["output_config"]["row_conditions"]
    result = formatter._apply_row_conditions(items, rules)
    
    assert result[0]["valor"] == -100  # Compra = valor negativo
    assert result[0]["quantidade"] == 10  # Compra = qtd positiva
    
    assert result[1]["valor"] == 50  # Venda = valor positivo
    assert result[1]["quantidade"] == -5  # Venda = qtd negativa


# --- TESTES DE DE/PARA GENÉRICO ---

@patch('src.services.document_service.DocumentService.map_asset_name')
def test_apply_map_asset_genetico(mock_map_asset, formatter):
    """
    Testa se o De/Para é aplicado apenas nas colunas que têm type 'map_asset'
    e ANTES do agrupamento.
    """
    mock_map_asset.return_value = "TICKER3"  # Simula o retorno do De/Para
    
    items = [{"ativo": "NOME LONGO", "data": "01/01", "valor": 10}]
    
    result = formatter._apply_map_asset_to_raw_items(items, ["ativo"])
    
    assert result[0]["ativo"] == "TICKER3"
    mock_map_asset.assert_called_once_with("NOME LONGO")


# --- TESTES DE AGRUPAMENTO E SOMA ---

def test_aggregate_data_sum(formatter):
    """
    Testa se o agrupamento soma os valores corretamente 
    com base nas chaves definidas no 'group_by'.
    """
    items = [
        {"data": "01/01", "ativo": "A", "valor": 10, "quantidade": 1},
        {"data": "01/01", "ativo": "A", "valor": 20, "quantidade": 2},
        {"data": "02/01", "ativo": "A", "valor": 30, "quantidade": 3}
    ]
    
    config = TEMPLATE_NOTA_CORRETAGEM["output_config"]
    result = formatter._aggregate_data(items, config)
    
    assert len(result) == 2  # Deve criar 2 grupos (01/01 e 02/01)
    
    # Verifica o grupo do dia 01/01
    grupo_01 = next(i for i in result if i["data"] == "01/01")
    assert grupo_01["valor"] == 30  # 10 + 20
    assert grupo_01["quantidade"] == 3  # 1 + 2


def test_aggregate_data_no_group_by(formatter):
    """
    Testa se, quando não há 'group_by', os itens são retornados sem alteração.
    """
    items = [{"data": "01/01", "valor": 10}]
    config = {"group_by": [], "aggregations": {}}
    
    result = formatter._aggregate_data(items, config)
    assert result == items


# --- TESTES DE VALIDAÇÃO ---

def test_apply_validations_mark_error(formatter):
    """
    Testa se a validação marca a linha com aviso quando a condição é violada.
    """
    items = [
        {"ativo": "ATIVO1", "valor": 150},  # Vai falhar (>100)
        {"ativo": "ATIVO2", "valor": 50}    # Vai passar
    ]
    
    validations = TEMPLATE_VALIDACAO["output_config"]["validations"]
    result, warnings = formatter._apply_validations(items, validations)
    
    assert result[0].get("aviso") == "Valor muito alto"
    assert "aviso" not in result[1]
    assert len(warnings) == 1


# --- TESTES DE CÁLCULO (column_transforms) ---

def test_apply_transforms_math(formatter):
    """
    Testa se a fórmula matemática calcula o preço médio corretamente.
    """
    items = [{"valor": -649.92, "quantidade": 32}]
    transforms = {"preco_medio": {"type": "math", "formula": "abs(valor) / abs(quantidade)"}}
    
    result = formatter._apply_transforms(items, transforms)
    
    assert round(result[0]["preco_medio"], 2) == 20.31


def test_apply_transforms_invalid_math(formatter):
    """
    Testa se uma fórmula inválida não quebra o sistema e retorna 0.0.
    """
    items = [{"valor": 10, "quantidade": 0}]
    transforms = {"preco_medio": {"type": "math", "formula": "valor / quantidade"}}
    
    result = formatter._apply_transforms(items, transforms)
    
    assert result[0]["preco_medio"] == 0.0  # ZeroDivisionError tratado


# --- TESTES DE FORMATAÇÃO DA TABELA ---

def test_format_table_numeric_format(formatter):
    """
    Testa se números float e integer são formatados corretamente,
    incluindo a troca de ponto por vírgula e a quantidade de casas decimais.
    """
    items = [
        {"ativo": "A", "valor": 10.5, "quantidade": 2}
    ]
    columns = [
        {"header": "ATIVO", "key": "ativo", "type": "string"},
        {"header": "VALOR", "key": "valor", "type": "float", "decimals": 2},
        {"header": "QTD", "key": "quantidade", "type": "integer"}
    ]
    
    result = formatter._format_table(items, columns, ",")
    
    # Verifica se o cabeçalho e a linha estão corretos
    lines = result.split("\n")
    assert lines[0] == "ATIVO\tVALOR\tQTD"
    assert lines[2] == "A\t10,50\t2"


def test_format_table_empty_column(formatter):
    """
    Testa se as colunas com 'key' vazio são preenchidas com o default.
    """
    items = [{"data": "01/01", "ativo": "A"}]
    columns = [
        {"header": "DATA", "key": "data", "type": "string"},
        {"header": "VAZIO", "key": "", "type": "string", "default": "---"},
        {"header": "ATIVO", "key": "ativo", "type": "string"}
    ]
    
    result = formatter._format_table(items, columns, ",")
    lines = result.split("\n")
    
    assert lines[2] == "01/01\t---\tA"


def test_format_table_with_warning(formatter):
    """
    Testa se o aviso é adicionado ao final da linha.
    """
    items = [{"ativo": "A", "valor": 10, "aviso": "Valor muito alto"}]
    columns = [
        {"header": "ATIVO", "key": "ativo", "type": "string"},
        {"header": "VALOR", "key": "valor", "type": "float", "decimals": 2}
    ]
    
    result = formatter._format_table(items, columns, ",")
    lines = result.split("\n")
    
    assert "⚠️ Valor muito alto" in lines[2]


# --- TESTE DE INTEGRAÇÃO (Fluxo Completo) ---

@patch('src.services.document_service.DocumentService.map_asset_name')
def test_format_data_integration(mock_map_asset, formatter):
    """
    Testa o fluxo completo do 'format_data', aplicando:
    1. De/Para (mockado)
    2. Regras de Sinal
    3. Agrupamento
    4. Formatação da Tabela
    """
    mock_map_asset.return_value = "PETR4"  # Simula o De/Para
    
    items = [
        {"ativo": "PETROBRAS", "data": "01/01", "d_c": "D", "valor": 100, "quantidade": 10},
        {"ativo": "PETROBRAS", "data": "01/01", "d_c": "D", "valor": 200, "quantidade": 20}
    ]
    
    result = formatter.format_data(items, TEMPLATE_NOTA_CORRETAGEM)
    
    # O resultado esperado é uma string com a tabela formatada
    assert "NOTA" in result["data"]
    
    table = result["data"]["NOTA"]
    assert "PETR4" in table
    assert "-300,00" in table  # Soma dos valores negativos (-100 + -200)
    assert "30" in table       # Soma das quantidades (10 + 20)
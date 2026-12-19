import pytest
from unittest.mock import patch, MagicMock
import json

# Importa o serviço que será testado
from src.services.ai_service import AIService
# Importa os mocks centralizados
from web.test.mocks.texts import EMAIL_MERCADO_BITCOIN
from web.test.mocks.configs import SCHEMA_EMAIL, PROMPT_EMAIL


@pytest.fixture
def ai_service():
    return AIService()


@patch('src.services.ai_service.chat')
def test_extract_data_success(mock_chat, ai_service):
    """
    Testa se o AIService:
    1. Chama o Ollama com os parâmetros corretos.
    2. Converte a resposta (string JSON) de volta para um dicionário Python.
    """
    # Simula a resposta do Ollama
    mock_response = MagicMock()
    mock_response.message.content = json.dumps({
        "data": "04/12/2026",
        "ativo": "REZULTZ01",
        "quantidade": 0.09934154,
        "preco_unitario": 105.98,
        "valor": 10.52,
        "operacao": "VENDA"
    })
    mock_chat.return_value = mock_response

    # Executa o método
    result = ai_service.extract_data(
        text=EMAIL_MERCADO_BITCOIN,
        prompt_template=PROMPT_EMAIL,
        schema=SCHEMA_EMAIL,
        model_name="qwen2.5:14b"
    )

    # Verifica se o Ollama foi chamado corretamente
    mock_chat.assert_called_once()
    call_args = mock_chat.call_args[1]
    
    assert call_args['model'] == "qwen2.5:14b"
    assert call_args['format'] == SCHEMA_EMAIL
    assert call_args['options']['temperature'] == 0
    assert EMAIL_MERCADO_BITCOIN in call_args['messages'][0]['content']

    # Verifica o retorno
    assert isinstance(result, dict)
    assert result["ativo"] == "REZULTZ01"
    assert result["operacao"] == "VENDA"


@patch('src.services.ai_service.chat')
def test_extract_data_invalid_json(mock_chat, ai_service):
    """
    Testa o comportamento quando o Ollama retorna um texto que não é JSON válido.
    """
    mock_response = MagicMock()
    mock_response.message.content = "Desculpe, não consegui processar." # Inválido
    mock_chat.return_value = mock_response

    with pytest.raises(json.JSONDecodeError):
        ai_service.extract_data(
            text=EMAIL_MERCADO_BITCOIN,
            prompt_template=PROMPT_EMAIL,
            schema=SCHEMA_EMAIL,
            model_name="qwen2.5:14b"
        )
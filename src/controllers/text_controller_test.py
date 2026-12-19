import pytest
from unittest.mock import MagicMock

from src.controllers.text_controller import TextController
from web.test.mocks.configs import TEMPLATE_EMAIL


@pytest.fixture
def text_controller():
    """
    Cria uma instância do TextController com AIService e FormatterService mockados.
    """
    mock_ai = MagicMock()
    mock_formatter = MagicMock()
    controller = TextController(mock_ai, mock_formatter)
    yield controller, mock_ai, mock_formatter


def test_process_raw_text_success(text_controller):
    """
    Testa o fluxo de sucesso:
    1. A IA extrai o JSON.
    2. O formatador gera a tabela.
    3. O retorno é montado corretamente.
    """
    controller, mock_ai, mock_formatter = text_controller

    mock_ai.extract_data.return_value = {
        "data": "04/12/2026",
        "ativo": "REZULTZ01",
        "quantidade": 0.09934154,
        "preco_unitario": 105.98,
        "valor": 10.52,
        "operacao": "VENDA"
    }

    mock_formatter.build_response.return_value = {
        "status": "success",
        "message": "Processado com sucesso em 0.1s.",
        "data": {"EMAIL": "Tabela formatada"},
        "warnings": [],
        "debug": {}
    }

    result = controller.process_raw_text(
        text="Texto do e-mail",
        category="texto",
        template_data=TEMPLATE_EMAIL,
        model="qwen2.5:14b"
    )

    # Verifica se a IA foi chamada corretamente
    mock_ai.extract_data.assert_called_once_with(
        "Texto do e-mail",
        TEMPLATE_EMAIL["prompt"],
        TEMPLATE_EMAIL["fields_schema"],
        "qwen2.5:14b"
    )

    # Verifica se o formatador foi chamado com uma lista de 1 item
    mock_formatter.build_response.assert_called_once()
    args, _ = mock_formatter.build_response.call_args
    assert isinstance(args[0], list)
    assert len(args[0]) == 1
    assert args[0][0]["ativo"] == "REZULTZ01"
    assert args[1] == TEMPLATE_EMAIL        # template_data passado
    assert args[3] == "Texto do e-mail"     # input_text passado

    # Verifica o retorno
    assert result["status"] == "success"
    assert "Tabela formatada" in result["data"]["EMAIL"]
    assert result["warnings"] == []


def test_process_raw_text_invalid_template(text_controller):
    """
    Testa se retorna erro quando o template_data é inválido (None ou vazio).
    """
    controller, _, _ = text_controller

    result = controller.process_raw_text(
        text="Texto",
        category="texto",
        template_data=None,
        model="qwen2.5:14b"
    )

    assert result["status"] == "error"
    assert "Template inválido" in result["message"]


def test_process_raw_text_ai_error(text_controller):
    """
    Testa se um erro na IA (ex: JSON inválido) é capturado e retornado como erro.
    """
    controller, mock_ai, _ = text_controller
    mock_ai.extract_data.side_effect = Exception("Erro de conexão com o Ollama")

    result = controller.process_raw_text(
        text="Texto",
        category="texto",
        template_data=TEMPLATE_EMAIL,
        model="qwen2.5:14b"
    )

    assert result["status"] == "error"
    assert "Erro de conexão com o Ollama" in result["message"]
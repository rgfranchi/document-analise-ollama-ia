import pytest
import os
from unittest.mock import MagicMock, patch

from src.controllers.file_controller import FileController
from web.test.mocks.configs import TEMPLATE_FILE_CONTROLLER


@pytest.fixture
def mocks():
    """
    Cria mocks para todas as dependências do FileController.
    """
    mock_config = MagicMock()
    mock_ai = MagicMock()
    mock_formatter = MagicMock()
    
    # Configura o mock do TemplateService dentro do FileController
    with patch('src.controllers.file_controller.TemplateService') as mock_template_service_class:
        mock_template_service = mock_template_service_class.return_value
        mock_template_service.get_template.return_value = TEMPLATE_FILE_CONTROLLER
        
        controller = FileController(mock_config, mock_ai, mock_formatter)
        # Injeta o mock do template service no controller
        controller.template_service = mock_template_service
        
        yield controller, mock_config, mock_ai, mock_formatter, mock_template_service


# --- TESTES DE LISTAGEM DE ARQUIVOS ---

@patch('src.controllers.file_controller.os.path.isdir')
def test_list_files_invalid_folder(mock_isdir, mocks):
    """
    Testa se retorna erro quando a pasta não existe.
    """
    controller, _, _, _, _ = mocks
    mock_isdir.return_value = False
    
    result = controller.list_files("/pasta/inexistente", "pdf", "nota_corretagem")
    
    assert result["status"] == "error"
    assert "Pasta inválida" in result["message"]


@patch('src.controllers.file_controller.DocumentService.get_files_list')
@patch('src.controllers.file_controller.os.path.isdir')
def test_list_files_success(mock_isdir, mock_get_files, mocks):
    """
    Testa a listagem de arquivos e a marcação de 'processed'.
    """
    controller, mock_config, _, _, mock_template_service = mocks
    mock_isdir.return_value = True
    mock_get_files.return_value = ["nota1.pdf", "nota2.pdf"]
    mock_config.get_processed_files.return_value = ["nota1.pdf"]
    
    result = controller.list_files("/pasta", "pdf", "nota_corretagem")
    
    assert result["status"] == "success"
    assert len(result["files"]) == 2
    
    # Verifica se a lógica de 'processed' funcionou
    arquivo1 = next(f for f in result["files"] if f["name"] == "nota1.pdf")
    arquivo2 = next(f for f in result["files"] if f["name"] == "nota2.pdf")
    
    assert arquivo1["processed"] is True
    assert arquivo2["processed"] is False


# --- TESTES DE PREVIEW DE PÁGINAS ---

@patch('src.controllers.file_controller.DocumentService.extract_text_from_pages')
@patch('src.controllers.file_controller.DocumentService.get_pdf_page_count')
def test_preview_pages_success(mock_get_count, mock_extract, mocks):
    """
    Testa se o preview retorna a lista de páginas com o texto.
    """
    controller, _, _, _, _ = mocks
    mock_get_count.return_value = 2
    mock_extract.return_value = "Texto da página"
    
    result = controller.preview_pages("arquivo.pdf", "pdf", "nota_corretagem")
    
    assert result["status"] == "success"
    assert len(result["pages"]) == 2
    assert result["pages"][0]["page"] == 1
    assert result["pages"][0]["text"] == "Texto da página"
    assert mock_extract.call_count == 2


# --- TESTES DE PROCESSAMENTO DE ARQUIVOS ---

@patch('src.controllers.file_controller.DocumentService.extract_text_from_pages')
@patch('src.controllers.file_controller.DocumentService.get_pdf_page_count')
def test_process_selected_files_success(mock_get_count, mock_extract, mocks):
    controller, mock_config, mock_ai, mock_formatter, _ = mocks

    mock_get_count.return_value = 1
    mock_extract.return_value = "Texto da nota"
    mock_ai.extract_data.return_value = {
        "transacoes": [{"ativo": "PETR4", "valor": 100}]
    }
    mock_formatter.build_response.return_value = {          # <-- build_response, não format_data
        "status": "success",
        "message": "Processado com sucesso em 0.1s.",
        "data": {"NOTA": "Tabela formatada"},
        "warnings": [],
        "debug": {"tempo_execucao": 0.1, "entrada_ia": "Texto da nota", "saida_ia": []}
    }

    result = controller.process_selected_files(
        folder_path="/pasta",
        file_names=["nota.pdf"],
        category="pdf",
        template_data=TEMPLATE_FILE_CONTROLLER,
        model="qwen2.5:14b"
    )

    mock_extract.assert_called_once()
    mock_ai.extract_data.assert_called_once()
    mock_config.add_processed_file.assert_called_once_with("nota.pdf")
    mock_formatter.build_response.assert_called_once()      # <-- build_response, não format_data

    assert result["status"] == "success"
    assert result["data"] == {"NOTA": "Tabela formatada"}


@patch('src.controllers.file_controller.DocumentService.extract_text_from_pages')
@patch('src.controllers.file_controller.DocumentService.get_pdf_page_count')
def test_process_selected_files_ia_error(mock_get_count, mock_extract, mocks):
    controller, _, mock_ai, mock_formatter, _ = mocks

    mock_get_count.return_value = 1
    mock_extract.return_value = "Texto"
    mock_ai.extract_data.side_effect = Exception("Erro de conexão com Ollama")
    mock_formatter.build_response.return_value = {      # <-- ADICIONAR
        "status": "success",
        "message": "Processado com sucesso em 0.1s.",
        "data": {},
        "warnings": [],
        "debug": {}
    }

    result = controller.process_selected_files(
        folder_path="/pasta",
        file_names=["nota.pdf"],
        category="pdf",
        template_data=TEMPLATE_FILE_CONTROLLER,
        model="qwen2.5:14b"
    )

    assert result["status"] == "success"
    assert "Avisos: 1 erros de leitura" in result["message"]


@patch('src.controllers.file_controller.DocumentService.get_pdf_page_count')
def test_process_selected_files_template_invalid(mock_get_count, mocks):
    """
    Testa se retorna erro quando o template não é encontrado.
    """
    controller, _, _, _, mock_template_service = mocks
    mock_template_service.get_template.return_value = None  # Simula template não encontrado
    
    result = controller.process_selected_files(
        folder_path="/pasta",
        file_names=["nota.pdf"],
        category="pdf",
        template_data=None,
        model="qwen2.5:14b"
    )
    
    assert result["status"] == "error"
    assert "Template inválido" in result["message"]
import pytest
from unittest.mock import patch, MagicMock

from src.controllers.main_controller import MainController


@pytest.fixture
def main_controller():
    """
    Cria uma instância do MainController com todas as dependências pesadas mockadas.
    Isso evita que o teste tente conectar ao Ollama ou ler arquivos reais.
    """
    with patch('src.controllers.main_controller.ConfigManager') as mock_config, \
         patch('src.controllers.main_controller.AIService') as mock_ai, \
         patch('src.controllers.main_controller.FormatterService') as mock_formatter, \
         patch('src.controllers.main_controller.TemplateService') as mock_template, \
         patch('src.controllers.main_controller.FileController') as mock_file_ctrl, \
         patch('src.controllers.main_controller.TextController') as mock_text_ctrl, \
         patch('src.controllers.main_controller.SettingsController') as mock_settings_ctrl:
        
        controller = MainController()
        
        # Substitui os controllers internos pelos mocks para facilitar a verificação
        controller.file_ctrl = mock_file_ctrl.return_value
        controller.text_ctrl = mock_text_ctrl.return_value
        controller.settings_ctrl = mock_settings_ctrl.return_value
        
        yield controller


def test_get_initial_config(main_controller):
    """
    Testa se o MainController monta a configuração inicial corretamente,
    incluindo a lista de templates.
    """
    # Configura os mocks
    main_controller.config.get_config.return_value = {"folder_path": "/teste"}
    main_controller.template_service.get_all_templates.return_value = {"pdf": []}
    
    result = main_controller.get_initial_config()
    
    assert result["folder_path"] == "/teste"
    assert "templates" in result
    assert result["templates"] == {"pdf": []}


def test_delegation_file_controller(main_controller):
    """
    Testa se as chamadas relacionadas a arquivos são repassadas
    corretamente para o FileController.
    """
    main_controller.select_folder()
    main_controller.file_ctrl.select_folder.assert_called_once()
    
    main_controller.list_files("pasta", "pdf", "template")
    main_controller.file_ctrl.list_files.assert_called_once_with("pasta", "pdf", "template")
    
    main_controller.preview_pages("arquivo.pdf", "pdf", "template")
    main_controller.file_ctrl.preview_pages.assert_called_once_with("arquivo.pdf", "pdf", "template")
    
    main_controller.process_selected_files("pasta", ["arq.pdf"], "pdf", "template", "modelo")
    main_controller.file_ctrl.process_selected_files.assert_called_once_with(
        "pasta", ["arq.pdf"], "pdf", "template", "modelo"
    )


def test_delegation_text_controller(main_controller):
    """
    Testa se a chamada de processamento de texto é repassada
    corretamente para o TextController.
    """
    main_controller.process_raw_text("texto bruto", "texto", "template", "modelo")
    main_controller.text_ctrl.process_raw_text.assert_called_once_with(
        "texto bruto", "texto", "template", "modelo"
    )


def test_delegation_settings_controller(main_controller):
    """
    Testa se as chamadas de configuração são repassadas
    corretamente para o SettingsController.
    """
    main_controller.get_json_file("templates")
    main_controller.settings_ctrl.get_json_file.assert_called_once_with("templates")

    main_controller.save_json_file("templates", {})
    main_controller.settings_ctrl.save_json_file.assert_called_once_with("templates", {})

    main_controller.get_prompt_file("nota.md")                          # <-- 1 arg (filename)
    main_controller.settings_ctrl.get_prompt_file.assert_called_once_with("nota.md")

    main_controller.save_prompt_file("nota.md", "conteudo")             # <-- 2 args (filename, content)
    main_controller.settings_ctrl.save_prompt_file.assert_called_once_with("nota.md", "conteudo")


# --- TESTES DE CONTROLE DE JANELA ---

@patch('src.controllers.main_controller.os._exit')
@patch('src.controllers.main_controller.webview.windows')
def test_window_controls(mock_windows, mock_exit, main_controller):
    """
    Testa se os comandos de controle da janela chamam os métodos corretos do PyWebView.
    """
    mock_window = MagicMock()
    mock_windows.__getitem__.return_value = mock_window

    main_controller.window_minimize()
    mock_window.minimize.assert_called_once()

    main_controller.window_toggle_fullscreen()
    mock_window.toggle_fullscreen.assert_called_once()

    main_controller.window_close()
    mock_exit.assert_called_once_with(0)   # <-- verifica que os._exit(0) foi chamado (mas mockado)
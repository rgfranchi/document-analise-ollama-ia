import pytest
import json
from unittest.mock import patch, mock_open, MagicMock

from src.controllers.settings_controller import SettingsController


@pytest.fixture
def settings_controller():
    mock_config = MagicMock()
    with patch('src.controllers.settings_controller.TemplateService') as mock_template_service_class:
        mock_template_service = mock_template_service_class.return_value
        controller = SettingsController(mock_config)
        controller.template_service = mock_template_service
        yield controller


# --- JSON ---

@patch('src.controllers.settings_controller.os.path.exists')
@patch('builtins.open', new_callable=mock_open, read_data='{"chave": "valor"}')
def test_get_json_file_success(mock_file, mock_exists, settings_controller):
    mock_exists.return_value = True
    result = settings_controller.get_json_file("templates")
    assert result == {"chave": "valor"}
    mock_file.assert_called_once_with("config/templates.json", "r", encoding="utf-8")


@patch('src.controllers.settings_controller.os.path.exists')
def test_get_json_file_not_found(mock_exists, settings_controller):
    mock_exists.return_value = False
    result = settings_controller.get_json_file("inexistente")
    assert result == {}

@patch('src.controllers.settings_controller.os.path.exists')
@patch('src.controllers.settings_controller.os.makedirs')
@patch('builtins.open', new_callable=mock_open)
def test_save_json_file_success(mock_file, mock_makedirs, mock_exists, settings_controller):
    mock_exists.return_value = False   # settings.json não existe → não tenta ler/merge
    dados = {"nova": "config"}
    result = settings_controller.save_json_file("settings", dados)
    assert result["status"] == "success"
    mock_file.assert_called_once_with("config/settings.json", "w", encoding="utf-8")
    written_content = "".join(call.args[0] for call in mock_file().write.call_args_list)
    assert json.loads(written_content) == dados

@patch('src.controllers.settings_controller.TemplateService')
@patch('builtins.open', new_callable=mock_open)
def test_save_json_file_reloads_templates(mock_file, mock_template_class, settings_controller):
    settings_controller.save_json_file("templates", {})
    mock_template_class.assert_called_once()


# --- PROMPT (.md) ---

@patch('src.controllers.settings_controller.os.path.exists')
@patch('builtins.open', new_callable=mock_open, read_data='Conteúdo do Prompt')
def test_get_prompt_file_success(mock_file, mock_exists, settings_controller):
    mock_exists.return_value = True
    result = settings_controller.get_prompt_file("nota.md")
    assert result["status"] == "success"
    assert result["content"] == "Conteúdo do Prompt"
    mock_file.assert_called_once_with("config/prompts/nota.md", "r", encoding="utf-8")


@patch('src.controllers.settings_controller.os.path.exists')
def test_get_prompt_file_not_found(mock_exists, settings_controller):
    mock_exists.return_value = False
    result = settings_controller.get_prompt_file("inexistente.md")
    assert result["status"] == "error"
    assert "não encontrado" in result["message"]


@patch('src.controllers.settings_controller.os.makedirs')
@patch('builtins.open', new_callable=mock_open)
def test_save_prompt_file_success(mock_file, mock_makedirs, settings_controller):
    result = settings_controller.save_prompt_file("nota.md", "Novo Prompt")
    assert result["status"] == "success"
    mock_file.assert_called_once_with("config/prompts/nota.md", "w", encoding="utf-8")
    written_content = "".join(call.args[0] for call in mock_file().write.call_args_list)
    assert written_content == "Novo Prompt"


@patch('src.controllers.settings_controller.os.makedirs')
@patch('builtins.open', new_callable=mock_open)
def test_save_prompt_file_error(mock_file, mock_makedirs, settings_controller):
    mock_file.side_effect = Exception("Permissão negada")
    result = settings_controller.save_prompt_file("nota.md", "Novo Prompt")
    assert result["status"] == "error"
    assert "Permissão negada" in result["message"]
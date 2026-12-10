import pytest
import json
import os
from unittest.mock import patch, mock_open, MagicMock

from src.controllers.settings_controller import SettingsController


@pytest.fixture
def settings_controller():
    """
    Cria uma instância do SettingsController com o ConfigManager mockado.
    O TemplateService também é mockado para controlar o retorno dos templates.
    """
    mock_config = MagicMock()
    
    with patch('src.controllers.settings_controller.TemplateService') as mock_template_service_class:
        mock_template_service = mock_template_service_class.return_value
        controller = SettingsController(mock_config)
        controller.template_service = mock_template_service
        yield controller


# --- TESTES DE LEITURA/ESCRITA DE JSON ---

@patch('src.controllers.settings_controller.os.path.exists')
@patch('builtins.open', new_callable=mock_open, read_data='{"chave": "valor"}')
def test_get_json_file_success(mock_file, mock_exists, settings_controller):
    """
    Testa a leitura de um arquivo JSON da pasta config/.
    """
    mock_exists.return_value = True
    
    result = settings_controller.get_json_file("templates")
    
    assert result == {"chave": "valor"}
    mock_file.assert_called_once_with("config/templates.json", "r", encoding="utf-8")


@patch('src.controllers.settings_controller.os.path.exists')
def test_get_json_file_not_found(mock_exists, settings_controller):
    """
    Testa o retorno de um dicionário vazio quando o arquivo JSON não existe.
    """
    mock_exists.return_value = False
    
    result = settings_controller.get_json_file("inexistente")
    
    assert result == {}


@patch('src.controllers.settings_controller.os.makedirs')
@patch('builtins.open', new_callable=mock_open)
def test_save_json_file_success(mock_file, mock_makedirs, settings_controller):
    """
    Testa se o save_json_file salva o conteúdo corretamente.
    """
    dados = {"nova": "config"}
    
    result = settings_controller.save_json_file("settings", dados)
    
    assert result["status"] == "success"
    # Verifica se o arquivo foi aberto para escrita
    mock_file.assert_called_once_with("config/settings.json", "w", encoding="utf-8")
    
    # Pega o que foi escrito juntando todas as chamadas do write
    written_content = "".join(call.args[0] for call in mock_file().write.call_args_list)
    
    # Converte o texto de volta para dicionário e compara
    import json
    assert json.loads(written_content) == dados


@patch('src.controllers.settings_controller.TemplateService')
@patch('builtins.open', new_callable=mock_open)
def test_save_json_file_reloads_templates(mock_file, mock_template_class, settings_controller):
    """
    Testa se, ao salvar o templates.json, o TemplateService é recarregado.
    """
    settings_controller.save_json_file("templates", {})
    
    # Verifica se uma nova instância do TemplateService foi criada
    mock_template_class.assert_called_once()


# --- TESTES DE LEITURA/ESCRITA DE PROMPT (.md) ---

@patch('src.controllers.settings_controller.os.path.exists')
@patch('builtins.open', new_callable=mock_open, read_data='Conteúdo do Prompt')
def test_get_prompt_md_success(mock_file, mock_exists, settings_controller):
    """
    Testa a leitura do arquivo .md do prompt.
    """
    mock_exists.return_value = True
    settings_controller.template_service.get_template.return_value = {
        "prompt_file": "nota.md"
    }
    
    result = settings_controller.get_prompt_md("pdf", "nota_corretagem")
    
    assert result["status"] == "success"
    assert result["content"] == "Conteúdo do Prompt"
    mock_file.assert_called_once_with("config/prompts/nota.md", "r", encoding="utf-8")


def test_get_prompt_md_template_not_found(settings_controller):
    """
    Testa o erro quando o template não é encontrado.
    """
    settings_controller.template_service.get_template.return_value = None
    
    result = settings_controller.get_prompt_md("pdf", "inexistente")
    
    assert result["status"] == "error"
    assert "não encontrado" in result["message"]


def test_get_prompt_md_no_prompt_file(settings_controller):
    """
    Testa o erro quando o template existe, mas não tem 'prompt_file'.
    """
    settings_controller.template_service.get_template.return_value = {
        "name": "Template sem prompt"
    }
    
    result = settings_controller.get_prompt_md("pdf", "sem_prompt")
    
    assert result["status"] == "error"
    assert "não possui um 'prompt_file'" in result["message"]


@patch('src.controllers.settings_controller.os.makedirs')
@patch('builtins.open', new_callable=mock_open)
def test_save_prompt_md_success(mock_file, mock_makedirs, settings_controller):
    """
    Testa se o save_prompt_md escreve o conteúdo no arquivo .md.
    """
    settings_controller.template_service.get_template.return_value = {
        "prompt_file": "nota.md"
    }
    
    result = settings_controller.save_prompt_md("pdf", "nota_corretagem", "Novo Prompt")
    
    assert result["status"] == "success"
    mock_file.assert_called_once_with("config/prompts/nota.md", "w", encoding="utf-8")
    # Verifica o conteúdo escrito
    written_content = "".join(call.args[0] for call in mock_file().write.call_args_list)
    assert written_content == "Novo Prompt"

def test_save_prompt_md_template_not_found(settings_controller):
    """
    Testa o erro ao tentar salvar prompt de um template inexistente.
    """
    settings_controller.template_service.get_template.return_value = None
    
    result = settings_controller.save_prompt_md("pdf", "inexistente", "Conteúdo")
    
    assert result["status"] == "error"
    assert "Template não encontrado" in result["message"]
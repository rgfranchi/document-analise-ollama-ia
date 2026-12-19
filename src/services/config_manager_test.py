import pytest
import json
import os

from src.services.config_manager import ConfigManager
from web.test.mocks.configs import DEFAULT_SETTINGS_MOCK


@pytest.fixture
def temp_config_file(tmp_path):
    """
    Cria um arquivo de configuração temporário para o teste.
    O 'tmp_path' é uma fixture nativa do pytest que cria uma pasta temporária exclusiva por teste.
    """
    config_file = tmp_path / "settings.json"
    with open(config_file, "w", encoding="utf-8") as f:
        json.dump(DEFAULT_SETTINGS_MOCK, f)
    return str(config_file)


def test_load_existing_config(temp_config_file):
    """
    Testa se o ConfigManager carrega corretamente um arquivo existente.
    """
    config = ConfigManager(config_path=temp_config_file)
    
    assert config.get_config()["folder_path"] == "/caminho/falso"
    assert config.get_config()["pdf_password"] == "123"
    assert len(config.get_processed_files()) == 2


def test_load_missing_config(tmp_path):
    """
    Testa se o ConfigManager cria as configurações padrão quando o arquivo não existe.
    """
    # Caminho para um arquivo que não existe
    missing_file = str(tmp_path / "nao_existe.json")
    
    config = ConfigManager(config_path=missing_file)
    
    # Deve retornar o default_settings
    assert config.get_config()["folder_path"] == ""
    assert config.get_processed_files() == []
    assert config.get_global_format()["float_separator"] == ","


def test_save_config(temp_config_file):
    """
    Testa se o ConfigManager salva novas configurações corretamente no disco.
    """
    config = ConfigManager(config_path=temp_config_file)
    
    # Altera e salva
    config.save_config({"folder_path": "/novo/caminho"})
    
    # Lê o arquivo do disco para confirmar que foi salvo
    with open(temp_config_file, "r", encoding="utf-8") as f:
        saved_data = json.load(f)
        
    assert saved_data["folder_path"] == "/novo/caminho"
    # Garante que os dados antigos não foram perdidos
    assert saved_data["pdf_password"] == "123"


def test_add_processed_file(temp_config_file):
    """
    Testa a lógica de adicionar um arquivo à lista, garantindo que não haja duplicatas.
    """
    config = ConfigManager(config_path=temp_config_file)
    
    # Adiciona um arquivo novo
    config.add_processed_file("arquivo_novo.pdf")
    
    processados = config.get_processed_files()
    assert "arquivo_novo.pdf" in processados
    assert len(processados) == 3  # 2 do mock + 1 novo
    
    # Tenta adicionar o mesmo arquivo novamente
    config.add_processed_file("arquivo_novo.pdf")
    
    processados = config.get_processed_files()
    assert len(processados) == 3  # A lista não deve crescer


def test_get_global_format_override(temp_config_file):
    """
    Testa se o método get_global_format retorna o valor salvo no arquivo (override) 
    ou o default se não existir.
    """
    config = ConfigManager(config_path=temp_config_file)
    
    # O mock tem o separador como ponto "."
    assert config.get_global_format()["float_separator"] == "."
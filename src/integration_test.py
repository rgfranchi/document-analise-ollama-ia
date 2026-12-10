import pytest
import json
import os
from unittest.mock import patch, MagicMock

from src.controllers.file_controller import FileController
from src.services.config_manager import ConfigManager
from src.services.ai_service import AIService
from src.services.formatter_service import FormatterService
from src.services.template_service import TemplateService

@pytest.fixture
def integration_env(tmp_path):
    """
    Cria um ambiente real de arquivos temporários para o teste de integração.
    """
    config_dir = tmp_path / "config"
    prompts_dir = config_dir / "prompts"
    prompts_dir.mkdir(parents=True)

    # 1. Cria o templates.json (Índice)
    templates_index = {
        "pdf": {
            "label": "Documentos PDF",
            "templates": {
                "nota_corretagem": {
                    "name": "Nota de Corretagem",
                    "file_regex": ".*\\.pdf",
                    "pdf_password": "123",
                    "prompt_file": "nota.md",
                    "fields_schema": {
                        "type": "object",
                        "properties": {
                            "transacoes": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "ativo": {"type": "string"},
                                        "data": {"type": "string"},
                                        "d_c": {"type": "string"},
                                        "quantidade": {"type": "integer"},
                                        "valor": {"type": "number"}
                                    }
                                }
                            }
                        }
                    },
                    "output_config": {
                        "array_key": "transacoes",
                        "columns": [
                            {"header": "ATIVO", "key": "ativo", "type": "map_asset"},
                            {"header": "DATA", "key": "data", "type": "string"},
                            {"header": "QTD", "key": "quantidade", "type": "integer"},
                            {"header": "VALOR", "key": "valor", "type": "float", "decimals": 2}
                        ],
                        "row_conditions": {
                            "quantidade": {"source": "d_c", "equals": "C", "action": "* -1"},
                            "valor": {"source": "d_c", "equals": "D", "action": "* -1"}
                        },
                        "group_by": ["data", "ativo"],
                        "aggregations": {
                            "valor": {"operation": "sum"},
                            "quantidade": {"operation": "sum"}
                        }
                    }
                }
            }
        }
    }
    with open(config_dir / "templates.json", "w", encoding="utf-8") as f:
        json.dump(templates_index, f)

    # 2. Cria o prompt.md
    with open(prompts_dir / "nota.md", "w", encoding="utf-8") as f:
        f.write("Prompt de teste.")

    # 3. Cria o asset_mapping.json
    asset_mapping = {"BBSEGURIDADE ON NM": "BBSE3"}
    with open(config_dir / "asset_mapping.json", "w", encoding="utf-8") as f:
        json.dump(asset_mapping, f)

    # 4. Cria o PDF falso (apenas um arquivo vazio para a listagem)
    pdf_dir = tmp_path / "pdfs"
    pdf_dir.mkdir()
    (pdf_dir / "nota.pdf").touch()

    return tmp_path, pdf_dir


@patch('src.services.ai_service.chat') # Mocka apenas o Ollama
@patch('src.services.document_service.DocumentService.extract_text_from_pages')
@patch('src.services.document_service.DocumentService.get_pdf_page_count')
def test_integration_full_flow(mock_get_count, mock_extract, mock_chat, integration_env):
    """
    Testa o fluxo completo:
    1. TemplateService lê o JSON e o MD.
    2. FileController chama a IA (mockada) para cada página.
    3. FormatterService aplica as regras do JSON (sinal, agrupamento, De/Para).
    4. O resultado é uma tabela formatada corretamente.
    """
    tmp_path, pdf_dir = integration_env

    # --- 1. Configura os mocks de PDF e IA ---
    mock_get_count.return_value = 1
    mock_extract.return_value = "Texto do PDF"
    
    # Simula a resposta do Ollama (JSON)
    mock_response = MagicMock()
    mock_response.message.content = json.dumps({
        "transacoes": [
            {"ativo": "BBSEGURIDADE ON NM", "data": "01/12/2026", "d_c": "D", "quantidade": 2, "valor": 82.94},
            {"ativo": "BBSEGURIDADE ON NM", "data": "01/12/2026", "d_c": "D", "quantidade": 8, "valor": 331.76}
        ]
    })
    mock_chat.return_value = mock_response

    # --- 2. Instancia os serviços reais ---
    # Mudamos o diretório de trabalho para a pasta temporária para que o ConfigManager e TemplateService achem os arquivos
    original_cwd = os.getcwd()
    os.chdir(tmp_path)
    
    try:
        config = ConfigManager(config_path=str(tmp_path / "config" / "settings.json"))
        ai = AIService()
        formatter = FormatterService(config)
        
        # Instancia o controller e substitui o TemplateService para usar o caminho temporário
        controller = FileController(config, ai, formatter)
        controller.template_service = TemplateService(
            templates_path=str(tmp_path / "config" / "templates.json"),
            prompts_dir=str(tmp_path / "config" / "prompts")
        )

        # --- 3. Executa o fluxo ---
        result = controller.process_selected_files(
            folder_path=str(pdf_dir),
            file_names=["nota.pdf"],
            category="pdf",
            template_id="nota_corretagem",
            model="qwen2.5:14b"
        )

        # --- 4. Verifica o resultado final ---
        assert result["status"] == "success"
        
        # A tabela deve ter o ativo mapeado (BBSE3), os valores somados (-414,70) e a qtd somada (10)
        table = result["data"]["NOTA DE CORRETAGEM"]
        
        assert "ATIVO\tDATA\tQTD\tVALOR" in table
        assert "BBSE3\t01/12/2026\t10\t-414,70" in table
        
    finally:
        # Restaura o diretório de trabalho original
        os.chdir(original_cwd)
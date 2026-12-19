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
    Cria um ambiente real de arquivos temporários no NOVO formato:
    templates.json referencia prompt_file, schema_file e output_file.
    """
    config_dir = tmp_path / "config"
    prompts_dir = config_dir / "prompts"
    schemas_dir = config_dir / "schemas"
    prompts_dir.mkdir(parents=True)
    schemas_dir.mkdir(parents=True)

    # 1. templates.json (índice — novo formato com referências a arquivos)
    templates_index = {
        "pdf": {
            "label": "Documentos PDF",
            "templates": {
                "nota_corretagem": {
                    "name": "Nota de Corretagem",
                    "file_regex": "NotaNegociacao.*\\.pdf",
                    "pdf_password": "123",
                    "prompt_file": "nota_corretagem.md",
                    "schema_file": "nota_corretagem_schema.json",
                    "output_file": "base_output.json"
                }
            }
        }
    }
    with open(config_dir / "templates.json", "w", encoding="utf-8") as f:
        json.dump(templates_index, f)

    # 2. prompt (.md)
    with open(prompts_dir / "nota_corretagem.md", "w", encoding="utf-8") as f:
        f.write("Extraia as transações da nota. Retorne apenas o JSON.")

    # 3. schema da IA (_schema.json)
    schema = {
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
                        "valor_total": {"type": "number"}
                    },
                    "required": ["ativo", "data", "d_c", "quantidade", "valor_total"]
                }
            }
        },
        "required": ["transacoes"]
    }
    with open(schemas_dir / "nota_corretagem_schema.json", "w", encoding="utf-8") as f:
        json.dump(schema, f)

    # 4. output_config (_output.json) — NOVO formato (aggregation em columns)
    output_config = {
        "array_key": "transacoes",
        "root_fields": ["corretora"],
        "group_by": ["data", "ativo"],
        "columns": [
            {"header": "ATIVO", "key": "ativo", "type": "string"},
            {"header": "DATA", "key": "data", "type": "string"},
            {"header": "QTD", "key": "quantidade", "type": "integer",
             "aggregation": {"operation": "sum"}},
            {"header": "VALOR", "key": "valor_total", "type": "float", "decimals": 2,
             "aggregation": {"operation": "sum"}}
        ],
        "row_conditions": {
            "quantidade": {"source": "d_c", "equals": "C", "action": "* -1"},
            "valor_total": {
                "always": {"action": "abs"},
                "source": "d_c",
                "equals": "D",
                "action": "* -1"
            }
        },
        "column_transforms": {
            "ativo": {"type": "map_asset"}
        }
    }
    with open(schemas_dir / "base_output.json", "w", encoding="utf-8") as f:
        json.dump(output_config, f)

    # 5. asset_mapping.json
    asset_mapping = {"BBSEGURIDADE ON NM": "BBSE3"}
    with open(config_dir / "asset_mapping.json", "w", encoding="utf-8") as f:
        json.dump(asset_mapping, f)

    # 6. PDF falso (arquivo vazio para listagem)
    pdf_dir = tmp_path / "pdfs"
    pdf_dir.mkdir()
    (pdf_dir / "NotaNegociacao-123.pdf").touch()

    return tmp_path, pdf_dir


@patch('src.services.ai_service.chat')  # Mocka apenas o Ollama
@patch('src.services.document_service.DocumentService.extract_text_from_pages')
@patch('src.services.document_service.DocumentService.get_pdf_page_count')
def test_integration_full_flow(mock_get_count, mock_extract, mock_chat, integration_env):
    """
    Testa o fluxo completo (replicando o file_manager.js):
    1. Lê templates.json cru + schema_file + output_file + prompt_file (como o frontend faz).
    2. Monta o finalTemplate (prompt + fields_schema + output_config).
    3. FileController chama a IA (mockada) por página.
    4. FormatterService aplica row_conditions, map_asset, aggregate.
    5. Resultado: tabela com BBSE3, qtd 10, valor -414,70.
    """
    tmp_path, pdf_dir = integration_env

    # --- 1. Mocks de PDF e IA ---
    mock_get_count.return_value = 1
    mock_extract.return_value = "Texto do PDF"

    mock_response = MagicMock()
    mock_response.message.content = json.dumps({
        "corretora": "RICO",
        "transacoes": [
            {"ativo": "BBSEGURIDADE ON NM", "data": "01/12/2026", "d_c": "D",
             "quantidade": 2, "valor_total": 82.94},
            {"ativo": "BBSEGURIDADE ON NM", "data": "01/12/2026", "d_c": "D",
             "quantidade": 8, "valor_total": 331.76}
        ]
    })
    mock_chat.return_value = mock_response

    # --- 2. Monta o finalTemplate replicando o file_manager.js ---
    with open(tmp_path / "config" / "templates.json", "r", encoding="utf-8") as f:
        templates_index = json.load(f)
    tpl = templates_index["pdf"]["templates"]["nota_corretagem"]

    with open(tmp_path / "config" / "prompts" / tpl["prompt_file"], "r", encoding="utf-8") as f:
        prompt_text = f.read()
    with open(tmp_path / "config" / "schemas" / tpl["schema_file"], "r", encoding="utf-8") as f:
        schema_data = json.load(f)
    with open(tmp_path / "config" / "schemas" / tpl["output_file"], "r", encoding="utf-8") as f:
        output_data = json.load(f)

    final_template = {
        **tpl,
        "prompt": prompt_text,
        "fields_schema": schema_data,
        "output_config": output_data
    }

    # --- 3. Serviços reais ---
    original_cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        config = ConfigManager(config_path=str(tmp_path / "config" / "settings.json"))
        ai = AIService()
        formatter = FormatterService(config)

        controller = FileController(config, ai, formatter)
        controller.template_service = TemplateService(
            templates_path=str(tmp_path / "config" / "templates.json"),
            prompts_dir=str(tmp_path / "config" / "prompts")
        )

        # --- 4. Executa o fluxo ---
        result = controller.process_selected_files(
            folder_path=str(pdf_dir),
            file_names=["NotaNegociacao-123.pdf"],
            category="pdf",
            template_data=final_template,
            model="qwen2.5:14b"
        )

        # --- 5. Verifica o resultado ---
        assert result["status"] == "success"
        assert "RICO" in result["data"]
        table = result["data"]["RICO"]

        assert "ATIVO\tDATA\tQTD\tVALOR" in table
        # BBSE3 (mapeado), qtd 2+8=10, valor -(82.94+331.76) = -414.70
        assert "BBSE3\t01/12/2026\t10\t-414,70" in table
    finally:
        os.chdir(original_cwd)
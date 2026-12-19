# Schemas e Prompts usados nos testes

SCHEMA_EMAIL = {
    "type": "object",
    "properties": {
        "data": { "type": "string" },
        "ativo": { "type": "string" },
        "quantidade": { "type": "number" },
        "preco_unitario": { "type": "number" },
        "valor": { "type": "number" },
        "operacao": { "type": "string", "enum": ["COMPRA", "VENDA"] }
    },
    "required": ["data", "ativo", "quantidade", "preco_unitario", "valor", "operacao"]
}

PROMPT_EMAIL = "Extraia os dados do e-mail. Retorne apenas o JSON."

DEFAULT_SETTINGS_MOCK = {
    "folder_path": "/caminho/falso",
    "pdf_password": "123",
    "file_regex": ".*\\.pdf",
    "processed_files": ["arquivo1.pdf", "arquivo2.pdf"],
    "global_format": {
        "float_separator": "."
    }
}

ASSET_MAPPING_MOCK = {
    "BBSEGURIDADE ON NM": "BBSE3",
    "PETROBRAS PN N2": "PETR4",
    "INVESTRARA11 CI": "RARA11"
}

# Mock para o ConfigManager
class MockConfigManager:
    def __init__(self, separator=","):
        self.settings = {"global_format": {"float_separator": separator}}
    def get_global_format(self):
        return self.settings["global_format"]

# Template para Nota de Corretagem (Compra/Venda, Agrupamento, De/Para)
TEMPLATE_NOTA_CORRETAGEM = {
    "name": "NOTA",
    "output_config": {
        "array_key": "transacoes",
        "root_fields": ["corretora"],
        "group_by": ["data", "ativo"],
        "columns": [
            {"header": "ATIVO", "key": "ativo", "type": "string"},
            {"header": "DATA", "key": "data", "type": "string"},
            {"header": "VALOR UNITÁRIO", "key": "valor_media", "type": "float", "decimals": 2,
             "aggregation": {
                 "operation": "weighted_avg",
                 "numerator": "valor_total",
                 "denominator": "quantidade",
                 "decimals": 4,
                 "abs": True
             }},
            {"header": "QTD", "key": "quantidade", "type": "integer",
             "aggregation": {"operation": "sum"}},
            {"header": "VALOR TOTAL", "key": "valor_total", "type": "float", "decimals": 2,"aggregation": {"operation": "sum"}, "hidden": True}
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
        },
        "validations": [
            {
                "condition": "(valor_total > 0 and quantidade > 0) or (valor_total < 0 and quantidade < 0)",
                "action": "mark_error",
                "message": "Sinais invertidos (Verifique a IA)"
            }
        ]
    }
}

# Template para E-mail (Colunas em branco, Cálculo)
# Template para E-mail (Colunas em branco, Cálculo)
TEMPLATE_EMAIL = {
    "name": "EMAIL",
    "prompt": "Extraia os dados do e-mail. Retorne apenas o JSON.",
    "fields_schema": {
        "type": "object",
        "properties": {
            "data": { "type": "string" },
            "ativo": { "type": "string" },
            "quantidade": { "type": "number" },
            "preco_unitario": { "type": "number" },
            "valor": { "type": "number" },
            "operacao": { "type": "string", "enum": ["COMPRA", "VENDA"] }
        },
        "required": ["data", "ativo", "quantidade", "preco_unitario", "valor", "operacao"]
    },
    "output_config": {
        "columns": [
            {"header": "DATA", "key": "data", "type": "string"},
            {"header": "VAZIO", "key": "", "type": "string", "default": ""},
            {"header": "ATIVO", "key": "ativo", "type": "string"},
            {"header": "VALOR", "key": "valor", "type": "float", "decimals": 2},
            {"header": "QTD", "key": "quantidade", "type": "float", "decimals": 8}
        ],
        "row_conditions": {
            "valor": {"source": "operacao", "equals": "COMPRA", "action": "* -1"},
            "quantidade": {"source": "operacao", "equals": "VENDA", "action": "* -1"}
        }
    }
}

# Template com Validação
TEMPLATE_VALIDACAO = {
    "name": "VALIDACAO",
    "output_config": {
        "columns": [
            {"header": "ATIVO", "key": "ativo", "type": "string"},
            {"header": "VALOR", "key": "valor", "type": "float", "decimals": 2}
        ],
        "validations": [
            {
                "condition": "valor > 100",
                "action": "mark_error",
                "message": "Valor muito alto"
            }
        ]
    }
}

# Índice de templates mockado para testar o TemplateService
INDEX_TEMPLATES_MOCK = {
    "pdf": {
        "label": "Documentos PDF",
        "templates": {
            "nota_corretagem": {
                "name": "Nota de Corretagem",
                "file_regex": ".*Nota.*\\.pdf",
                "pdf_password": "880",
                "prompt_file": "nota.md"
            }
        }
    },
    "texto": {
        "label": "Texto Livre",
        "templates": {
            "email_cripto": {
                "name": "E-mail Cripto",
                "prompt_file": "email.md"
            }
        }
    }
}

# Template mockado para o teste do FileController
TEMPLATE_FILE_CONTROLLER = {
    "name": "Nota de Corretagem",
    "file_regex": ".*Nota.*\\.pdf",
    "pdf_password": "880",
    "prompt": "Extraia os dados",
    "fields_schema": {"type": "object"},
    "output_config": {
        "array_key": "transacoes"
    }
}


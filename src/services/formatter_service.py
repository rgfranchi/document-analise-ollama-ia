import json
import copy
import time
import os
from src.services.document_service import DocumentService
from src.services.aggregation_service import AggregationService

class FormatterService:
    def __init__(self, config_manager):
        self.config = config_manager
        self.aggregation = AggregationService()

    def build_response(self, items: list, template_data: dict, start_time: float, input_text: str) -> dict:
        # Se a IA retornar uma lista com um único objeto que contém a chave (ex: dividendos), desembrulha
        if len(items) == 1 and isinstance(items[0], dict):
            array_key = template_data.get("output_config", {}).get("array_key", "")
            if array_key and array_key in items[0]:
                valor = items[0][array_key]
                if isinstance(valor, list):
                    items = valor
        # 1. Formata os dados
        format_result = self.format_data(items, template_data)

        # 2. Calcula o tempo
        elapsed_time = round(time.time() - start_time, 2)
        
        # 3. Monta o objeto de debug
        debug_info = {
            "tempo_execucao": elapsed_time,
            "entrada_ia": input_text,
            "saida_ia": items # A lista de JSONs que a IA retornou
        }
        
        # 4. Retorna o objeto unificado
        return {
            "status": "success",
            "message": f"Processado com sucesso em {elapsed_time}s.",
            "data": format_result["data"],
            "warnings": format_result["warnings"],
            "debug": debug_info
        }


    def format_data(self, _items: list, template_data: dict) -> dict:
        if not _items:
            return {"data": {}, "warnings": []}

        items = copy.deepcopy(_items)  # Faz uma cópia profunda para não alterar os dados originais

        global_format = self.config.get_global_format()
        global_sep = global_format.get("float_separator", ",")
        
        output_config = template_data.get("output_config", {})
        validations = output_config.get("validations", [])
        columns = output_config.get("columns", [])
        warnings = []

        map_asset_cols = [col["key"] for col in columns if col.get("type") == "map_asset"]

        # === NOVO: AGRUPAR POR CORRETORA ===
        grouped_items = {}
        for item in items:
            # Pega a corretora (se não existir, usa "GERAL")
            corretora = item.get("corretora", "GERAL").upper()
            if corretora not in grouped_items:
                grouped_items[corretora] = []
            grouped_items[corretora].append(item)
        # ==================================

        result_data = {}

        # Itera sobre cada grupo (CLEAR, RICO, etc.)
        for group_name, group_items in grouped_items.items():
            # 1. Regras de Sinal
            processed_items = self._apply_row_conditions(group_items, output_config.get("row_conditions", {}))
            
            # 2. De/Para Genérico
            processed_items = self._apply_map_asset_to_raw_items(processed_items, map_asset_cols)
            
            # 3. Agrupamento (soma por data/ativo)
            processed_items = self._aggregate_data(processed_items, output_config)
            
            # 4. Validações
            processed_items, validation_warnings = self._apply_validations(processed_items, validations)
            warnings.extend(validation_warnings)
            
            # 5. Cálculos
            processed_items = self._apply_transforms(processed_items, output_config.get("column_transforms", {}))
            
            # 6. Formata a Tabela
            table_str = self._format_table(processed_items, columns, global_sep)
            
            # Adiciona ao resultado final com o nome da corretora
            result_data[group_name] = table_str
            
        return {"data": result_data, "warnings": warnings}





    def _apply_row_conditions(self, items: list, row_conditions: dict) -> list:
        operations = {
            "* -1": lambda x: x * -1,
            "* 1": lambda x: x * 1,
            "abs": lambda x: abs(x),
        }

        for item in items:
            for col_key, rule in row_conditions.items():
                val = item.get(col_key, 0)
                try:
                    num = float(val) if val is not None else 0.0
                except (ValueError, TypeError):
                    continue

                # 1. Aplica o "always" (normalização)
                always_action = rule.get("always", {}).get("action")
                if always_action and always_action in operations:
                    num = operations[always_action](num)

                # 2. Aplica a condicional
                source_val = str(item.get(rule.get("source"), "")).strip().upper()
                equals_val = str(rule.get("equals", "")).strip().upper()
                if source_val == equals_val:
                    action = rule.get("action", "* 1")
                    if action in operations:
                        num = operations[action](num)

                item[col_key] = num
        return items

    def _apply_map_asset_to_raw_items(self, items: list, map_asset_cols: list) -> list:
        for item in items:
            for col_key in map_asset_cols:
                if col_key in item:
                    item[col_key] = DocumentService.map_asset_name(str(item[col_key]))
        return items

    def _aggregate_data(self, items, output_config):
        group_by = output_config.get("group_by", [])
        columns = output_config.get("columns", [])
        return self.aggregation.aggregate(items, columns, group_by)

    def _apply_validations(self, items: list, validations: list) -> tuple:
        warnings = []
        for item in items:
            for v in validations:
                condition = v.get("condition", "")
                message = v.get("message", "Erro de validação.")
                try:
                    safe_vars = {}
                    for k, val in item.items():
                        if isinstance(val, (int, float)):
                            safe_vars[k] = float(val)
                        elif isinstance(val, str):
                            # string numérica → float; string não numérica → mantém str
                            if val.replace('.', '', 1).replace('-', '', 1).isdigit():
                                safe_vars[k] = float(val)
                            else:
                                safe_vars[k] = val
                    if eval(condition, {"__builtins__": None, "abs": abs}, safe_vars):
                        if v.get("action") == "mark_error":
                            item["aviso"] = message
                            warnings.append(f"Ativo {item.get('ativo')}: {message}")
                except Exception as e:
                    print(f"Erro na validação: {e}")
        return items, warnings

    def _apply_transforms(self, items: list, column_transforms: dict) -> list:
        from datetime import datetime  # ou no topo do arquivo

        for item in items:
            for col_key, transform in column_transforms.items():
                transform_type = transform.get("type")

                match transform_type:
                    case "math":
                        formula = transform.get("formula", "")
                        try:
                            safe_vars = {k: float(v) for k, v in item.items() if isinstance(v, (int, float))}
                            safe_env = {"__builtins__": None, "abs": abs, "round": round}
                            result_val = eval(formula, safe_env, safe_vars)
                            item[col_key] = result_val if result_val is not None else 0.0
                        except Exception as e:
                            print(f"Erro no cálculo: {e}")
                            item[col_key] = 0.0

                    case "map_asset":
                        if col_key in item:
                            item[col_key] = DocumentService.map_asset_name(str(item[col_key]))

                    case "default_date":
                        if not item.get(col_key):
                            fmt = transform.get("format", "DD/MM/YYYY")
                            py_fmt = fmt.replace("DD", "%d").replace("MM", "%m").replace("YYYY", "%Y")
                            item[col_key] = datetime.now().strftime(py_fmt)

        return items

    def _format_table(self, items: list, columns: list, global_sep: str) -> str:
        visible_columns = [c for c in columns if not c.get("hidden", False)]
        lines = []
        header_line = "\t".join([col["header"] for col in visible_columns])   # <-- CORRIGIDO
        lines.append(header_line)
        lines.append("-" * 50)

        for item in items:
            row = []
            aviso = item.get("aviso", "")

            for col in visible_columns:
                col_key = col.get("key", "")

                if not col_key:
                    val = col.get("default", "")
                else:
                    val = item.get(col_key, col.get("default", ""))

                col_type = col.get("type", "string")

                if col_type in ["float", "integer"]:
                    try:
                        num = float(val) if val is not None and val != "" else 0.0
                        if col_type == "integer":
                            val_str = str(int(round(num)))
                        else:
                            decimals = col.get("decimals", 2)
                            val_str = f"{num:.{decimals}f}".replace(".", global_sep)
                    except (ValueError, TypeError):
                        val_str = str(val) if val is not None else ""
                else:
                    val_str = str(val) if val is not None else ""

                row.append(val_str)

            if aviso:
                row.append(f"⚠️ {aviso}")
            lines.append("\t".join(row))
        return "\n".join(lines)


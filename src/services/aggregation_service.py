"""
AggregationService — motor de agregação (modelo SQL SELECT + GROUP BY).

Responsabilidade única: agrupar itens por `group_by` e calcular as colunas
que declaram `aggregation` no `columns` do output_config.

Não conhece `root_fields` (ex: corretora) — esses são tratados fora, pelo
FormatterService/file_controller, antes ou depois da agregação.

Modelo mental (SQL):
    SELECT data, ativo,
           SUM(quantidade)        AS quantidade,
           WEIGHTED_AVG(valor_total, quantidade) AS valor_media
    FROM transacoes
    GROUP BY data, ativo

Regras:
- `group_by` é obrigatório se houver qualquer coluna com `aggregation`.
- Coluna com `aggregation` declara a operação; coluna sem `aggregation`
  e que não está em `group_by` é ERRO (como SQL — não há herança implícita).
- `target_field` (opcional) indica qual campo do item é agregado.
  Default: a própria `key` da coluna.
- `numerator`/`denominator` (weighted_avg) NÃO têm default — são regra explícita.
- `decimals` (avg, weighted_avg) NÃO tem default — é regra explícita.
"""

import logging

logger = logging.getLogger(__name__)


def _to_float(val) -> float:
    """Converte para float de forma segura. None/''/inválido → 0.0."""
    if val is None or val == "":
        return 0.0
    try:
        return float(val)
    except (ValueError, TypeError):
        return 0.0


# --- Operações de fase PRE (incremental, durante o loop) ---
# Assinatura: (acc, item, rule, key) -> novo acc

def _op_sum(acc, item, rule, key):
    field = rule.get("target_field", key)
    return acc + _to_float(item.get(field, 0))


def _op_count(acc, item, rule, key):
    return acc + 1


def _op_min(acc, item, rule, key):
    field = rule.get("target_field", key)
    v = _to_float(item.get(field, 0))
    return v if acc is None else min(acc, v)


def _op_max(acc, item, rule, key):
    field = rule.get("target_field", key)
    v = _to_float(item.get(field, 0))
    return v if acc is None else max(acc, v)


# --- Operações de fase POST (pós-calculado, após o loop) ---
# Assinatura: (group, rule, key) -> valor calculado

def _op_avg(group, rule, key):
    field = rule.get("target_field", key)
    count = group.get("_count", 0)
    return round(group.get(field, 0.0) / count, rule["decimals"]) if count else 0.0


def _op_weighted_avg(group, rule, key):
    num = group.get(rule["numerator"], 0.0)
    den = group.get(rule["denominator"], 0.0)
    result = num / den if den else 0.0
    if rule.get("abs"):
        result = abs(result)
    return round(result, rule["decimals"])


def _op_first(group, rule, key):
    field = rule.get("target_field", key)
    return group.get(f"_first_{field}")


def _op_last(group, rule, key):
    field = rule.get("target_field", key)
    return group.get(f"_last_{field}")


# --- Registry: operação → (fase, função, params obrigatórios) ---
# `target_field` NÃO está em required (tem default = key).
# `numerator`/`denominator`/`decimals` ESTÃO (regra explícita).

OPERATIONS = {
    "sum":          ("pre",  _op_sum,          []),
    "count":        ("pre",  _op_count,        []),
    "min":          ("pre",  _op_min,          []),
    "max":          ("pre",  _op_max,          []),
    "avg":          ("post", _op_avg,          ["decimals"]),
    "weighted_avg": ("post", _op_weighted_avg, ["numerator", "denominator", "decimals"]),
    "first":        ("post", _op_first,        []),
    "last":         ("post", _op_last,         []),
}


class AggregationService:
    """Motor de agregação (SELECT + GROUP BY)."""

    def aggregate(self, items: list, columns: list, group_by: list) -> list:
        """
        Agrupa `items` por `group_by` e calcula as colunas com `aggregation`.

        columns: lista de dicts do output_config["columns"], cada um com
                 "key" e (opcionalmente) "aggregation".
        group_by: lista de chaves de agrupamento (obrigatória se houver aggregation).
        """
        if not items:
            return items
        if not isinstance(items[0], dict):
            raise ValueError(
                f"Contrato violado: esperado lista de dict, recebido {type(items[0]).__name__}"
            )

        agg_columns = [c for c in columns if "aggregation" in c]

        # --- Validação (como SQL) ---
        if agg_columns and not group_by:
            raise ValueError(
                "group_by é obrigatório quando há colunas com 'aggregation' (modelo SQL: "
                "SELECT agregado exige GROUP BY)."
            )
        if not agg_columns:
            return items  # nada a agregar

        # Coluna sem aggregation e que não está em group_by → erro (SQL rejeita)
        group_by_set = set(group_by)
        for col in columns:
            if "aggregation" not in col and col.get("key") not in group_by_set:
                raise ValueError(
                    f"Coluna '{col.get('key')}' não tem 'aggregation' e não está em 'group_by'. "
                    f"Em SQL isso é inválido — declare a agregação ou inclua no group_by."
                )

        # Valida cada aggregation uma vez
        for col in agg_columns:
            self._validate_aggregation(col["key"], col["aggregation"])

        # Separa por fase (registry)
        pre_cols = [c for c in agg_columns if OPERATIONS[c["aggregation"]["operation"]][0] == "pre"]
        post_cols = [c for c in agg_columns if OPERATIONS[c["aggregation"]["operation"]][0] == "post"]

        # Agrupa + acumula PRE
        groups = self._group_and_accumulate(items, group_by, pre_cols, agg_columns)

        # Pós-calcula POST
        self._post_calculate(groups, post_cols)

        return list(groups.values())

    # ------------------------------------------------------------------

    def _validate_aggregation(self, key: str, rule: dict):
        op = rule.get("operation")
        if op not in OPERATIONS:
            raise ValueError(
                f"Operação desconhecida em columns['{key}']: '{op}'. "
                f"Operações válidas: {sorted(OPERATIONS.keys())}"
            )
        _, _, required = OPERATIONS[op]
        missing = [p for p in required if p not in rule]
        if missing:
            raise ValueError(
                f"columns['{key}'] (operation '{op}') exige os parâmetros: {missing}"
            )

    def _group_and_accumulate(self, items, group_by, pre_cols, agg_columns):
        groups = {}
        first_fields = {
            c["aggregation"].get("target_field", c["key"])
            for c in agg_columns if c["aggregation"]["operation"] == "first"
        }
        last_fields = {
            c["aggregation"].get("target_field", c["key"])
            for c in agg_columns if c["aggregation"]["operation"] == "last"
        }

        for item in items:
            if not isinstance(item, dict):
                logger.debug("Item não é dict, ignorando: %r", item)
                continue

            key = tuple(str(item.get(k, "")) for k in group_by)

            if key not in groups:
                group = {k: item.get(k) for k in group_by}  # só group_by
                for col in pre_cols:
                    op = col["aggregation"]["operation"]
                    group[col["key"]] = None if op in ("min", "max") else 0.0
                group["_count"] = 0
                for f in first_fields:
                    group[f"_first_{f}"] = item.get(f)
                for f in last_fields:
                    group[f"_last_{f}"] = item.get(f)
                groups[key] = group
            else:
                group = groups[key]

            group["_count"] += 1
            for f in last_fields:
                group[f"_last_{f}"] = item.get(f)

            for col in pre_cols:
                op = col["aggregation"]["operation"]
                _, fn, _ = OPERATIONS[op]
                group[col["key"]] = fn(group[col["key"]], item, col["aggregation"], col["key"])

        return groups

    def _post_calculate(self, groups, post_cols):
        for group in groups.values():
            for col in post_cols:
                op = col["aggregation"]["operation"]
                _, fn, _ = OPERATIONS[op]
                group[col["key"]] = fn(group, col["aggregation"], col["key"])
            group.pop("_count", None)
            for k in [k for k in group if k.startswith("_first_") or k.startswith("_last_")]:
                group.pop(k, None)
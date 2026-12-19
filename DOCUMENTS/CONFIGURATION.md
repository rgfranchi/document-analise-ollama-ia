# ⚙️ Configuração e Templates

O coração da flexibilidade do sistema está nos arquivos JSON dentro da pasta `config/`.

## 1. `templates.json` (A Receita do Documento)

Este arquivo define como cada tipo de documento deve ser processado. Está dividido em categorias (`pdf` e `texto`).

### Estrutura de um Template (novo formato — referências a arquivos)

{
  "pdf": {
    "label": "Documentos PDF",
    "templates": {
      "nota_corretagem": {
        "name": "Nota de Corretagem",
        "file_regex": "NotaNegociacao.*\\.pdf",
        "pdf_password": "880",
        "prompt_file": "nota_corretagem.md",
        "schema_file": "nota_corretagem_schema.json",
        "output_file": "base_output.json"
      }
    }
  }
}

*   `name`: Nome exibido na interface.
*   `file_regex`: Regex para buscar os arquivos na pasta.
*   `pdf_password`: Senha do PDF (se houver).
*   `prompt_file`: Nome do `.md` em `config/prompts/` (instrução para a IA).
*   `schema_file`: Nome do `_schema.json` em `config/schemas/` (JSON Schema da IA).
*   `output_file`: Nome do `_output.json` em `config/schemas/` (regras de formatação).
*   `page_numbers` (opcional): Lista de páginas a processar (ex: `[3]`).

**O frontend (`file_manager.js`) monta o `finalTemplate`:** lê o template cru, lê `schema_file`/`output_file`/`prompt_file` do disco e injeta `prompt`, `fields_schema`, `output_config`. O `TemplateService` no backend só carrega o `prompt` (para listagem/preview) — **não** carrega `schema_file`/`output_file`.

## 2. `schemas/_schema.json` (JSON Schema da IA)

Define o contrato estrutural do retorno da IA. **Não** deve ter `minimum: 0` para forçar positivo — o `minimum` é rejeição (o Ollama regenera), não transformação (`abs`). Use `type`, `enum` (para `d_c`: `["D", "C"]`), `required`, `properties`.

## 3. `schemas/_output.json` (Motor de Regras — `output_config`)

### Estrutura

*   `array_key`: A chave do JSON que contém a lista de itens (ex: `transacoes`).
*   `root_fields`: Campos do nível raiz da IA a injetar em cada item (ex: `["corretora"]`). **Não entram no agrupamento** — o `AggregationService` não os conhece; o `FormatterService` agrupa por `corretora` no nível superior (`data: {CORRETORA: tabela}`).
*   `group_by`: Colunas usadas para agrupar (ex: `["data", "ativo"]`). **Obrigatório** se houver qualquer coluna com `aggregation` (modelo SQL).
*   `columns`: Lista de colunas de saída. Cada coluna tem `header`, `key`, `type` (`string`, `float`, `integer`, `map_asset`), `decimals` (para `float`), e opcionalmente:
    *   `aggregation`: regra de agregação (ver abaixo). Se ausente, a coluna **precisa** estar em `group_by` (senão erro — SQL rejeita).
    *   `hidden: true`: a coluna é calculada mas **não exibida** na tabela (ex: `valor_total` somado para o `weighted_avg`, mas não mostrado).
*   `row_conditions`: Regras aplicadas linha a linha **antes** de agrupar (sinal).
    *   Ex: `"quantidade": {"source": "d_c", "equals": "C", "action": "* -1"}` (venda → quantidade negativa).
    *   Ex: `"valor_total": {"always": {"action": "abs"}, "source": "d_c", "equals": "D", "action": "* -1"}` (normaliza para positivo, depois compra → negativo).
*   `column_transforms`: Transformações aplicadas **após** o agrupamento.
    *   `map_asset`: Aplica o De/Para usando o `asset_mapping.json`.
    *   `math`: Executa fórmula matemática (ex: `"abs(valor) / abs(quantidade)"`).
*   `validations`: Lista de validações pós-processamento.
    *   `condition`: expressão Python avaliada (ex: `"(valor_total > 0 and quantidade < 0) or (valor_total < 0 and quantidade > 0)"`).
    *   `action`: `"mark_error"` (adiciona `aviso` no item).
    *   `message`: mensagem do aviso.

### `aggregation` (dentro de `columns[]`) — modelo SQL

Cada coluna agregada declara sua `aggregation` dentro de si (como `SELECT SUM(...) AS ...`):

{
  "header": "VALOR UNITÁRIO",
  "key": "valor_media",
  "type": "float",
  "decimals": 2,
  "aggregation": {
    "operation": "weighted_avg",
    "numerator": "valor_total",
    "denominator": "quantidade",
    "decimals": 4,
    "abs": true
  }
}

**Operações suportadas** (registry no `AggregationService`, fase `pre`/`post` definida no código):

| Operação | Fase | Parâmetros obrigatórios | Descrição |
|----------|------|-------------------------|-----------|
| `sum` | pre | — (`target_field` default = `key`) | Soma |
| `count` | pre | — | Conta itens |
| `min` | pre | — (`target_field` default = `key`) | Mínimo |
| `max` | pre | — (`target_field` default = `key`) | Máximo |
| `avg` | post | `decimals` | Média (`sum(field) / count`) |
| `weighted_avg` | post | `numerator`, `denominator`, `decimals` | Média ponderada (`Σ numerator / Σ denominator`) |
| `first` | post | — (`target_field` default = `key`) | Primeiro valor do grupo |
| `last` | post | — (`target_field` default = `key`) | Último valor do grupo |

**Regras:**
- `target_field` (opcional): campo do item a agregar. **Default: a própria `key` da coluna.**
- `numerator`/`denominator`/`decimals` (para `weighted_avg`/`avg`): **sem default** — regra explícita; se ausente, o `AggregationService` levanta `ValueError`.
- `abs: true` (opcional, `weighted_avg`): aplica `abs()` ao resultado (ex: preço unitário de venda positivo).
- **`weighted_avg` precisa que `numerator` e `denominator` estejam somados no grupo** — declare colunas com `aggregation: sum` para eles (podem ser `hidden: true` se não exibidas). Ex: `valor_total` com `sum` + `hidden: true` para o `weighted_avg` calcular `valor_media`.
- **`avg` precisa que o campo (`target_field`) esteja somado no grupo** — declare uma coluna com `sum` para o campo.

## 4. `asset_mapping.json` (De/Para de Ativos)

Dicionário que mapeia o nome longo extraído pela IA para o ticker curto. **Chaves com espaço único** (o `DocumentService.normalize_whitespace` normaliza o texto antes da IA; o `map_asset_name` normaliza as chaves na carga).

{
  "BBSEGURIDADE ON NM": "BBSE3",
  "PETROBRAS PN N2": "PETR4",
  "ALUPAR UNT N2": "ALUP11",
  "INVESTRARA11 CI": "RARA11"
}

**Cobrir as variações conhecidas** (`ATZ`, `EJ`, `ED`, `N1` vs `N2`, FIIs) — ou o ativo sai com nome cru na tabela.

## 5. `settings.json` (Configurações Globais)

Armazena preferências do usuário (`folder_path`, `destination_folder`, `processed_files`) e regras globais de formatação (`global_format.float_separator`: `","` ou `"."`).

## Regras de responsabilidade (configuração)

| Arquivo | Responsabilidade | Quem lê |
|---------|------------------|---------|
| `templates.json` | Índice de templates (referências) | `TemplateService` (prompt), frontend (schema/output/prompt) |
| `prompts/*.md` | Instrução para a IA | Frontend (injeta no `finalTemplate`) |
| `schemas/*_schema.json` | JSON Schema da IA | Frontend (injeta em `fields_schema`) |
| `schemas/*_output.json` | Regras de formatação/agregação | `FormatterService` + `AggregationService` |
| `asset_mapping.json` | De/Para de ativos | `DocumentService.map_asset_name` |
| `settings.json` | Preferências + `global_format` | `ConfigManager` |

**Regra de ouro:** regra de negócio vive no JSON; o Python só executa. Se o JSON não declarar (ex: `numerator`/`denominator`/`decimals` no `weighted_avg`), o Python **erra explicitamente** (`ValueError`), não adivinha.
# 🧪 Testes e Qualidade de Código

A aplicação utiliza o pytest para garantir que a lógica de negócio (especialmente o motor de formatação e a agregação) não quebre com novas alterações.

## Como Rodar os Testes

Na raiz do projeto, com o ambiente virtual ativado, execute:

pytest -v

Estado atual: **69 passed** (0 failed, 0 errors).

## Estrutura dos Testes

Os testes ficam junto ao código (arquivos `*_test.py`).

### Controllers

*   `src/controllers/file_controller_test.py` (6 testes) — listagem de arquivos, preview de páginas, `process_selected_files` (sucesso, erro da IA, template inválido). Usa `template_data` (dict), não `template_id`; mocka `build_response` (não `format_data`).
*   `src/controllers/main_controller_test.py` (5 testes) — `get_initial_config`, delegação para `file_ctrl`/`text_ctrl`/`settings_ctrl`, controle de janela (`window_close` mocka `os._exit` — o método real chama `os._exit(0)` e mataria o pytest).
*   `src/controllers/settings_controller_test.py` (8 testes) — `get_json_file`/`save_json_file` (mock de `os.path.exists` para não ler o `mock_open` sem `read_data`), `get_prompt_file`/`save_prompt_file` (leem `config/prompts/<filename>` direto, sem `TemplateService`).
*   `src/controllers/text_controller_test.py` (3 testes) — `process_raw_text` (sucesso, template inválido, erro da IA). Usa `template_data`, mocka `build_response`; não usa `TemplateService`.

### Services

*   `src/services/aggregation_service_test.py` (16 testes) — `weighted_avg` (compra abs, venda abs, sem abs), `sum` (default/explicit `target_field`), `first`/`last`/`avg`, `min`/`max`, `count`, validações (`group_by` obrigatório, coluna sem `aggregation` fora do `group_by`, operação desconhecida, parâmetro obrigatório ausente), casos de borda (items vazio, item não-dict ignorado, múltiplos grupos). Usa `TEMPLATE_NOTA_CORRETAGEM` do `configs.py` (com `deepcopy` + replace nos campos que mudam).
*   `src/services/formatter_service_test.py` (8 testes) — `row_conditions` (compra/venda, `always: abs`), `aggregate` (sum, contrato violado), `validations` (`mark_error`), `format_table` (formatação numérica com `visible_columns` — pula `hidden`), `format_data` (integração), delegação ao `AggregationService` (com `valor_total` com `sum` no `columns`).
*   `src/services/template_service_test.py` (5 testes) — carregamento de `templates.json`, injeção de `prompt` (`.md`), arquivo ausente, `get_all_templates`, `get_template` não encontrado.
*   `src/services/ai_service_test.py` (2 testes) — `extract_data` (sucesso, JSON inválido).
*   `src/services/config_manager_test.py` (5 testes) — load/save, `processed_files`, `global_format`.
*   `src/services/document_service_test.py` (10 testes) — extração de PDF (com/sem senha, senha errada), páginas, listagem, `map_asset_name` (exato, sem arquivo, partial match, não encontrado).

### Integração

*   `src/integration_test.py` (1 teste) — fluxo completo: monta o `finalTemplate` replicando o `file_manager.js` (lê `templates.json` cru + `prompt_file` + `schema_file` + `output_file`), chama `process_selected_files` com `template_data`, mocka o Ollama, verifica a tabela final (`BBSE3`, qtd 10, valor -414,70).

## Boas Práticas

*   **Sempre que criar uma nova regra no `output_config`** (ex: uma nova `operation` no `aggregation`, um novo `transform`), adicione um teste correspondente no `aggregation_service_test.py` ou no `formatter_service_test.py`.
*   **Use mocks para funções que dependem de arquivos externos** (como o `map_asset_name`, `open`, `os.path.exists`) para que os testes rodem rápido e de forma isolada.
*   **Não use `minimum: 0` no schema para forçar positivo** — o `minimum` é rejeição (o Ollama regenera), não transformação (`abs`). A normalização de sinal é regra de output (`row_conditions`), não de schema.
*   **Testes de `weighted_avg` precisam de `valor_total` com `sum` no `columns`** (pode ser `hidden: true`) — o `weighted_avg` lê `group["valor_total"]` somado. Sem a coluna, `valor_media = 0.0`.
*   **Testes de `avg` precisam do `target_field` com `sum` no `columns`** — o `avg` lê `group[field]` somado.
*   **`window_close` chama `os._exit(0)`** — no teste, mocke `os._exit` (`@patch('src.controllers.main_controller.os._exit')`), senão o pytest morre.
*   **`save_json_file("settings", ...)` lê `os.path.exists`** — no teste, mocke `os.path.exists` (retornar `False` para não tentar `json.load` no `mock_open` sem `read_data`).
*   **`TemplateService` não carrega `schema_file`/`output_file`** — o `integration_test.py` monta o `template_data` manualmente (replicando o `file_manager.js`), não via `get_template`.

## Regras de responsabilidade (testes)

| Arquivo de teste | Testa | Não testa |
|------------------|-------|-----------|
| `aggregation_service_test.py` | Registry de operações, validações, `weighted_avg`/`sum`/`first`/`last`/`avg`/`min`/`max`/`count` | `corretora`/`root_fields` (fora do escopo) |
| `formatter_service_test.py` | `row_conditions`, `aggregate` (delegação), `validations`, `format_table` (`visible_columns`/`hidden`), `format_data` | Leitura de PDF, chamada à IA |
| `template_service_test.py` | `templates.json`, injeção de `prompt` | `schema_file`/`output_file` (frontend faz) |
| `integration_test.py` | Fluxo completo (frontend → controller → IA mockada → formatter → tabela) | Ollama real (mockado) |

Regra de ouro: regra de negócio vive no JSON; o Python só executa. Se o JSON não declarar (ex: `numerator`/`denominator`/`decimals` no `weighted_avg`), o Python **erra explicitamente** (`ValueError`), não adivinha.
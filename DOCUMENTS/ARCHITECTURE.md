# 🏗️ Arquitetura e Estrutura do Projeto

O projeto segue o padrão MVC (Model-View-Controller) adaptado para uma aplicação desktop com PyWebView, com forte separação de responsabilidades (SOLID).

## Estrutura de Pastas

document-analise/
├── app.py                     # Ponto de entrada (PyWebView)
├── config/                    # Arquivos JSON de configuração
│   ├── templates.json         # Índice de templates (referencia prompt/schema/output)
│   ├── settings.json          # Configurações globais
│   ├── asset_mapping.json     # De/Para de ativos
│   ├── prompts/               # Arquivos .md (instruções para a IA)
│   └── schemas/               # _schema.json (JSON Schema da IA) e _output.json (regras de formatação)
├── src/
│   ├── controllers/           # Orquestradores (MainController, FileController, TextController, SettingsController)
│   ├── services/              # Lógica de negócio pura (AI, Formatter, Aggregation, Document, Template, Config)
│   └── models/                # (Futuro) Classes de dados
├── web/                       # Frontend (HTML, CSS, JS)
│   ├── css/
│   ├── js/                    # file_manager.js, render.js, ui.js, api.js, etc.
│   └── vendor/                # Bibliotecas externas (jsoneditor, jedison, tailwind, fontawesome)
└── tests/                     # Testes unitários (pytest)

## Principais Componentes e Responsabilidades

### Controllers (orquestração — não contêm regra de negócio)

*   **MainController**: A "fachada" que o PyWebView expõe ao JavaScript. Delega para os sub-controladores. Também controla a janela (`window_minimize`, `window_toggle_fullscreen`, `window_close` — este último chama `os._exit(0)` para forçar a saída).
*   **FileController**: Lista arquivos, pré-visualiza páginas, orquestra o processamento de PDFs. **Lê o PDF página por página**, chama a IA por página, injeta `root_fields` (ex: `corretora`) em cada transação, acumula `all_items` e chama `formatter.build_response`. **Não aplica `row_conditions`/`aggregate`** — isso é do `FormatterService`.
*   **TextController**: Processa texto livre (e-mails). Chama a IA, empacota em lista, chama `formatter.build_response`. **Não usa `TemplateService`** — recebe `template_data` (dict) montado pelo frontend.
*   **SettingsController**: CRUD de JSONs (`get_json_file`/`save_json_file`) e prompts (`get_prompt_file`/`save_prompt_file` — leem/escrevem `config/prompts/<filename>` direto, **sem `TemplateService`**). Também lista modelos Ollama.

### Services (lógica de negócio pura — testável isoladamente)

*   **AIService**: Chama o Ollama (`chat` com `format=schema`, `temperature=0`) e faz `json.loads` do retorno. **Não normaliza sinal, não agrupa, não formata.** Retorna o JSON cru da IA.
*   **DocumentService**: Lê PDFs (com/sem senha) via `pymupdf`, extrai texto/páginas. **`normalize_whitespace`** colapsa múltiplos espaços/tabs em um único espaço, por linha, antes de enviar à IA. **`map_asset_name`** faz o De/Para via `asset_mapping.json` (com normalização das chaves na carga).
*   **FormatterService**: O "cérebro matemático" da formatação. Recebe `all_items` (retorno cru da IA + `root_fields`), aplica `transforms` → `row_conditions` (sinal) → `aggregate` (delega ao `AggregationService`) → `validations` → `column_transforms` → `format_table`. **Agrupa por `corretora`** (`data: {CORRETORA: tabela}`). `format_data` faz `copy.deepcopy(items)` no início para não mutar os dados originais (o `debug.saida_ia` é o `deepcopy` antes do `format_data`). `_format_table` usa `visible_columns` (pula `hidden: true`).
*   **AggregationService**: Motor de agregação (modelo SQL `SELECT` + `GROUP BY`). Agrupa por `group_by` e calcula as colunas com `aggregation` (registry de operações: `sum`, `count`, `min`, `max`, `avg`, `weighted_avg`, `first`, `last`). Fase `pre` (incremental) vs `post` (pós-calculado) definida no registry (não no JSON). `target_field` com default = `key` da coluna; `numerator`/`denominator`/`decimals` **sem default** (regra explícita). Valida: `group_by` obrigatório com `aggregation`; coluna sem `aggregation` fora do `group_by` → erro; operação desconhecida → erro; parâmetro obrigatório ausente → erro. **Não conhece `root_fields`/`corretora`** — isso é tratado fora.
*   **TemplateService**: Lê `templates.json` e injeta o conteúdo dos `prompt_file` (`.md`). **Não carrega `schema_file`/`output_file`** — o frontend (`file_manager.js`) lê esses arquivos e monta o `finalTemplate` com `prompt`, `fields_schema`, `output_config`.
*   **ConfigManager**: Lê/salva `settings.json`, gerencia `processed_files`, `global_format` (separador decimal).

### Frontend (monta o `finalTemplate` e exibe resultados)

*   **`file_manager.js`**: No `processSelectedFiles`, lê o template cru (`API.getTemplate`), lê `schema_file`/`output_file` (`API.getSchemaFile`) e `prompt_file` (`API.getPromptFile`), e monta o `finalTemplate` = `{...templateData, prompt, fields_schema, output_config}`. Chama `API.processSelectedFiles(folder, selectedFiles, category, finalTemplate, model)`.
*   **`render.js`**: Renderiza os blocos dinâmicos (`response.data` é `{CORRETORA: tabela}`).
*   **`api.js`**: Wrapper das chamadas ao `MainController` via PyWebView.

## Fluxo de processamento (definitivo)

1. Frontend (`file_manager.js`) monta o `finalTemplate` (prompt + fields_schema + output_config).
2. `FileController.process_selected_files(folder, files, category, template_data, model)`.
3. Para cada arquivo/página: `DocumentService.extract_text_from_pages` (com `normalize_whitespace`) → `AIService.extract_data` (Ollama `format=schema`) → `FileController` desembrulha `array_key`, injeta `root_fields`, acumula `all_items`.
4. `FormatterService.build_response(all_items, template_data, start_time, final_log_input)`:
   - `format_data` faz `copy.deepcopy(items)` (snapshot para `debug.saida_ia`).
   - Agrupa por `corretora` (`data: {CORRETORA: tabela}`).
   - Por grupo: `row_conditions` (sinal) → `map_asset` → `aggregate` (delega ao `AggregationService`) → `validations` → `column_transforms` → `format_table` (pula `hidden`).
5. Retorna `{status, message, data, warnings, debug}` — `debug.saida_ia` é o `all_items` cru (positivo, antes do `format_data`).

## Regras de responsabilidade (o que cada camada NÃO faz)

| Camada | Faz | NÃO faz |
|--------|-----|---------|
| IA (Ollama) | Extrai JSON conforme schema | Não aplica sinal, não agrupa, não formata, não mapeia ativo |
| `AIService` | Chama Ollama, `json.loads` | Não normaliza sinal, não agrupa, não formata |
| `DocumentService` | Lê PDF, normaliza espaços, mapeia ativo | Não decide sinal, não agrupa |
| `FileController` | Orquestra, injeta `root_fields`, acumula `all_items` | Não aplica `row_conditions`/`aggregate` |
| `FormatterService` | Aplica `transforms`/`row_conditions`/`aggregate`/`validations`/`format_table`, agrupa por corretora | Não lê PDF, não chama IA |
| `AggregationService` | Agrupa por `group_by`, calcula `aggregation` (registry) | Não conhece `corretora`/`root_fields`, não formata |
| `TemplateService` | Lê `templates.json`, injeta `prompt` | Não carrega `schema_file`/`output_file` (frontend faz) |
| Frontend | Monta `finalTemplate`, exibe resultados | Não aplica regra de negócio |

**Regra de ouro:** regra de negócio vive no JSON (`output_config`, `asset_mapping.json`, `templates.json`); o Python só executa. Nada de default/hardcode de regra no código — se o JSON não declarar, o Python **erra explicitamente** (raise), não adivinha.
# 📄 B3 Document Extractor

Uma aplicação local para extração, processamento e formatação de dados de documentos financeiros (Notas de Corretagem, Carteiras de Dividendos, etc.) usando Inteligência Artificial local (Ollama) e regras de negócio configuráveis via JSON.

## 🚀 Como Executar

1.  Ative o ambiente virtual:
    source .venv/bin/activate

2.  Inicie o aplicativo:
    python app.py

    Uma janela nativa do macOS será aberta.

## 🧠 Como Funciona (Visão de Alto Nível)

O fluxo de dados é dividido em 4 etapas principais:
1.  **Leitura**: O PDF é lido e o texto é extraído usando pymupdf. O `DocumentService.normalize_whitespace` colapsa múltiplos espaços/tabs em um único espaço, por linha, antes de enviar o texto à IA.
2.  **Extração (IA)**: O texto é enviado ao Ollama, que usa um `fields_schema` (JSON Schema) para retornar os dados estruturados. A IA **apenas extrai** — não aplica sinal, não agrupa, não formata, não mapeia ativos. O contrato: valores sempre positivos, `d_c` como fonte de verdade do sinal, linhas repetidas extraídas individualmente.
3.  **Formatação (Regras de Negócio)**: O `FormatterService` aplica `row_conditions` (sinal), `map_asset` (De/Para via `asset_mapping.json`), `aggregate` (delega ao `AggregationService` — `sum`, `weighted_avg`, etc.), `validations` e `format_table`. Agrupa por `corretora` (`data: {CORRETORA: tabela}`). As regras vivem no `output_config` (JSON), não no código.
4.  **Saída**: O resultado é exibido em blocos separados por corretora, prontos para copiar e colar. Colunas com `hidden: true` são calculadas mas não exibidas (ex: `valor_total` somado para o `weighted_avg`).

## 📚 Documentação Detalhada

*   Configuração e Templates (`CONFIGURATION.md`) — `templates.json`, `_schema.json`, `_output.json`, `asset_mapping.json`, `settings.json`; modelo SQL de `aggregation` em `columns`; operações suportadas (`sum`, `count`, `min`, `max`, `avg`, `weighted_avg`, `first`, `last`); `target_field` com default = `key`; `numerator`/`denominator`/`decimals` sem default (regra explícita); `hidden: true`.
*   Arquitetura e Estrutura do Projeto (`ARCHITECTURE.md`) — responsabilidades de cada camada (controllers, services, frontend), fluxo de processamento definitivo, tabela "o que cada camada NÃO faz", regra de ouro (regra de negócio no JSON; Python só executa; se o JSON não declarar, o Python erra explicitamente).
*   Integração com a IA (Ollama) (`AI_INTEGRATION.md`) — contrato da IA, JSON Schema (sem `minimum: 0` — o `minimum` é rejeição, não `abs`), prompt objetivo (sem tratamento, preservar sufixos), normalização de whitespace, limitações conhecidas.
*   Testes e Qualidade de Código (`TESTING.md`) — 69 testes (pytest), estrutura por arquivo, boas práticas (mocks para dependências externas, teste para cada regra nova).

## 🧩 Regra de Ouro (responsabilidades)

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

Regra de negócio vive no JSON (`output_config`, `asset_mapping.json`, `templates.json`); o Python só executa. Nada de default/hardcode de regra no código — se o JSON não declarar (ex: `numerator`/`denominator`/`decimals` no `weighted_avg`), o Python **erra explicitamente** (`ValueError`), não adivinha.
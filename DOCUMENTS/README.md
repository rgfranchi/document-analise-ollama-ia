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
1.  **Leitura**: O PDF é lido e o texto é extraído usando pymupdf.
2.  **Extração (IA)**: O texto é enviado ao Ollama, que usa um fields_schema (JSON Schema) para retornar os dados estruturados.
3.  **Formatação (Regras de Negócio)**: O FormatterService aplica regras de sinal, agrupamento e cálculos (ex: preço médio) definidas no templates.json.
4.  **Saída**: O resultado é exibido em blocos separados por corretora, prontos para copiar e colar.

## 📚 Documentação Detalhada

*   Configuração e Templates (CONFIGURATION.md)
*   Arquitetura e Estrutura do Projeto (ARCHITECTURE.md)
*   Integração com a IA (Ollama) (AI_INTEGRATION.md)
*   Testes e Qualidade de Código (TESTING.md)
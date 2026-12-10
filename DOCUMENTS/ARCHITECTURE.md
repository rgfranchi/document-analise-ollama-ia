# 🏗️ Arquitetura e Estrutura do Projeto

O projeto segue o padrão MVC (Model-View-Controller) adaptado para uma aplicação desktop com PyWebView, com forte separação de responsabilidades (SOLID).

## Estrutura de Pastas

document-analise/
├── app.py                     # Ponto de entrada (PyWebView)
├── config/                    # Arquivos JSON de configuração
├── src/
│   ├── controllers/           # Orquestradores (MainController, FileController)
│   ├── services/              # Lógica de negócio pura (AI, Formatter, Document)
│   └── models/                # (Futuro) Classes de dados
├── web/                       # Frontend (HTML, CSS, JS)
│   ├── css/
│   ├── js/
│   └── vendor/                # Bibliotecas externas (jsoneditor)
└── tests/                     # Testes unitários

## Principais Componentes

*   MainController: A "fachada" que o PyWebView expõe ao JavaScript. Ele delega para os sub-controladores.
*   FileController: Lida com a listagem de arquivos, pré-visualização e orquestração do processamento de PDFs.
*   FormatterService: O cérebro matemático. Recebe os dados brutos da IA e aplica as regras do templates.json (sinal, agrupamento, cálculo).
*   DocumentService: Responsável puro por ler PDFs (com ou sem senha) e extrair texto/páginas.
*   TemplateService: Lê e valida o templates.json.
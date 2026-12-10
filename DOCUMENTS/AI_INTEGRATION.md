# 🤖 Integração com a IA (Ollama)

O sistema utiliza o Ollama para rodar modelos de linguagem localmente (ex: qwen2.5:14b), garantindo privacidade total dos dados.

## Como a IA é usada?

A IA é usada apenas para extrair dados estruturados de texto não estruturado (o texto do PDF).

### O Segredo: JSON Schema

Em vez de pedir "extraia os dados", nós enviamos um JSON Schema (o fields_schema do template) para o Ollama. Isso força o modelo a retornar um JSON perfeitamente formatado, sem alucinações ou textos extras.

Exemplo de Schema:

{
  "type": "object",
  "properties": {
    "transacoes": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "ativo": { "type": "string" },
          "valor": { "type": "number" }
        }
      }
    }
  }
}

## Limitações Conhecidas

*   A IA pode errar a leitura de tabelas muito bagunçadas. Por isso, o recurso de seleção de páginas foi implementado (para enviar apenas a página que contém a tabela).
*   A IA pode confundir letras (ex: C e V). Por isso, o output_config usa o campo d_c (Débito/Crédito) como fonte de verdade para regras de sinal, pois é mais confiável.
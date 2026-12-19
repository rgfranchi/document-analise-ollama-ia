# 🤖 Integração com a IA (Ollama)

O sistema utiliza o Ollama para rodar modelos de linguagem localmente (ex: qwen2.5:14b), garantindo privacidade total dos dados.

## Responsabilidade da IA (e só dela)

A IA **extrai** dados estruturados de texto não estruturado (o texto do PDF). **Ela não decide sinal, não agrupa, não formata, não mapeia ativos.** Tudo isso é responsabilidade do `FormatterService` + `AggregationService` (regras no `output_config`) e do `asset_mapping.json`.

**Contrato da IA (o que ela deve retornar):**
- `corretora`: nome curto em MAIÚSCULAS (ex: `"RICO"`).
- `transacoes`: lista de objetos, cada um com `ativo`, `data`, `d_c`, `quantidade`, `valor_unitario`, `valor_total`.
- **Valores sempre POSITIVOS** (`quantidade`, `valor_unitario`, `valor_total`) — o sinal é aplicado pelo Python (`row_conditions`), não pela IA.
- **`d_c`**: `"D"` (compra/débito) ou `"C"` (venda/crédito) — é a **fonte de verdade** para o sinal.
- **Linhas repetidas**: cada linha da tabela é uma transação separada; a IA **não** agrupa, resume ou pula linhas idênticas.

## O Segredo: JSON Schema

Em vez de pedir "extraia os dados", nós enviamos um JSON Schema (o `fields_schema` do template) para o Ollama. Isso força o modelo a retornar um JSON perfeitamente formatado, sem alucinações ou textos extras.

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
          "data": { "type": "string" },
          "d_c": { "type": "string", "enum": ["D", "C"] },
          "quantidade": { "type": "integer" },
          "valor_unitario": { "type": "number" },
          "valor_total": { "type": "number" }
        },
        "required": ["ativo", "data", "d_c", "quantidade", "valor_unitario", "valor_total"]
      }
    }
  },
  "required": ["transacoes"]
}

Nota: o schema **não** deve ter `minimum: 0` para forçar positivo — o `minimum` é rejeição (o Ollama regenera), não transformação (`abs`). A normalização de sinal é regra de output (`row_conditions` / `transforms`), não de schema. Se o modelo retornar negativo, o `always: abs` no `row_conditions` normaliza antes de inverter.

## Prompt: objetivo e sem tratamento

O prompt (`.md`) deve ser **objetivo** e instruir a IA a **apenas extrair**, sem aplicar sinal ou tratar valores:

- "NÃO aplique sinal. NÃO inverta. NÃO negue. NÃO trate. Apenas copie os números como estão na nota, sempre positivos."
- "NÃO remova sufixos do ativo (ON NM, PN N2, UNT N2, etc.). Copie o nome exatamente como está no texto."
- Few-shot com exemplo concreto (valores positivos, mesmo com `d_c: "D"`).
- Verificação de contagem: "Conte as linhas de transação no texto; conte os objetos no array `transacoes`; os números devem ser iguais."

## Normalização de texto (antes da IA)

O `DocumentService.normalize_whitespace` colapsa múltiplos espaços/tabs em um único espaço, por linha, **antes** de enviar o texto à IA. Isso garante que `"ALUPAR          UNT N2"` vire `"ALUPAR UNT N2"` e que o `asset_mapping.json` (com espaço único) resolva corretamente. A normalização é responsabilidade do `DocumentService` (camada de extração), não do `FormatterService`.

## Limitações Conhecidas

*   A IA pode errar a leitura de tabelas muito bagunçadas. Por isso, o recurso de seleção de páginas foi implementado (para enviar apenas a página que contém a tabela).
*   A IA pode confundir letras (ex: C e V). Por isso, o `output_config` usa o campo `d_c` (Débito/Crédito) como fonte de verdade para regras de sinal, pois é mais confiável.
*   A IA pode variar a forma do nome do ativo entre notas (com/sem sufixo). O `asset_mapping.json` deve cobrir as variações conhecidas; o prompt instrui a preservar os sufixos.
*   A IA pode aplicar sinal por conta própria (apesar do prompt). O `always: abs` no `row_conditions` normaliza; o log `[IA CRU]` mostra o retorno cru para auditoria.
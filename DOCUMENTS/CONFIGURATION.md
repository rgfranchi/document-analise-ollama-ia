# ⚙️ Configuração e Templates

O coração da flexibilidade do sistema está nos arquivos JSON dentro da pasta config/.

## 1. templates.json (A Receita do Documento)

Este arquivo define como cada tipo de documento deve ser processado. Ele está dividido em categorias (pdf e texto).

### Estrutura de um Template

*   name: Nome exibido na interface.
*   file_regex: Regex para buscar os arquivos na pasta (ex: .*NotaCorretagem.*\.pdf).
*   pdf_password: Senha do PDF (se houver).
*   prompt: Instrução para a IA (quanto mais específica, melhor).
*   fields_schema: O JSON Schema que a IA deve seguir (tipos, campos obrigatórios).
*   output_config: As regras de formatação e cálculo.

### O Bloco output_config (Motor de Regras)

*   array_key: A chave do JSON que contém a lista de itens (ex: transacoes).
*   row_conditions: Regras aplicadas linha a linha antes de agrupar.
    Ex: "quantidade": {"source": "d_c", "equals": "C", "action": "* -1"}
*   group_by: Colunas usadas para agrupar os dados (ex: ["data", "ativo"]).
*   aggregations: Operações matemáticas aplicadas ao grupo.
    Ex: "valor": {"operation": "sum"}
*   column_transforms: Transformações aplicadas após o agrupamento.
    *   map_asset: Aplica o De/Para usando o asset_mapping.json.
    *   math: Executa uma fórmula matemática (ex: "abs(valor) / abs(quantidade)").

## 2. asset_mapping.json (De/Para de Ativos)

Dicionário que mapeia o nome longo extraído pela IA para o ticker curto.

{
  "BBSEGURIDADE ON NM": "BBSE3",
  "PETROBRAS PN N2": "PETR4"
}

## 3. settings.json (Configurações Globais)

Armazena preferências do usuário (pasta, último arquivo processado) e regras globais de formatação (como o separador decimal: vírgula ou ponto).
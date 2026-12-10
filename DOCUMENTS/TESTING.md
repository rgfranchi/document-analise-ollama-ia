# 🧪 Testes e Qualidade de Código

A aplicação utiliza o pytest para garantir que a lógica de negócio (especialmente o motor de formatação) não quebre com novas alterações.

## Como Rodar os Testes

Na raiz do projeto, com o ambiente virtual ativado, execute:

pytest -v

## Estrutura dos Testes

Os testes ficam junto ao código (arquivos *_test.py).

*   src/services/formatter_service_test.py: Testa o motor de formatação.
    *   Verifica se as regras de sinal (row_conditions) estão corretas.
    *   Verifica se o agrupamento e a soma (aggregations) estão corretos.
    *   Verifica se o cálculo do preço médio (column_transforms) está exato.

## Boas Práticas

*   Sempre que criar uma nova regra no templates.json (ex: uma nova fórmula matemática), adicione um teste correspondente no formatter_service_test.py.
*   Use mocks para funções que dependem de arquivos externos (como o map_asset_name), para que os testes rodem rápido e de forma isolada.
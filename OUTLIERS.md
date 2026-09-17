# Outliers por grupo de produto

Gerado por `uv run main.py` a partir de `output/silver.csv`. É outlier
todo registro cujo `valor_venda` fica acima de Q3 + 1,5 x IQR da sua
classe — o mesmo limite do bigode superior no boxplot. As vendas do mesmo
produto foram consolidadas, com a contagem de lojas distintas que o
venderam acima do limite.

| Grupo | Limite | Produtos | Ocorrências |
|---|---:|---:|---:|
| AC1 — uso interno | acima de R$ 26,82 | 0 | 0 |
| AC2 — uso externo | acima de R$ 54,67 | 1 | 2 |
| AC3 — flexível | acima de R$ 64,85 | 2 | 6 |

## AC1 — uso interno

Critério: valor de venda acima de R$ 26,82. Nenhum outlier.

## AC2 — uso externo

Critério: valor de venda acima de R$ 54,67. 1 produto em 2 vendas.

| GTIN | Descrição | Lojas | Vendas | Preço mínimo | Preço máximo |
|---|---|---:|---:|---:|---:|
| 7897255904138 | ARGAM QUARTZOLIT ACII 20KG 1 | 2 | 2 | R$ 56,47 | R$ 56,71 |

## AC3 — flexível

Critério: valor de venda acima de R$ 64,85. 2 produtos em 6 vendas.

| GTIN | Descrição | Lojas | Vendas | Preço mínimo | Preço máximo |
|---|---|---:|---:|---:|---:|
| 7897255908075 | ARGAMASSA EXT SC20KG ACIII FLEX CZ QUART SC0001SC | 5 | 5 | R$ 74,40 | R$ 83,78 |
| — | ARGAMASSA ACIII - BRANCA QUALITMAX SC 20KG - QUALITMAX | 1 | 1 | R$ 75,00 | R$ 75,00 |

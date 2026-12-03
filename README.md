# Sobre

Projeto criado para atividade de Ciência de Dados, disciplina ministrada pelo professor Dr. Edison Camilo, no curso Bacharelado em Sistemas de Informação, no Instituto Federal de Alagoas.

Dupla:

* Pedro Roberto
* Marina Medeiros

Escolhemos analisar a argamassa colante, no saco de 20 kg, vendida em Maceió,
usando as notas fiscais públicas da Sefaz-AL. A ideia foi ver quanto o preço
muda de uma loja para outra e de uma classe para outra.

## Requisitos:

* Chave de API da Sefaz-AL
* UV (https://docs.astral.sh/uv/getting-started/installation/)

### Como executar: 

Criar arquivo `.env`, sendo cópia de `.env.example`, preenchendo o campo `SEFAZ_TOKEN`.

Instalar as bibliotecas e executar os comandos:

```bash
uv sync
uv run main.py
```

Para o Exercício 4 (área de revestimentos, 5 produtos: argamassa AC1, AC2 e
AC3, rejunte de 1 kg e espaçador), use o modo `revestimentos`. Os arquivos vão
para `output/revestimentos/`:

```bash
uv run main.py revestimentos
```

Para testar o filtro e a classificação sem usar a API:

```bash
uv run test_transform.py
```

O pipeline cria a pasta `output` na raiz do projeto, com os arquivos:

* bronze.csv
    * Dados brutos da API, buscando por `argamassa` e `cimentcola` (muitas
      lojas cadastram o produto só como "cimentcola").
    * Cada linha tem o produto e a loja (CNPJ, razão social, nome fantasia e
      bairro). Precisamos da loja para comparar o preço do mesmo produto entre
      estabelecimentos.
    * Se o arquivo já existir, a API não é chamada de novo. Para refazer a
      coleta, apague `output/bronze.csv`.
* silver.csv
    * Só os sacos de 20 kg de argamassa colante, separados em `ac1`, `ac2` e
      `ac3` conforme a ABNT NBR 14081.
* charts/
    * `boxplot_precos_classe.png`: preço por classe
    * `dispersao_por_produto.png`: o mesmo código de barras em várias lojas
    * um histograma com curva KDE para cada classe

O `main.py` também gera o arquivo OUTLIERS.md na raiz.

### Como um produto entra na base

Usamos a classe da norma (NBR 14081) para filtrar e classificar ao mesmo tempo.
Filtrar pela palavra "argamassa" não funcionava: `AC1 REDIMAX 20KG` é argamassa
colante e não tem essa palavra, e `GRAUTE SUPER 25KG` tem a palavra mas não é
argamassa colante.

| Regra | Efeito |
|---|---|
| Descrição tem `AC1`/`ACI`, `AC2`/`ACII` ou `AC3`/`ACIII` | entra, já classificado |
| Descrição tem peso diferente de 20 kg (`1KG`, `5KG`, `25KG`) | sai (sachê ou embalagem diferente) |
| Venda a granel (`POR KG`, `A GRANEL`) | sai |
| Descrição sem peso | entra, porque a maioria das lojas não escreve o peso do saco de 20 kg |

Das 492 linhas coletadas, ficaram 336 vendas de 117 lojas em 45 bairros.

### Grupos

| Classe | Uso segundo a norma | n | Lojas |
|---|---|---:|---:|
| `ac1` | interno, áreas secas | 111 | 78 |
| `ac2` | externo, fachadas e áreas molhadas | 124 | 84 |
| `ac3` | flexível, porcelanato e piso sobre piso | 101 | 82 |

Os grupos não se misturam e ficaram com tamanhos parecidos. A classe já vem
escrita na descrição do produto, então não precisamos criar nenhum critério
próprio.

## Análise exploratória

Base: 336 vendas em 117 lojas de Maceió, de 08/09 a 16/09/2026.

### Preço por classe

![Boxplot dos preços por classe](output/charts/boxplot_precos_classe.png)

| Classe | P25 | Mediana | P75 |
|---|---:|---:|---:|
| AC1 (uso interno) | R$ 15,00 | R$ 17,00 | R$ 19,73 |
| AC2 (uso externo) | R$ 25,46 | R$ 30,51 | R$ 37,14 |
| AC3 (flexível) | R$ 31,77 | R$ 35,00 | R$ 45,00 |

A mediana da AC2 é 79% maior que a da AC1 (R$ 13,51 a mais). Da AC2 para a
AC3 a diferença é de 15% (R$ 4,49). A maior diferença de preço está entre
argamassa para uso interno e para uso externo.

As caixas da AC2 e da AC3 se sobrepõem bastante, então em muitas lojas uma
AC3 sai pelo preço de uma AC2 em outra.

### Mesmo produto em lojas diferentes

![Dispersão de preço do mesmo produto entre lojas](output/charts/dispersao_por_produto.png)

Para comparar o mesmo produto, agrupamos as vendas pelo código de barras
(GTIN), já que cada loja escreve a descrição de um jeito. Há 14 produtos com
4 ou mais vendas no período. Entre eles, a diferença entre o menor e o maior
preço tem mediana de 41,5% (R$ 9,44) e chega a 103%.

| Produto | Lojas | Menor | Maior | Variação |
|---|---:|---:|---:|---:|
| ARGAMASSA COLANTE ACI 20KG RHOTA | 8 | R$ 8,82 | R$ 17,90 | +103% |
| ARGAMASSA EXT SC20KG ACIII FLEX CZ QUART SC0001SC | 12 | R$ 47,65 | R$ 83,78 | +76% |
| ARGAMASSA QUALITY ACII SC C/20KG | 8 | R$ 23,00 | R$ 40,00 | +74% |

A AC1 da Rhota custou R$ 8,82 numa loja e R$ 17,90 em outra, na mesma semana.
Na maioria dos produtos, porém, a diferença entre lojas (mediana de R$ 9,44)
é menor que a diferença entre AC1 e AC2 (R$ 13,51). Ou seja, a classe ainda
pesa mais no preço, mas pesquisar a loja pode valer a pena: na AC3 flexível da
Quartzolit, a diferença entre lojas passa de R$ 36.

Os produtos com menor variação foram a AC2 Varandas e Quintais da Quartzolit
(+12%) e a AC3 Porcelanato Interno (+23%).

### Distribuições e outliers

Os outliers estão listados em [OUTLIERS.md](OUTLIERS.md), gerado junto com os
gráficos. Consideramos outlier toda venda acima de Q3 + 1,5 × IQR da sua
classe, que é o mesmo limite do bigode do boxplot.

| Classe | Limite | Produtos | Vendas |
|---|---:|---:|---:|
| AC1 (uso interno) | acima de R$ 26,82 | 0 | 0 |
| AC2 (uso externo) | acima de R$ 54,67 | 1 | 2 |
| AC3 (flexível) | acima de R$ 64,85 | 2 | 6 |

São poucos outliers (8 vendas de 336). Sete delas são de dois produtos da
Quartzolit (uma AC2 e a AC3 flexível) e a outra é uma AC3 da Qualitmax.

#### AC1 (uso interno)

![Distribuição dos preços da AC1](output/charts/distribuicao_ac1.png)

#### AC2 (uso externo)

![Distribuição dos preços da AC2](output/charts/distribuicao_ac2.png)

#### AC3 (flexível)

![Distribuição dos preços da AC3](output/charts/distribuicao_ac3.png)

## Limitações

* Só 45% das vendas têm código de barras. As outras usam um código interno da
  loja, que não serve para comparar o mesmo produto entre lojas. A análise do
  mesmo produto usa só as vendas com GTIN.
* O código interno se repete entre lojas. Por exemplo, o código `3` é uma AC1
  na Casa da Construção e uma AC3 na Casa das Argamassas. Por isso a descrição
  é padronizada usando CNPJ + código. Usando só o código, 9 vendas de AC3
  acabavam contadas como AC1.
* Quando a descrição não tem peso, consideramos que é o saco de 20 kg.
* A API só retorna os últimos 10 dias, então não dá para ver variação de preço
  ao longo do tempo.
* Não separamos o efeito do bairro. Parte da diferença entre lojas pode ser
  por localização. O bairro está no `silver.csv` caso alguém queira analisar.

"""Levantamento de outliers de preço por grupo, em Markdown.

O limite é o mesmo que o boxplot desenha: Q3 + 1,5 x IQR. Assim a tabela e o
gráfico contam a mesma história, sem limite escolhido no olho.
"""

import pandas as pd

from .charts.plots import GRUPOS


def limite_superior(precos):
    q1, q3 = precos.quantile(0.25), precos.quantile(0.75)
    return q3 + 1.5 * (q3 - q1)


def outliers_do_grupo(df, grupo):
    dados = df.loc[df["grupo"].eq(grupo)].dropna(subset=["valor_venda"])
    if dados.empty:
        return None, pd.DataFrame()

    limite = limite_superior(dados["valor_venda"])
    acima = dados[dados["valor_venda"] > limite].copy()
    if acima.empty:
        return limite, pd.DataFrame()

    # O código é interno de cada loja, então não serve de chave: o mesmo
    # produto se junta pelo código de barras e, quando ele falta, pela
    # descrição.
    acima["produto"] = acima["gtin"].fillna(acima["descricao"])

    consolidado = (
        acima.groupby("produto", as_index=False)
        .agg(
            descricao=("descricao", lambda s: s.mode().iat[0]),
            gtin=("gtin", "first"),
            lojas=("cnpj", "nunique"),
            ocorrencias=("valor_venda", "size"),
            minimo=("valor_venda", "min"),
            maximo=("valor_venda", "max"),
        )
        .sort_values("maximo", ascending=False)
    )
    return limite, consolidado


def plural(quantidade, palavra):
    if quantidade == 1:
        return f"1 {palavra}"
    return f"{quantidade} {palavra}s"


def reais(valor):
    return f"R$ {valor:,.2f}".replace(",", "@").replace(".", ",").replace("@", ".")


def escreve_outliers(csv_file, arquivo_md):
    df = pd.read_csv(csv_file, dtype={"gtin": "string", "cnpj": "string"})
    df["valor_venda"] = pd.to_numeric(df["valor_venda"], errors="coerce")

    presentes = set(df["grupo"])
    apurado = {grupo: outliers_do_grupo(df, grupo) for grupo in GRUPOS if grupo in presentes}

    linhas = [
        "# Outliers por grupo de produto",
        "",
        "Gerado por `uv run main.py` a partir de `output/silver.csv`. É outlier",
        "todo registro cujo `valor_venda` fica acima de Q3 + 1,5 x IQR da sua",
        "classe — o mesmo limite do bigode superior no boxplot. As vendas do mesmo",
        "produto foram consolidadas, com a contagem de lojas distintas que o",
        "venderam acima do limite.",
        "",
        "| Grupo | Limite | Produtos | Ocorrências |",
        "|---|---:|---:|---:|",
    ]
    for grupo, (limite, tabela) in apurado.items():
        if limite is None:
            continue
        linhas.append(
            f"| {GRUPOS[grupo]['rotulo']} | acima de {reais(limite)} "
            f"| {len(tabela)} | {int(tabela['ocorrencias'].sum()) if len(tabela) else 0} |"
        )

    for grupo, (limite, tabela) in apurado.items():
        if limite is None:
            continue
        linhas += ["", f"## {GRUPOS[grupo]['rotulo']}", ""]
        if tabela.empty:
            linhas.append(
                f"Critério: valor de venda acima de {reais(limite)}. Nenhum outlier."
            )
            continue
        linhas += [
            f"Critério: valor de venda acima de {reais(limite)}. "
            f"{plural(len(tabela), 'produto')} em "
            f"{plural(int(tabela['ocorrencias'].sum()), 'venda')}.",
            "",
            "| GTIN | Descrição | Lojas | Vendas | Preço mínimo | Preço máximo |",
            "|---|---|---:|---:|---:|---:|",
        ]
        for linha in tabela.itertuples():
            linhas.append(
                f"| {linha.gtin if pd.notna(linha.gtin) else '—'} "
                f"| {linha.descricao} | {linha.lojas} "
                f"| {linha.ocorrencias} | {reais(linha.minimo)} | {reais(linha.maximo)} |"
            )

    arquivo_md.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return arquivo_md

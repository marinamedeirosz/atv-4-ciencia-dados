from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")

from .files import salva_grafico
from .plots import (
    GRUPOS,
    GRUPOS_CLASSE,
    boxplot_precos_por_grupos,
    dispersao_por_produto,
    histograma_kde_por_grupo,
)


def carrega_dados(csv_file):
    # gtin e cnpj são códigos, não números: sem dtype o pandas os lê como
    # float e o código de barras perde dígitos.
    df = pd.read_csv(csv_file, dtype={"gtin": "string", "cnpj": "string"})
    campos = ["grupo", "valor_venda"]
    ausentes = [campo for campo in campos if campo not in df.columns]
    if ausentes:
        raise ValueError(f"Colunas obrigatórias ausentes: {', '.join(ausentes)}")

    df["grupo"] = df["grupo"].astype("string").str.strip()
    df["valor_venda"] = pd.to_numeric(df["valor_venda"], errors="coerce")
    df["valor_venda"] = df["valor_venda"].replace(
        [float("inf"), -float("inf")], float("nan")
    )

    if df["valor_venda"].isna().all():
        raise ValueError("O CSV precisa conter preços de venda numéricos.")

    return df


def remove_graficos_anteriores(output_folder):
    """A pasta é gerada por inteiro a cada execução, então limpar tudo evita
    que um gráfico de um recorte antigo fique para trás quando os grupos
    mudarem."""
    for arquivo in output_folder.glob("*.png"):
        arquivo.unlink()


def generate_charts(csv_file="output/silver.csv", output_folder="output/charts"):
    df = carrega_dados(csv_file)
    output_folder = Path(output_folder)
    output_folder.mkdir(parents=True, exist_ok=True)
    remove_graficos_anteriores(output_folder)

    arquivos = []

    fig = boxplot_precos_por_grupos(
        df,
        GRUPOS_CLASSE,
        "Preço do saco de 20 kg por classe ABNT NBR 14081",
    )
    if fig is not None:
        arquivos.append(salva_grafico(fig, output_folder, "boxplot_precos_classe.png"))

    fig = dispersao_por_produto(df)
    if fig is not None:
        arquivos.append(
            salva_grafico(fig, output_folder, "dispersao_por_produto.png")
        )

    for grupo in GRUPOS:
        fig = histograma_kde_por_grupo(df, grupo)
        if fig is not None:
            arquivos.append(
                salva_grafico(fig, output_folder, f"distribuicao_{grupo}.png")
            )

    return arquivos

import math

import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.ticker import PercentFormatter


GRUPOS = {
    "ac1": {
        "rotulo": "AC1 — uso interno",
        "cor": "#4C78A8",
    },
    "ac2": {
        "rotulo": "AC2 — uso externo",
        "cor": "#F58518",
    },
    "ac3": {
        "rotulo": "AC3 — flexível",
        "cor": "#E45756",
    },
    "rejunte": {
        "rotulo": "Rejunte — 1 kg",
        "cor": "#54A24B",
    },
    "espacador": {
        "rotulo": "Espaçador",
        "cor": "#B279A2",
    },
}

GRUPOS_CLASSE = ("ac1", "ac2", "ac3")


def precos_do_grupo(df, grupo):
    return df.loc[df["grupo"].eq(grupo), "valor_venda"].dropna()


def marcacoes_eixo_precos(valor_minimo, valor_maximo, intervalo=5):
    marcacoes = [valor_minimo]
    valor = math.ceil(valor_minimo / intervalo) * intervalo

    while valor < valor_maximo:
        distante_dos_limites = (
            valor - valor_minimo >= intervalo / 2
            and valor_maximo - valor >= intervalo / 2
        )
        if distante_dos_limites:
            marcacoes.append(valor)
        valor += intervalo

    if not math.isclose(valor_minimo, valor_maximo):
        marcacoes.append(valor_maximo)

    return marcacoes


def formata_preco(valor):
    if math.isclose(valor, round(valor)):
        return f"{valor:.0f}"
    return f"{valor:.2f}".replace(".", ",")


def boxplot_precos_por_grupos(df, grupos, titulo):
    dados = []
    rotulos = []
    cores = []

    for grupo in grupos:
        configuracao = GRUPOS[grupo]
        precos = precos_do_grupo(df, grupo)
        if precos.empty:
            continue

        dados.append(precos)
        rotulos.append(f"{configuracao['rotulo']} (n={len(precos)})")
        cores.append(configuracao["cor"])

    if not dados:
        return None

    fig, ax = plt.subplots(figsize=(11, 7), layout="constrained")
    elementos = ax.boxplot(
        dados,
        tick_labels=rotulos,
        orientation="horizontal",
        patch_artist=True,
        medianprops={"color": "black", "linewidth": 1.5},
    )

    for caixa, cor in zip(elementos["boxes"], cores):
        caixa.set_facecolor(cor)
        caixa.set_alpha(0.75)

    ax.set(
        title=titulo,
        xlabel="Valor de venda (R$)",
        ylabel="Grupo",
    )
    ax.invert_yaxis()
    ax.grid(axis="x", linestyle=":", alpha=0.4)

    return fig


def histograma_kde_por_grupo(df, grupo):
    precos = precos_do_grupo(df, grupo)
    if precos.empty:
        return None

    configuracao = GRUPOS[grupo]
    valor_minimo = precos.min()
    valor_maximo = precos.max()
    marcacoes = marcacoes_eixo_precos(valor_minimo, valor_maximo)
    largura = min(30, max(10, len(marcacoes) * 0.22))

    fig, ax = plt.subplots(figsize=(largura, 7), layout="constrained")
    sns.histplot(
        x=precos,
        bins="auto",
        kde=True,
        stat="percent",
        color=configuracao["cor"],
        edgecolor="white",
        alpha=0.4,
        kde_kws={"cut": 0, "clip": (valor_minimo, valor_maximo)},
        line_kws={"linewidth": 2},
        ax=ax,
    )
    ax.set(
        title=f"Histograma e KDE - {configuracao['rotulo']} (n={len(precos)})",
        xlabel="Valor de venda (R$)",
        ylabel="Percentual do grupo (%)",
    )
    ax.set_xlim(valor_minimo, valor_maximo)
    ax.set_xticks(marcacoes, labels=[formata_preco(valor) for valor in marcacoes])
    ax.tick_params(axis="x", labelrotation=90, labelsize=7)
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=100))
    ax.grid(axis="y", linestyle=":", alpha=0.4)

    return fig


def dispersao_por_produto(df, minimo_vendas=4, maximo_produtos=15):
    """Quanto o mesmo produto varia de preço entre lojas.

    Agrupa pelo GTIN, que é o código de barras: a mesma embalagem cadastrada
    com descrições diferentes em cada loja continua sendo o mesmo saco. Só
    entram os GTINs com vendas suficientes para a faixa significar algo.
    """
    vendas = df.dropna(subset=["gtin", "valor_venda"])
    if vendas.empty:
        return None

    por_gtin = vendas.groupby("gtin")
    resumo = por_gtin.agg(
        vendas=("valor_venda", "size"),
        lojas=("cnpj", "nunique"),
        minimo=("valor_venda", "min"),
        maximo=("valor_venda", "max"),
        grupo=("grupo", "first"),
        rotulo=("descricao", lambda s: s.mode().iat[0]),
    )
    resumo = resumo[resumo["vendas"] >= minimo_vendas]
    if resumo.empty:
        return None

    resumo["variacao"] = 100 * (resumo["maximo"] - resumo["minimo"]) / resumo["minimo"]
    resumo = resumo.nlargest(maximo_produtos, "variacao").sort_values("variacao")

    fig, ax = plt.subplots(figsize=(13, 0.62 * len(resumo) + 2.5), layout="constrained")

    for posicao, (gtin, linha) in enumerate(resumo.iterrows()):
        cor = GRUPOS[linha["grupo"]]["cor"]
        ax.plot(
            [linha["minimo"], linha["maximo"]], [posicao, posicao],
            color=cor, linewidth=2.5, alpha=0.5, zorder=1,
        )
        ax.scatter(
            vendas.loc[vendas["gtin"].eq(gtin), "valor_venda"],
            [posicao] * int(linha["vendas"]),
            color=cor, s=45, edgecolor="white", linewidth=0.8, zorder=2,
        )
        ax.annotate(
            f"+{linha['variacao']:.0f}%",
            (linha["maximo"], posicao),
            textcoords="offset points", xytext=(9, 0),
            va="center", fontsize=8, color=cor, fontweight="bold",
        )

    rotulos = [
        f"{linha['rotulo'][:52]}  ({int(linha['lojas'])} lojas)"
        for _, linha in resumo.iterrows()
    ]
    ax.set_yticks(range(len(resumo)), labels=rotulos, fontsize=8)
    ax.set(
        title="Mesmo produto, preços diferentes — por código de barras",
        xlabel="Valor de venda (R$)",
    )
    ax.margins(x=0.12)
    ax.grid(axis="x", linestyle=":", alpha=0.4)

    manchas = [
        plt.Line2D([], [], color=config["cor"], marker="o", linestyle="",
                   label=config["rotulo"])
        for chave, config in GRUPOS.items()
        if chave in set(resumo["grupo"])
    ]
    ax.legend(handles=manchas, loc="lower right", frameon=False, fontsize=8)

    return fig

import pandas as pd


UNIDADES_PADRONIZADAS = {
    "UND": "UN",
    "un": "UN",
    "Und": "UN",
    "UNI": "UN",
    "UNID": "UN",
    "UNIDA": "UN",
    "UN0001": "UN",
    "Un": "UN",
    "SACO": "SC",
    "SAC": "SC",
    "SC0001": "SC",
    "PCE": "PC",
    "Peca": "PC",
}

# A classe da ABNT NBR 14081 é o que identifica a argamassa colante e, ao mesmo
# tempo, o que a classifica. A palavra "argamassa" não serve para nenhuma das
# duas coisas: `AC1 REDIMAX 20KG` é argamassa e não a traz, e `GRAUTE 25KG` não
# é argamassa colante.
CLASSES = {
    "ac1": r"\bAC\s?-?\s?(?:1|I)\b",
    "ac2": r"\bAC\s?-?\s?(?:2|II)\b",
    "ac3": r"\bAC\s?-?\s?(?:3|III)\b",
}

# Peso declarado na descrição: 20KG, 20 KG, 5KG.
PADRAO_PESO = r"\b(\d{1,3})\s?KG?\b"

# O saco de argamassa colante é de 20 kg. Quando a descrição declara outro
# peso, é sachê de varejo ou embalagem especial: preço não comparável.
PESO_PADRAO_KG = 20

# Modo revestimentos: produto -> (padrão na descrição, peso da embalagem em kg).
# Sem peso fixo (None), qualquer embalagem entra.
OUTROS_PRODUTOS = {
    "rejunte": (r"\bREJUNT", 1),
    "espacador": (r"\bESPA[CÇ]ADOR", None),
}

PADRAO_GRANEL = r"\b(?:POR\s?KG|A\s?GRANEL|GRANEL)\b"

COLUNAS_SAIDA = [
    "codigo",
    "gtin",
    "descricao",
    "unidade_medida",
    "grupo",
    "cnpj",
    "nome_fantasia",
    "bairro",
    "data_venda",
    "valor_declarado",
    "valor_venda",
]


def transform_data(csv_file, modo="argamassa"):
    df = pd.read_csv(csv_file)

    df = df.dropna(how="all")

    df = normaliza_descricao_por_campo(df, "descricao_sefaz")
    df = normaliza_descricao_por_campo(df, chave_interna_da_loja(df))

    df["descricao"] = (
        df["descricao"]
        .astype("string")
        .str.strip()
        .str.upper()
        .str.replace(r"""[*"'“”„‟‘’‚‛`]""", "", regex=True)
    )

    df["unidade_medida"] = (
        df["unidade_medida"].astype("string").str.strip().replace(UNIDADES_PADRONIZADAS)
    )
    df["gtin"] = df["gtin"].astype("string").str.strip()
    df.loc[df["gtin"].str.len().lt(8).fillna(True), "gtin"] = pd.NA

    df = df.drop_duplicates()
    argamassa = agrupa_por_classe(df[eh_saco_padrao(df)])

    if modo == "revestimentos":
        df = pd.concat([argamassa, agrupa_outros_produtos(df)], ignore_index=True)
    else:
        df = argamassa

    df = df[COLUNAS_SAIDA]
    df = df.sort_values(by=["grupo", "descricao"], kind="stable")

    return df.reset_index(drop=True)


def eh_saco_padrao(df):
    """Mantém só o saco de 20 kg de argamassa colante.

    Um item sem peso na descrição é mantido: no cadastro dessas lojas o saco de
    20 kg é o padrão e a maioria não se dá ao trabalho de escrever o peso. Já
    quem escreve `5KG` ou `1KG` está vendendo outra embalagem.
    """
    descricao = df["descricao"].astype("string")

    peso = pd.to_numeric(
        descricao.str.extract(PADRAO_PESO, expand=False), errors="coerce"
    )
    peso_divergente = peso.notna() & peso.ne(PESO_PADRAO_KG)
    granel = descricao.str.contains(PADRAO_GRANEL, case=False, na=False, regex=True)

    return tem_classe(descricao) & ~peso_divergente & ~granel


def agrupa_outros_produtos(df):
    """Rejunte e espaçador, sem as argamassas (que já foram classificadas)."""
    descricao = df["descricao"].astype("string")
    peso = pd.to_numeric(
        descricao.str.extract(PADRAO_PESO, expand=False), errors="coerce"
    )
    granel = descricao.str.contains(PADRAO_GRANEL, case=False, na=False, regex=True)
    livre = ~tem_classe(descricao) & ~granel

    dataframes = []
    for nome, (padrao, peso_kg) in OUTROS_PRODUTOS.items():
        mascara = livre & descricao.str.contains(padrao, case=False, na=False, regex=True)
        if peso_kg is not None:
            mascara &= ~(peso.notna() & peso.ne(peso_kg))
        grupo = df.loc[mascara].copy()
        grupo["grupo"] = nome
        dataframes.append(grupo)

    return pd.concat(dataframes, ignore_index=True)


def tem_classe(descricao):
    marcado = False
    for padrao in CLASSES.values():
        marcado = marcado | descricao.str.contains(
            padrao, case=False, na=False, regex=True
        )
    return marcado


def agrupa_por_classe(df):
    descricao = df["descricao"].astype("string")

    dataframes = []
    for nome, padrao in CLASSES.items():
        grupo = df.loc[
            descricao.str.contains(padrao, case=False, na=False, regex=True)
        ].copy()
        grupo["grupo"] = nome
        dataframes.append(grupo)

    return pd.concat(dataframes, ignore_index=True)


def chave_interna_da_loja(df):
    """O `codigo` é interno de cada loja e se repete entre elas.

    Na base, o código 3 é uma AC1 na Casa da Construção e uma AC3 na Casa das
    Argamassas. Normalizar a descrição só pelo código funde os dois produtos e
    joga as vendas de uma classe dentro da outra, então a chave precisa do
    CNPJ junto.
    """
    return df["cnpj"].astype("string") + "|" + df["codigo"].astype("string")


def normaliza_descricao_por_campo(df, campo):
    chave = (campo if isinstance(campo, pd.Series) else df[campo])
    chave = chave.astype("string").str.strip()
    descricao = df["descricao"].astype("string").str.strip().replace("", pd.NA)

    grupos_validos = chave.notna() & chave.ne("") & chave.duplicated(keep=False)

    descricao_do_grupo = descricao.groupby(chave).transform("first")

    df.loc[grupos_validos, "descricao"] = descricao_do_grupo.loc[grupos_validos]

    return df

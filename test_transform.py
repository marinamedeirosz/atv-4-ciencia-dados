"""Checagem do filtro e da classificação de argamassa: uv run test_transform.py"""

import csv
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.transform import transform_data
from src.charts import generate_charts

LOJA_A = ("11111111000100", "CASA A")
LOJA_B = ("22222222000200", "CASA B")

# (codigo, descricao, unidade, valor, loja, gtin, grupo esperado)
CASOS = [
    ("1", "ARGAMASSA AC1 INTERNA CIMENTCOLA 20KG QUARTZOLIT", "SC", 19.90, LOJA_A, "7897255904060", "ac1"),
    ("2", "ARGAMASSA AC-II 20 KG RHOTA", "UN", 30.00, LOJA_A, "7897255904138", "ac2"),
    ("4", "ARGAMASSA ACIII FLEXIVEL 20 KG CINZA", "SC", 40.00, LOJA_A, "7897255908075", "ac3"),
    # Sem peso na descrição: o saco de 20 kg é o padrão do cadastro.
    ("5", "ARGAMASSA ACI RHOTA", "UN", 18.00, LOJA_B, "0", "ac1"),
    # Sem a palavra "argamassa": a classe é que identifica o produto.
    ("6", "AC1 REDIMAX 20KG", "SC", 16.90, LOJA_B, "0", "ac1"),
    ("7", "VOTOMASSA 20KG AC3", "UN", 38.00, LOJA_B, "0", "ac3"),
    # Nada disso é argamassa colante de saco padrão.
    ("8", "ARGAMASSA AC2 1KG - USO EXT", "UN", 2.00, LOJA_A, "0", None),
    ("9", "ARGAMASSA POR KG ACIII RHOTA", "KG", 3.50, LOJA_A, "0", None),
    ("10", "GRAUTE SUPER 25KG QUARTZOLIT UN", "SC", 65.90, LOJA_A, "0", None),
    ("11", "REJUNTAMENTO PORCELANATO BEGE 1KG QUARTZOLIT", "UN", 22.25, LOJA_B, "0", None),
    ("12", "ARGAMASSA DE ASSENTAMENTO 20KG", "SC", 14.00, LOJA_B, "0", None),
    # Mesmo código interno em lojas diferentes, produtos diferentes: a
    # descrição de uma não pode vazar para a outra.
    ("3", "ARGA CERAMICA INTERNA-(ACI)-20KG", "SC", 20.00, LOJA_A, "0", "ac1"),
    ("3", "ARGAMASSA AC-III PISO SOBRE PISO 20KG", "SC", 29.00, LOJA_B, "0", "ac3"),
]

# Modo revestimentos: as mesmas argamassas, mais rejunte de 1 kg e espaçador.
ESPERADO_REVESTIMENTOS = {"11": "rejunte"}  # o rejuntamento de 1 kg passa a contar
EXTRAS = [
    ("20", "REJUNTE CIMENTICIO CINZA 1KG QUARTZOLIT", "UN", 9.90, LOJA_A, "0", "rejunte"),
    ("21", "REJUNTE FLEXIVEL 5KG BRANCO", "UN", 35.00, LOJA_A, "0", None),
    ("22", "ESPACADOR NIVELADOR 2MM C/100", "PC", 6.50, LOJA_B, "0", "espacador"),
    ("23", "ESPAÇADOR PLASTICO 3MM", "PC", 4.00, LOJA_B, "0", "espacador"),
]


def roda(casos, modo, tmp):
    bronze = tmp / f"bronze_{modo}.csv"
    with bronze.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["codigo", "descricao", "descricao_sefaz", "gtin", "ncm", "gpc",
                    "unidade_medida", "cnpj", "razao_social", "nome_fantasia", "bairro",
                    "data_venda", "valor_declarado", "valor_venda"])
        for cod, desc, un, val, (cnpj, loja), gtin, _ in casos:
            w.writerow([cod, desc, "", gtin, "38245000", "83000000", un, cnpj,
                        loja, loja, "CENTRO", "2026-09-15T10:00:00Z", val, val])

    df = transform_data(bronze, modo=modo)
    print(modo, df.groupby("grupo")["descricao"].size().to_dict())

    for cod, desc, _, _, (cnpj, _), _, esperado in casos:
        linhas = df[df.codigo.astype(str).eq(cod) & df.cnpj.astype(str).eq(cnpj)]
        obtido = set(linhas["grupo"])
        assert obtido == ({esperado} if esperado else set()), (
            f"[{modo}] {desc!r}: esperado {esperado}, obtido {obtido or '{}'}"
        )
        if esperado:
            assert linhas["descricao"].iloc[0] == desc.upper(), (
                f"descrição de {desc!r} foi sobrescrita por outra loja"
            )
    return df


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)

    df = roda(CASOS + [c[:6] + (None,) for c in EXTRAS], "argamassa", tmp)
    assert df.gtin.notna().sum() == 3, "gtin '0' deveria virar vazio"

    silver = tmp / "silver.csv"
    df.to_csv(silver, index=False)
    arquivos = [a.name for a in generate_charts(silver, tmp / "charts")]
    print(arquivos)
    assert "boxplot_precos_classe.png" in arquivos

    casos = [c[:6] + (ESPERADO_REVESTIMENTOS.get(c[0], c[6]),) for c in CASOS] + EXTRAS
    df = roda(casos, "revestimentos", tmp)
    df.to_csv(silver, index=False)
    arquivos = [a.name for a in generate_charts(silver, tmp / "charts")]
    print(arquivos)
    assert {"distribuicao_rejunte.png", "distribuicao_espacador.png"} <= set(arquivos)

print("OK")

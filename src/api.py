from .models import SefazResponse

import requests
import os


API_URL="https://api.sefaz.al.gov.br/sfz-economiza-alagoas-api/api/public/produto/pesquisa"

FILTER_REF_CODE="83000000" # Materiais de Construção
MCZ_REF_CODE=2704302 # Maceió

# "Cimentcola" é como boa parte das lojas cadastra a argamassa colante, sem a
# palavra argamassa.
SEARCH_TERMS = (
    "argamassa",
    "cimentcola",
)

# Modo revestimentos (Exercício 4): os 3 tipos de argamassa + rejunte e espaçador.
SEARCH_TERMS_REVESTIMENTOS = SEARCH_TERMS + ("rejunte", "espacador", "espaçador")

DIAS_DE_COLETA = 10  # máximo aceito pela API


def search(termo, page=1, page_size=50, days=DIAS_DE_COLETA):
    if days > 10 or days < 1:
        raise ValueError("Dias devem estar no intervalo de 1 a 10.")

    payload = {
        "produto": {
            "descricao": termo,
            "gpc": FILTER_REF_CODE,
        },
        "estabelecimento": {
            "municipio": {
                "codigoIBGE": MCZ_REF_CODE
            }
        },
        "dias": days,
        "pagina": page,
        "registrosPorPagina": page_size
    }

    headers = {
        "Content-Type": "application/json",
        "AppToken": os.getenv("SEFAZ_TOKEN")
    }

    response = requests.post(API_URL, json=payload, headers=headers)

    if response.status_code != 200:
        raise Exception(f"Erro na requisição: {response.status_code} - {response.text}")

    # A API não declara o charset e o requests cai em ISO-8859-1, o que quebra
    # a razão social das lojas.
    response.encoding = "utf-8"

    return response

def get_items(termo=SEARCH_TERMS[0]):
    return SefazResponse(search(termo))

def get_all_items(limit=None, termos=SEARCH_TERMS):
    vendas = []
    response = None

    for termo in termos:
        pagina = 1

        while True:
            response = SefazResponse(search(termo, page=pagina))

            print(f"[{termo}] página {response.pagina_atual} de {response.total_paginas} (qtd.: {response.total_registros}) [{len(vendas)}]")

            vendas.extend(response.vendas)

            if response.ultima_pagina or (limit is not None and pagina >= limit):
                break

            pagina += 1

    print("Processamento finalizado.")

    response.vendas = vendas

    return response

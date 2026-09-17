class Venda:
    """Uma venda: o produto, o preço e a loja que vendeu.

    A loja é o que torna a análise possível — sem ela não dá para dizer se a
    variação de preço do mesmo produto é entre estabelecimentos ou dentro do
    mesmo.
    """

    def __init__(self, json_object):
        produto = json_object.get("produto") or {}
        estabelecimento = json_object.get("estabelecimento") or {}
        endereco = estabelecimento.get("endereco") or {}
        venda = produto.get("venda") or {}

        self.codigo = produto.get("codigo")
        self.descricao = produto.get("descricao")
        self.descricao_sefaz = produto.get("descricaoSefaz")
        self.gtin = produto.get("gtin")
        self.ncm = produto.get("ncm")
        self.gpc = produto.get("gpc")
        self.unidade_medida = produto.get("unidadeMedida")

        self.cnpj = estabelecimento.get("cnpj")
        self.razao_social = estabelecimento.get("razaoSocial")
        self.nome_fantasia = estabelecimento.get("nomeFantasia")
        self.bairro = endereco.get("bairro")

        self.data_venda = venda.get("dataVenda")
        self.valor_declarado = venda.get("valorDeclarado")
        self.valor_venda = venda.get("valorVenda")

    @staticmethod
    def headers():
        return (
            "codigo",
            "descricao",
            "descricao_sefaz",
            "gtin",
            "ncm",
            "gpc",
            "unidade_medida",
            "cnpj",
            "razao_social",
            "nome_fantasia",
            "bairro",
            "data_venda",
            "valor_declarado",
            "valor_venda",
        )


class SefazResponse:
    def __init__(self, http_response):
        self.status_code = http_response.status_code
        self.json_data = http_response.json()

        self.total_registros = self.json_data.get("totalRegistros")
        self.total_paginas = self.json_data.get("totalPaginas")
        self.pagina_atual = self.json_data.get("pagina")
        self.registros_por_pagina = self.json_data.get("registrosPorPagina")
        self.registros_pagina = self.json_data.get("registrosPagina")
        self.primeira_pagina = self.json_data.get("primeiraPagina")
        self.ultima_pagina = self.json_data.get("ultimaPagina")
        self.vendas = list(self._parse_vendas(self.json_data))

    def _parse_vendas(self, json_object):
        for item in json_object.get("conteudo", []):
            if item.get("produto"):
                yield Venda(item)

    def to_csv(self, file):
        import csv
        from pathlib import Path

        Path(file).parent.mkdir(parents=True, exist_ok=True)

        with open(file, mode="w", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=Venda.headers())
            writer.writeheader()

            for venda in self.vendas:
                writer.writerow(venda.__dict__)

        return file

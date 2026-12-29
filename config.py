"""Caminhos, cidades e parâmetros do piloto."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
BRUTO = RAIZ / "data" / "bruto"
CNEFE = BRUTO / "cnefe"
MALHA = BRUTO / "malha" / "SP_setores_CD2022.gpkg"
CELULAS = RAIZ / "data" / "celulas_v2"    # mapas do Google já somados por célula
BASE = RAIZ / "data" / "base.parquet"    # uma linha por célula, com atributos e domicílios
MODELOS = RAIZ / "modelos"
RELATORIOS = RAIZ / "relatorios"

URL_CNEFE = (
    "https://ftp.ibge.gov.br/Cadastro_Nacional_de_Enderecos_para_Fins_Estatisticos/"
    "Censo_Demografico_2022/Arquivos_CNEFE/CSV/Municipio/35_SP/"
)
URL_MALHA = (
    "https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/"
    "malhas_de_setores_censitarios__divisoes_intramunicipais/censo_2022/setores/gpkg/UF/SP/"
    "SP_setores_CD2022.gpkg"
)
URL_CENSO10 = (
    "https://ftp.ibge.gov.br/Censos/Censo_Demografico_2010/Resultados_do_Universo/Agregados_por_Setores_Censitarios/"
)
URL_MALHA10 = (
    "https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/"
    "malhas_de_setores_censitarios__divisoes_intramunicipais/censo_2010/setores_censitarios_shp/sp/"
    "sp_setores_censitarios.zip"
)
URL_CNEFE10 = (
    "https://ftp.ibge.gov.br/Censos/Censo_Demografico_2010/Cadastro_Nacional_de_Enderecos_Fins_Estatisticos/SP/"
)
# BDGD da ANEEL, situação em 31/12/2022: uma base por distribuidora que atende as cidades
URL_BDGD = "https://www.arcgis.com/sharing/rest/content/items/{}/data"
DISTRIBUIDORAS = {
    "edp": "fb292b273ef4494d8b2c2df764ff4c53", "enel": "7c2a2b3f2b92404798b8d1aa2c5b7eed",
    "elektro": "e0dbaa95bbe04900ab559dbe995e91a2", "cpfl_paulista": "7990de7f137e4e49857b48f18e633558",
    "piratininga": "b47acf21a7e44a20b6965a67230c0017", "energisa": "abecf5a74dfa47bca0410add284b96e3",
    "cetril": "ad16327fa019474ea1ececc930c42d9d",
}
BDGD_DEPOIS = {      # só para a evolução
    2023: {
        "cetril": "d70572f92648474fa2338ae4cfed8e70",
        "cpfl_paulista": "0cb23e98e49e4a89b2b72ee315112a78",
        "edp": "a0ce9331b4da4dbf868159d4d4889c6f",
        "elektro": "4b7cf11dfd1841cfa63d498b472c89b5",
        "enel": "991f67542c4a4703bebf057f515a976b",
        "energisa": "eadcb67cd1c440f39663f9dd63d91fec",
        "piratininga": "d67f4d2a181d47b5989cd288ba86f1f7",
    },
    2024: {
        "cetril": "8f9341132b3d484ea6ea6f3f7d1ed0ac",
        "cpfl_paulista": "c174916eee534efa82df1485ce6e9790",
        "edp": "659c0309e8f2433a9d08bf4de2715d99",
        "elektro": "8eaa712a707745adac9948b24e188bd9",
        "enel": "afa54a48397745a2b2fbc550880aa2d7",
        "energisa": "00eedc147efc4020993a6c9cf9c6d3cc",
        "piratininga": "45081d05c49d4e428200311ba9d09acf",
    },
    2025: {
        "cetril": "f00b2115671a4650b7d2c9f806231294",
        "cpfl_paulista": "9a74b75af3634b06b0967b8acd882386",
        "edp": "73847c48c58847a7ad6fa725d1d20d51",
        "elektro": "0fe22aa2b53c4dacba9b106a10d1c452",
        "enel": "837ab21a1e684f448df2f73d709b6fd9",
        "energisa": "98af349591824f7fa42662bbda161b90",
        "piratininga": "75863ef447904bbdacc1435e7f47d43a",
    },
}
BDGD = BRUTO / "bdgd"
LIGACOES = RAIZ / "data" / "ligacoes.parquet"
LIGACOES_ANO = RAIZ / "data" / "ligacoes"        # ligações das cidades, por distribuidora e ano
REPARTIDAS = RAIZ / "data" / "ligacoes_repartidas.parquet"
MAPAS = RAIZ / "data" / "mapas"                  # mapas de 2022 em 4 m, por cidade
SATELITE = RAIZ / "data" / "satelite.parquet"    # modelo só de satélite, fora do treino, todos os anos
ESTIMATIVA = RAIZ / "data" / "estimativa.parquet"  # 2022 sem ver o Censo da cidade
EVOLUCAO = RAIZ / "data" / "evolucao.parquet"
REDE = RAIZ / "data" / "rede.parquet"            # estimativas da rede neural fora do treino
CENSO10 = BRUTO / "censo2010"
CNEFE10 = BRUTO / "cnefe2010"       # um arquivo por distrito
SETORES10 = RAIZ / "data" / "enderecos2010.parquet"
URL_GOOGLE = "https://storage.googleapis.com/open-buildings-temporal-data/v1/"
S2_TOKENS = ("93", "95")   # blocos S2 que cobrem o estado de São Paulo
EPSG = 32723               # UTM 23S, a projeção dos mapas do Google nesta região

ANOS = tuple(range(2016, 2024))
ANO_CENSO = 2022
DATA_CENSO = "2022-08-01"
LADO = 200                 # lado da célula, em metros

# Municípios a leste do meridiano 48 W, para usar uma só projeção.
CIDADES = {
    3549904: "SAO_JOSE_DOS_CAMPOS",
    3554102: "TAUBATE",
    3508504: "CACAPAVA",
    3538006: "PINDAMONHANGABA",
    3510500: "CARAGUATATUBA",
    3507605: "BRAGANCA_PAULISTA",
    3513009: "COTIA",
    3519709: "IBIUNA",
    3516200: "FRANCA",
    3542602: "REGISTRO",
}
# Cidades usadas só no treino: com muitos prédios, de praia e de serra. Ficam fora da validação e do app.
CIDADES_TREINO = {
    3548500: "SANTOS",
    3541000: "PRAIA_GRANDE",
    3518701: "GUARUJA",
    3547809: "SANTO_ANDRE",
    3548708: "SAO_BERNARDO_DO_CAMPO",
    3534401: "OSASCO",
    3505708: "BARUERI",
    3552809: "TABOAO_DA_SERRA",
    3518800: "GUARULHOS",
    3550308: "SAO_PAULO",
    3509502: "CAMPINAS",
    3552205: "SOROCABA",
    3543402: "RIBEIRAO_PRETO",
    3530607: "MOGI_DAS_CRUZES",
    3552502: "SUZANO",
    3523909: "ITU",
    3518404: "GUARATINGUETA",
    3550704: "SAO_SEBASTIAO",
    3506359: "BERTIOGA",
    3522109: "ITANHAEM",
    3537602: "PERUIBE",
    3531100: "MONGAGUA",
    3537800: "PIEDADE",
    3528502: "MAIRIPORA",
    3522208: "ITAPECERICA_DA_SERRA",
    3520301: "IGUAPE",
    3551603: "SERRA_NEGRA",
}
# Prova final: não entram no treino da avaliação nem na escolha do modelo.
CIDADES_PROVA = {
    3525904: "JUNDIAI",
    3504107: "ATIBAIA",
    3555406: "UBATUBA",
    3524402: "JACAREI",
    3550605: "SAO_ROQUE",
    3526902: "LIMEIRA",
}
TODAS = CIDADES | CIDADES_TREINO | CIDADES_PROVA
NOMES = {
    3549904: "São José dos Campos", 3554102: "Taubaté", 3508504: "Caçapava",
    3538006: "Pindamonhangaba", 3510500: "Caraguatatuba", 3507605: "Bragança Paulista",
    3525904: "Jundiaí", 3504107: "Atibaia", 3555406: "Ubatuba", 3524402: "Jacareí",
    3550605: "São Roque", 3526902: "Limeira",
    3513009: "Cotia", 3519709: "Ibiúna", 3516200: "Franca", 3542602: "Registro",
}

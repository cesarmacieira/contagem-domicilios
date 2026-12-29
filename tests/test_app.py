import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from config import CIDADES
from domicilios import conteudo

PAGINAS = sorted(p.stem for p in (RAIZ / "paginas").glob("*.py") if p.stem != "painel")


def abrir():
    return AppTest.from_file(str(RAIZ / "app.py"), default_timeout=60).run()


def test_painel_abre_em_todas_as_cidades():
    a = abrir()
    for cidade in CIDADES:
        a.selectbox[0].set_value(cidade).run()
        assert not a.exception, (cidade, a.exception)
        assert len(a.metric) == 10


@pytest.mark.parametrize("pagina", PAGINAS)
def test_paginas_da_documentacao(pagina):
    a = abrir().switch_page(f"paginas/{pagina}.py").run()
    assert not a.exception, a.exception
    assert len(a.markdown) >= 1


def test_tabelas_e_figuras_sao_citadas_no_texto():
    """A norma pede que cada tabela, quadro e figura seja citada no texto."""
    s = conteudo.secoes()
    texto = " ".join(b[1] for _, _, blocos in s for b in blocos if b[0] == "p")
    for _, _, blocos in s:
        for b in blocos:
            if b[0] in conteudo.ROTULO:
                assert f"{conteudo.ROTULO[b[0]]} {b[1]}" in texto, b[:3]


def test_referencias_em_ordem_e_relatorio_existe():
    assert conteudo.REFERENCIAS == sorted(conteudo.REFERENCIAS, key=str.casefold)
    assert (RAIZ / "documentos" / "relatorio-tecnico.pdf").read_bytes()[:4] == b"%PDF"

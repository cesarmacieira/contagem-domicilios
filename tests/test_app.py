import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from config import CIDADES


@pytest.mark.skipif(not (RAIZ / "modelos" / "celulas.parquet").exists(), reason="rode a etapa 4 antes")
def test_app_abre_em_todas_as_cidades():
    a = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=60).run()
    for cidade in CIDADES:
        a.selectbox[0].set_value(cidade).run()
        assert not a.exception, (cidade, a.exception)
        assert len(a.metric) == 10

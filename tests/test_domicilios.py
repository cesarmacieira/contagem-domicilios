import importlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as c
from domicilios import mapas, modelo


def test_soma_por_celula_conserva_o_total_e_ignora_sem_dado():
    cont = np.full((100, 100), 0.001, "float32")
    alt, pres = np.full_like(cont, 5), np.ones_like(cont)
    cont[:50] = alt[:50] = pres[:50] = -99
    d = mapas.somar(cont, alt, pres, 400000, 7400000)
    assert d.px_total.sum() == 10000 and d.px_validos.sum() == 5000
    assert d.n_construcoes.sum() == pytest.approx(5000 * 0.001 * 64, rel=1e-4)
    assert d.area_h1.sum() == 5000 * 16 and d.area_h0.sum() == 0
    assert d.volume.sum() == pytest.approx(5000 * 16 * 5)


def test_celula_alinhada_a_grade():
    u = np.ones((50, 50), "float32")
    d = mapas.somar(u, u, u, 400000, 7400200)
    assert len(d) == 1 and (d.ix[0], d.iy[0]) == (2000, 37000)
    # bloco fora da grade (os do Google começam em x terminado em 84 ou 64) cai em duas colunas
    d = mapas.somar(u, u, u, 400084, 7400200)
    assert sorted(d.ix) == [2000, 2001] and d.px_total.sum() == 2500


def test_sobreposicao_nao_conta_em_dobro():
    base = importlib.import_module("03_preparar_base")
    linha = dict.fromkeys(mapas.SOMAS, 0.0) | {"altura_max": 9.0, "ix": 1, "iy": 1, "px_total": 2500, "px_validos": 2500, "n_construcoes": 40}
    g = base.juntar(pd.DataFrame([linha, linha]))
    assert g.n_construcoes[0] == pytest.approx(40) and g.px_validos[0] == pytest.approx(2500)
    assert g.altura_max[0] == 9
    metade = linha | {"px_validos": 1250, "n_construcoes": 20}
    assert base.juntar(pd.DataFrame([metade, metade])).n_construcoes[0] == pytest.approx(40)


def test_vizinhanca():
    base = importlib.import_module("03_preparar_base")
    gx, gy = np.meshgrid(range(3), range(3))
    m = pd.DataFrame({"ix": gx.ravel(), "iy": gy.ravel(), "n_construcoes": 1.0, "px_construidos": 0.0, "volume": 0.0,
                      "area_h3": 0.0, "area_h5": 0.0})
    v = base.vizinhos(m).set_index(["ix", "iy"]).n_construcoes_viz
    assert v[1, 1] == 8 and v[0, 0] == 3
    v2 = base.vizinhos(m, ("n_construcoes",), (2,)).set_index(["ix", "iy"]).n_construcoes_viz2
    assert v2[1, 1] == 8 and v2[0, 0] == 8


def test_censo_2010_vai_para_onde_ha_construcao():
    base = importlib.import_module("03_preparar_base")
    d = pd.DataFrame({"ix": [0, 1], "iy": [0, 0], "px_construidos": [999.0, 0.0]})
    pares = pd.DataFrame({"ix": [0, 1], "iy": [0, 0], "metros": [40000.0, 40000.0], "setor": ["a", "a"],
                          **{k: [100.0, 100.0] for k in base.COLUNAS10}})
    r = base.repartir_2010(d, pares)
    assert r.end2010.sum() == pytest.approx(100) and r.end2010[0] > 99


def test_medidas():
    r = modelo.medidas([10, 0, 10], [5, 5, 10])
    assert r["erro_total"] == 0 and r["wape"] == 0.5


def test_modelo_treina_e_nao_conta_em_celula_vazia():
    rng = np.random.default_rng(0)
    d = pd.DataFrame(rng.uniform(1, 50, (400, len(modelo.ATRIBUTOS))), columns=modelo.ATRIBUTOS)
    d["municipio"], d["domicilios"] = np.repeat([1, 2], 200), d.end2010 * 2
    m = modelo.treinar(d)
    assert list(modelo.atributos(d).columns) == modelo.ATRIBUTOS
    vazia = d.head(1).assign(n_construcoes=0.0, px_construidos=0.0)
    p = modelo.prever(m, pd.concat([vazia, d]))
    assert p[0] == 0 and p[1:].sum() == pytest.approx(d.domicilios.sum(), rel=.05)


def test_ligacoes_somadas_no_poste_e_so_as_do_censo():
    m = importlib.import_module("02b_somar_ligacoes")
    u = pd.DataFrame({"municipio": 1, "PN_CON": "p", "CLAS_SUB": ["RE1", "RE1", "RE1", "CO1"], "SIT_ATIV": ["AT", "AT", "DS", "AT"],
                      "DAT_CON": ["01/01/2015", "01/12/2022", "01/01/2000", "01/01/2000"], "kwh": 100.0, "meses": 12,
                      "px": [100.0, 100.0, np.nan, 100.0], "py": 100.0, "tx": 300.0, "ty": 100.0})
    r = m.somar(u)
    assert r.uc_res[1, 0, 0] == 1 and r.uc_outros[1, 0, 0] == 1       # a de dezembro de 2022 fica de fora
    assert r.uc_res_des[1, 1, 0] == 1                                 # sem poste, vai para o transformador


def test_modelo_de_energia_aprende_e_zera_celula_sem_sinal():
    rng = np.random.default_rng(0)
    nomes = [*modelo.ATRIBUTOS, *modelo.LIGACOES]
    d = pd.DataFrame(rng.uniform(1, 50, (600, len(nomes))), columns=nomes)
    d["municipio"], d["domicilios"] = np.repeat([1, 2], 300), modelo.repartidas(d) * 1.5
    m = modelo.treinar_energia(d)
    vazia = d.head(1).assign(n_construcoes=0.0, px_construidos=0.0, uc_res=0.0, uc_rural=0.0,
                              uc_dv30=0.0, uc_dv60=0.0, uc_da30=0.0, uc_g30=0.0)
    p = modelo.prever_energia(m, pd.concat([vazia, d]))
    assert p[0] == 0 and p[1:].sum() == pytest.approx(d.domicilios.sum(), rel=.05)


def test_repartir_mantem_o_total_e_leva_ao_predio():
    m = importlib.import_module("02c_repartir_ligacoes")
    p, peso = np.zeros((60, 60), "float32"), np.zeros((60, 60), "float32")
    p[30, 30], peso[30, 33] = 100, 50                 # poste na rua, prédio 60 m ao lado
    r = m.espalhar(p, peso, 1.5)
    assert r.sum() == pytest.approx(100, rel=.02) and r[30, 33] > 60


def test_evolucao_soma_a_vizinhanca():
    m = importlib.import_module("05_evolucao")
    gx, gy = np.meshgrid(range(3), range(3))
    d = pd.DataFrame({"ix": gx.ravel(), "iy": gy.ravel(), "n": 1.0})
    v = m.em_volta(d, ["n"])[:, 0]
    assert v[4] == 9 and v[0] == 4


def test_rede_comeca_na_conta_de_partida():
    torch = pytest.importorskip("torch")
    from domicilios import rede
    n = 7
    g = torch.zeros(1, n + 4, 4, 4)
    g[:, n + 1], g[:, n + 3, :2] = 12.0, 1.0          # partida 12; só metade das células tem sinal
    p = rede.Rede(n).eval()(torch.zeros(1, 5, 100, 100, dtype=torch.uint8), g)
    assert p.shape == (1, 1, 4, 4) and p[0, 0, 0, 0].item() == pytest.approx(12) and p[0, 0, 3, 3].item() == 0

"""Atributos, treino e medidas do modelo de contagem."""
import lightgbm as lgb
import numpy as np
import pandas as pd

CONSTRUCOES = [
    "n_construcoes", "presenca", "px_construidos", "volume",
    *[f"area_h{i}" for i in range(7)],
    "tamanho_medio", "altura_media", "altura_max", "area_alta",
    "n_construcoes_viz", "px_construidos_viz", "volume_viz",
    # em volta: 600 m (viz) e 1 km (viz2)
    "area_h3_viz", "area_h5_viz", "altura_viz",
    "n_construcoes_viz2", "px_construidos_viz2", "volume_viz2", "area_h3_viz2", "area_h5_viz2",
]
CENSO10 = [
    "dom2010", "apto2010", "fracao_apto2010",
    # endereços de 2010: contam também domicílios vagos e de temporada, comércios e obras
    "end2010", "end_apto2010", "naores2010", "obras2010", "end_por_px2010",
    "end2010_viz", "end_apto2010_viz", "naores2010_viz", "end2010_viz2", "end_apto2010_viz2", "naores2010_viz2",
    "fracao_naores2010", "fracao_apto2010_viz", "densidade2010_viz", "vagos2010",
]
ATRIBUTOS = CONSTRUCOES + CENSO10            # modelo de satélite, vale para todos os anos
_LIG = ["uc_res", "uc_res_des", "uc_rural", "uc_outros", "uc_novas", "uc_baixo", "uc_kwh"]
LIGACOES = [*_LIG, *[f"{k}_viz" for k in _LIG], *[f"{k}_viz2" for k in _LIG],
            "uc_trafo", "uc_poste_max", "uc_postes", "uc_em_predio", "uc_cheia",
            "uc_dv30", "uc_dv60", "uc_da30", "uc_g30", "uc_dv30_viz", "uc_dv30_viz2", "uc_da30_viz", "uc_da30_viz2", "uc_repartidas",
            "uc_medio", "uc_por_px", "uc_fracao_predio", "uc_media_posicoes"]
PARAMETROS = dict(objective="poisson", learning_rate=0.04, num_leaves=31, min_child_samples=60,
                  subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=5.0,
                  n_estimators=400, verbosity=-1, random_state=7, n_jobs=8)


def atributos(d):
    x = d.reindex(columns=ATRIBUTOS).copy()
    x["tamanho_medio"] = d.px_construidos / d.n_construcoes.clip(lower=0.5)
    x["altura_media"] = d.volume / d.px_construidos.clip(lower=4)
    x["area_alta"] = d[["area_h3", "area_h4", "area_h5", "area_h6"]].sum(axis=1)     # 12 m ou mais
    x["altura_viz"] = d.volume_viz / (d.px_construidos_viz + 4)
    x["fracao_apto2010"] = d.apto2010 / d.dom2010.clip(lower=1)
    x["fracao_naores2010"] = d.naores2010_viz / (d.naores2010_viz + d.end2010_viz + 1)
    x["fracao_apto2010_viz"] = d.end_apto2010_viz / (d.end2010_viz + 1)
    x["densidade2010_viz"] = (d.end2010_viz + d.end2010) / (d.px_construidos + d.px_construidos_viz + 50)
    x["vagos2010"] = (d.end2010 + 1) / (d.dom2010 + 1)
    return x.astype("float64")


def partida(d):
    """Ponto de partida, em log: os endereços de 2010 mais uma parte das construções. O modelo aprende a mudança."""
    return np.log(d.end2010 + 0.2 * d.n_construcoes + 0.5).to_numpy()


def treinar(d, **extra):
    m = lgb.LGBMRegressor(**{**PARAMETROS, **extra})
    peso = d.groupby("municipio").municipio.transform("size") ** -0.5     # a capital não domina o treino
    m.fit(atributos(d), d.domicilios, sample_weight=(peso / peso.mean()).to_numpy(), init_score=partida(d))
    return m


def prever(m, d):
    d = d.reset_index(drop=True)
    vazias = ((d.n_construcoes.fillna(0) < 0.2) & (d.px_construidos.fillna(0) < 20)).to_numpy()
    p = np.zeros(len(d))
    v = d[~vazias]
    p[~vazias] = np.exp(m.predict(atributos(v), raw_score=True) + partida(v))
    return p


def repartidas(d):
    """Ligações por célula depois de repartidas pelas construções: média de quatro formas de repartir."""
    return (d.uc_dv30 + d.uc_dv60 + d.uc_da30 + d.uc_g30) / 4


def com_sinal(d):
    """Células com construção no mapa ou com ligação de energia. As outras recebem zero."""
    return ((d.n_construcoes.fillna(0) >= 0.2) | (d.px_construidos.fillna(0) >= 20) 
            | (d.uc_res > 0) | (d.uc_rural > 0) | (repartidas(d) > 0.3)).to_numpy()


def atributos_energia(d):
    x = pd.concat([atributos(d), d.reindex(columns=LIGACOES).astype("float64")], axis=1)
    x["uc_repartidas"] = repartidas(d)
    x["uc_medio"] = d.uc_kwh / (d.uc_res + 1)
    x["uc_por_px"] = d.uc_res / (d.px_construidos + 20)
    x["uc_fracao_predio"] = d.uc_em_predio / (d.uc_res + 1)
    x["uc_media_posicoes"] = (d.uc_trafo + d.uc_res) / 2
    return x


def partida_energia(d):
    """Primeira conta de domicílios, feita com as ligações. Os modelos aprendem a corrigi-la."""
    return (repartidas(d) + d.uc_rural + 0.3 * d.uc_res_des + 0.1 * d.n_construcoes.fillna(0) + 0.3).to_numpy()


def treinar_energia(d, **extra):
    """Dois modelos: um acerta a soma (Poisson) e o outro, o erro típico (absoluto). A previsão é a média."""
    x, base = atributos_energia(d), partida_energia(d)
    peso = (d.groupby("municipio").municipio.transform("size") ** -0.5).to_numpy()
    peso = peso / peso.mean()
    soma = lgb.LGBMRegressor(**{**PARAMETROS, **extra})
    soma.fit(x, d.domicilios, sample_weight=peso, init_score=np.log(base))
    tipico = lgb.LGBMRegressor(**{**PARAMETROS, "objective": "regression_l1", "reg_lambda": 0.0, **extra})
    tipico.fit(x, np.minimum(d.domicilios / base, 50), sample_weight=peso * base)
    return soma, tipico


def prever_energia(modelos, d):
    d = d.reset_index(drop=True)
    sinal, p = com_sinal(d), np.zeros(len(d))
    v = d[sinal]
    x, base = atributos_energia(v), partida_energia(v)
    soma, tipico = modelos
    p[sinal] = (np.exp(soma.predict(x, raw_score=True)) * base + np.maximum(tipico.predict(x), 0) * base) / 2
    return p


class RegraSimples:
    """Referência: domicílios = construções contadas pelo Google x um fator único."""
    def fit(self, d):
        self.fator = d.domicilios.sum() / d.n_construcoes.sum()
        return self

    def prever(self, d):
        return d.n_construcoes.to_numpy() * self.fator


def medidas(real, prev):
    real, prev = np.asarray(real, float), np.asarray(prev, float)
    total = real.sum()
    return {
        "celulas": int(len(real)), "real": int(total), "previsto": int(round(prev.sum())),
        "erro_total": float(prev.sum() / total - 1) if total else None,
        "wape": float(np.abs(real - prev).sum() / total) if total else None,
        "r2": float(1 - ((real - prev) ** 2).sum() / ((real - real.mean()) ** 2).sum()) if len(real) > 1 and real.std() else None,
    }


def agrupar(d, lado_celulas):
    """Soma células em quadrados maiores (5 células = 1 km)."""
    k = [d.municipio, d.ix // lado_celulas, d.iy // lado_celulas]
    return d[["domicilios", "previsto"]].groupby([s.rename(n) for s, n in zip(k, ("municipio", "gx", "gy"))]).sum()

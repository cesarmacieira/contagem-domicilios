"""Etapa 4: valida deixando uma cidade de fora por vez, mede e grava os modelos finais."""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import config as c
from domicilios import modelo as M


def usaveis(d):
    """Células inteiras no município, com mapa em toda a área e algum sinal de construção."""
    return d[(d.cobertura >= .99) & (d.dentro > .999) & ((d.n_construcoes >= .2) | (d.px_construidos >= 20))]


def usaveis_energia(d):
    return d[(d.cobertura >= .99) & (d.dentro > .999) & M.com_sinal(d)]


def usaveis_energia(d):
    return d[(d.cobertura >= .99) & (d.dentro > .999) & M.com_sinal(d)]


def juntar_rede(d):
    """A estimativa final é a média dos modelos de árvores e da rede neural (etapa 3b)."""
    r = pd.read_parquet(c.REDE)
    d["rede"] = d[["municipio", "ix", "iy"]].merge(r, on=["municipio", "ix", "iy"], how="left").rede.to_numpy()
    if d.rede.isna().any():
        raise ValueError("faltam estimativas da rede: rode a etapa 3b")
    d["previsto"] = (d.arvores + d.rede) / 2
    d["ligacoes"] = d.uc_res + d.uc_rural
    return d


def prever_cidade(cod):
    """Estima 2022 com modelos que não viram o Censo 2022 desta cidade, nem as cidades da prova."""
    censo = pd.read_parquet(c.BASE, filters=[("ano", "==", c.ANO_CENSO)])
    fora = censo[(censo.municipio != cod) & ~censo.municipio.isin(c.CIDADES_PROVA)]
    d = censo[censo.municipio == cod].reset_index(drop=True)
    d["arvores"] = M.prever_energia(M.treinar_energia(usaveis_energia(fora), n_jobs=4), d)
    d["simples"] = M.RegraSimples().fit(usaveis(fora[fora.municipio.isin(c.CIDADES)])).prever(d.fillna({"n_construcoes": 0}))
    return d


def so_satelite():
    """Modelo só de satélite, todos os anos. Reaproveita o resultado se a base não mudou."""
    if not c.SATELITE.exists() or c.SATELITE.stat().st_mtime < c.BASE.stat().st_mtime:
        base = pd.read_parquet(c.BASE)
        partes = []
        for cod in c.CIDADES:
            fora = base[(base.ano == c.ANO_CENSO) & (base.municipio != cod) & ~base.municipio.isin(c.CIDADES_PROVA)]
            d = base[base.municipio == cod].reset_index(drop=True)
            d["satelite"] = M.prever(M.treinar(usaveis(fora)), d) * (d.cobertura > .5)
            partes.append(d[["municipio", "ano", "ix", "iy", "satelite"]])
        pd.concat(partes).to_parquet(c.SATELITE)
    s = pd.read_parquet(c.SATELITE)
    return s[s.ano == c.ANO_CENSO].drop(columns="ano")


def prova():
    """Cidades que não participaram de nenhuma escolha: treina em todas as outras e mede."""
    censo = pd.read_parquet(c.BASE, filters=[("ano", "==", c.ANO_CENSO)])
    treino = censo[~censo.municipio.isin(c.CIDADES_PROVA)]
    d = censo[censo.municipio.isin(c.CIDADES_PROVA)].reset_index(drop=True)
    d["arvores"] = M.prever_energia(M.treinar_energia(usaveis_energia(treino)), d)
    d["satelite"] = M.prever(M.treinar(usaveis(treino)), d)
    d = juntar_rede(d)
    return d[(d.cobertura >= .99) & (d.dentro > .999)].reset_index(drop=True)


def quadro(d, coluna):
    t = d.assign(previsto=d[coluna])
    r = {"celula_200m": M.medidas(t.domicilios, t.previsto)}
    g = M.agrupar(t, 5)
    r["quadrado_1km"] = M.medidas(g.domicilios, g.previsto)
    for s in ("Urbana", "Rural"):
        x = t[t.situacao == s]
        r[s.lower()] = M.medidas(x.domicilios, x.previsto)
        g = M.agrupar(x, 5)
        r[s.lower()]["wape_1km"] = M.medidas(g.domicilios, g.previsto)["wape"]
    return r


def por_verticalizacao(d):
    com = d[d.domicilios > 0]
    faixa = pd.cut(com.apartamentos / com.domicilios, [-1, .01, .25, .75, 1],
                   labels=["Só casas", "Até 25% de apartamentos", "25% a 75%", "Mais de 75%"])
    return {str(k): M.medidas(g.domicilios, g.previsto) for k, g in com.groupby(faixa, observed=True)}


def intervalo(d, repeticoes=1000):
    """IC 95% do erro absoluto por quadrado de 1 km, reamostrando os quadrados."""
    g, rng = M.agrupar(d, 5), np.random.default_rng(7)
    r, e = g.domicilios.to_numpy(), (g.domicilios - g.previsto).abs().to_numpy()
    v = [e[i].sum() / r[i].sum() for i in (rng.integers(0, len(g), len(g)) for _ in range(repeticoes))]
    return [float(x) for x in np.percentile(v, [2.5, 97.5])]


def main():
    with ProcessPoolExecutor(3) as ex:
        d = juntar_rede(pd.concat(ex.map(prever_cidade, c.CIDADES), ignore_index=True))
    d = d.merge(so_satelite(), on=["municipio", "ix", "iy"], how="left")
    d[["municipio", "ix", "iy", "previsto"]].to_parquet(c.ESTIMATIVA)
    # as medidas incluem as células que o mapa mostra vazias, para contar os domicílios que ele não vê
    teste = d[(d.cobertura >= .99) & (d.dentro > .999)]
    rel = {"todas": quadro(teste, "previsto"), "regra_simples": quadro(teste, "simples"),
           "so_satelite": quadro(teste, "satelite"), "so_ligacoes": quadro(teste, "ligacoes"),
           "so_arvores": quadro(teste, "arvores"), "so_rede": quadro(teste, "rede"),
           "ic95_wape_1km": intervalo(teste), "verticalizacao": por_verticalizacao(teste),
           "cidades": {c.NOMES[k]: quadro(g, "previsto") for k, g in teste.groupby("municipio")},
           "cidades_regra_simples": {c.NOMES[k]: quadro(g, "simples") for k, g in teste.groupby("municipio")}}
    p = prova()
    rel["prova"] = {"todas": quadro(p, "previsto"), "so_satelite": quadro(p, "satelite"), "so_ligacoes": quadro(p, "ligacoes"),
                    "so_arvores": quadro(p, "arvores"), "so_rede": quadro(p, "rede"), "ic95_wape_1km": intervalo(p), "verticalizacao": por_verticalizacao(p),
                    "cidades": {c.NOMES[k]: quadro(g, "previsto") for k, g in p.groupby("municipio")}}
    c.RELATORIOS.mkdir(exist_ok=True)
    (c.RELATORIOS / "avaliacao.json").write_text(json.dumps(rel, indent=2, ensure_ascii=False), encoding="utf-8")

    base = pd.read_parquet(c.BASE)
    final = M.treinar(usaveis(base[base.ano == c.ANO_CENSO]))
    energia = M.treinar_energia(usaveis_energia(base[base.ano == c.ANO_CENSO]))
    c.MODELOS.mkdir(exist_ok=True)
    final.booster_.save_model(c.MODELOS / "domicilios.txt")
    for m, nome in zip(energia, ("energia_soma", "energia_tipico")):
        m.booster_.save_model(c.MODELOS / f"{nome}.txt")
    (c.MODELOS / "domicilios.json").write_text(json.dumps(
        {"atributos": M.ATRIBUTOS, "atributos_energia": M.ATRIBUTOS + M.LIGACOES, "lado_m": c.LADO, "treino": [c.NOMES.get(k, v.replace("_", " ").title()) for k, v in c.TODAS.items()], "ano": c.ANO_CENSO},
        indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: rel[k] for k in ("todas", "ic95_wape_1km", "verticalizacao", "prova")}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()

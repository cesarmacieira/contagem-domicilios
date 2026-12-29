"""Etapa 5: domicílios por célula de 2016 a 2025, a partir da contagem real do Censo 2022.

Onde a distribuidora guarda a data da primeira ligação (EDP e Elektro), a mudança vem das ligações novas.
Nas outras, a data é refeita a cada troca de titular. Ali a mudança até 2022 vem do satélite e, depois,
da variação do total de ligações com consumo na cidade.
"""
import json

import numpy as np
import pandas as pd
from pyproj import Transformer

import config as c

ANOS = range(2016, 2026)
COM_DATA = ("edp", "elektro")
CHAVE = ["municipio", "ix", "iy"]


def ligacoes(nome, ano):
    u = pd.read_parquet(c.LIGACOES_ANO / f"{nome}_{ano}.parquet",
                        columns=["municipio", "CLAS_SUB", "DAT_CON", "SIT_ATIV", "meses", "px", "py", "tx", "ty"])
    u = u[u.CLAS_SUB.astype(str).str.startswith("RE") & (u.meses >= 1)]      # só com consumo no ano
    x, y = u.px.fillna(u.tx), u.py.fillna(u.ty)
    ok = x.notna() & y.notna()
    u = u[ok].assign(ix=np.floor(x[ok] / c.LADO).astype(int), iy=np.floor(y[ok] / c.LADO).astype(int), empresa=nome)
    u["data"] = pd.to_datetime(u.DAT_CON, format="%d/%m/%Y", errors="coerce")
    return u[[*CHAVE, "data", "empresa"]]


def cidades_com_data(u):
    """Cidades em que pelo menos 90% das ligações são de distribuidora que guarda a data original."""
    p = u.empresa.isin(COM_DATA).groupby(u.municipio).mean()
    return set(p[p >= .9].index)


def em_volta(d, colunas):
    """Soma de cada coluna no quadrado de 3 x 3 células."""
    partes = [d[["ix", "iy", *colunas]].assign(ix=d.ix + i, iy=d.iy + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    s = pd.concat(partes).groupby(["ix", "iy"])[list(colunas)].sum()
    return s.reindex(pd.MultiIndex.from_frame(d[["ix", "iy"]])).to_numpy()


def conferir(censo, u):
    """Crescimento de 2010 a 2022 pelas datas, contra os endereços dos dois Censos. O fator sai das outras cidades."""
    nova = u[(u.data > "2010-08-01") & (u.data <= c.DATA_CENSO)].groupby("municipio").size()
    g = censo.groupby("municipio")[["domicilios", "end2010"]].sum().join((nova / u[~(u.data > c.DATA_CENSO)].groupby("municipio").size()).rename("datas"))
    g["real"] = 1 - g.end2010 / g.domicilios
    g["fator"] = [g.real.drop(k).sum() / g.datas.drop(k).sum() for k in g.index]
    g["estimado"] = g.fator * g.datas
    return g


def dados_do_app(t, censo):
    """Só as células com construção ou domicílio em algum ano, com os cantos em graus."""
    est = pd.read_parquet(c.ESTIMATIVA).rename(columns={"previsto": "estimativa_2022"})
    t = t.merge(censo[[*CHAVE, "situacao", "domicilios", "apartamentos", "dentro"]], on=CHAVE).merge(est, on=CHAVE)
    anos = [f"p{a}" for a in ANOS]
    t = t[(t[[*anos, "estimativa_2022"]].max(axis=1) >= .5) | (t.domicilios > 0)].reset_index(drop=True)
    graus = Transformer.from_crs(c.EPSG, 4326, always_xy=True)
    for n, (dx, dy) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        lon, lat = graus.transform((t.ix + dx) * c.LADO, (t.iy + dy) * c.LADO)
        t[f"lon{n}"], t[f"lat{n}"] = np.round(lon, 6), np.round(lat, 6)
    t["situacao"] = t.situacao.fillna("Rural")
    return t.round({k: 1 for k in [*anos, "estimativa_2022"]}).astype({k: "float32" for k in [*anos, "estimativa_2022"]})


def main():
    base = pd.read_parquet(c.BASE, columns=[*CHAVE, "ano", "domicilios", "end2010", "px_construidos", "dentro", "situacao", "apartamentos"])
    censo = base[base.ano == c.ANO_CENSO].drop(columns="ano")
    u22 = pd.concat([ligacoes(n, 2022) for n in c.DISTRIBUIDORAS])
    com_data = cidades_com_data(u22)
    prova = conferir(censo[censo.municipio.isin(com_data)], u22[u22.municipio.isin(com_data)])
    fator = float(prova.real.sum() / prova.datas.sum())

    u25 = pd.concat([ligacoes(n, 2025) for n in c.DISTRIBUIDORAS])
    totais = {2022: u22.groupby("municipio").size(), 2025: u25.groupby("municipio").size()}
    for a in (2023, 2024):
        totais[a] = pd.concat([ligacoes(n, a) for n in c.DISTRIBUIDORAS]).groupby("municipio").size()
    satelite = pd.read_parquet(c.SATELITE)
    saida, series = [], {}
    for cod in c.CIDADES:
        d = censo[censo.municipio == cod].reset_index(drop=True)
        a, n = u22[u22.municipio == cod], u25[u25.municipio == cod]
        if cod in com_data:
            a = a[~(a.data > c.DATA_CENSO)]
            for ano in ANOS:
                corte = pd.Timestamp(ano, 8, 1)
                if ano <= 2022:         # tira a parcela das ligações da vizinhança que ainda não existia
                    t = a.assign(todas=1.0, depois=(a.data > corte).astype(float)).groupby(["ix", "iy"])[["todas", "depois"]].sum()
                    t = em_volta(d[["ix", "iy"]].merge(t.reset_index(), how="left", on=["ix", "iy"]).fillna(0), ["todas", "depois"])
                    d[f"p{ano}"] = d.domicilios * (1 - fator * t[:, 1] / np.maximum(t[:, 0], 1))
                else:                   # soma as ligações feitas depois do Censo
                    t = n[(n.data > c.DATA_CENSO) & (n.data <= corte)].groupby(["ix", "iy"]).size().rename("novas")
                    d[f"p{ano}"] = d.domicilios + fator * d.merge(t.reset_index(), how="left", on=["ix", "iy"]).novas.fillna(0).to_numpy()
        else:
            s = satelite[satelite.municipio == cod].pivot_table(index=["ix", "iy"], columns="ano", values="satelite")
            s.columns = [f"s{x}" for x in s.columns]
            v = em_volta(d[["ix", "iy"]].merge(s.reset_index(), how="left", on=["ix", "iy"]).fillna(0), list(s.columns))
            v = pd.DataFrame(v, columns=s.columns)
            ganho = [x.groupby(["ix", "iy"]).size().rename(k) for x, k in ((a, "antes"), (n, "agora"))]
            g = d[["ix", "iy"]].merge(pd.concat(ganho, axis=1).fillna(0).reset_index(), how="left", on=["ix", "iy"]).fillna(0)
            t = em_volta(g, ["antes", "agora"])
            peso = np.maximum(t[:, 1] - t[:, 0], 0) * (d.px_construidos.fillna(0) > 0)     # onde as ligações aumentaram
            for ano in ANOS:
                if ano <= 2022:
                    d[f"p{ano}"] = d.domicilios * (v[f"s{ano}"] / v.s2022.clip(lower=1)).where(v.s2022 >= 1, 1).clip(0, 1.5)
                else:
                    novos = d.domicilios.sum() * (totais[ano][cod] / totais[2022][cod] - 1)
                    d[f"p{ano}"] = (d.domicilios + novos * peso / peso.sum()).clip(lower=0)
        series[c.NOMES[cod]] = {"metodo": "datas" if cod in com_data else "aproximado",
                                **{str(x): round(float(d[f"p{x}"].sum())) for x in ANOS}}
        saida.append(d[[*CHAVE, *[f"p{x}" for x in ANOS]]])
    evolucao = pd.concat(saida)
    evolucao.to_parquet(c.EVOLUCAO)
    dados_do_app(evolucao, censo).to_parquet(c.MODELOS / "celulas.parquet", index=False)
    prova.index = [c.NOMES.get(k, c.TODAS[k].replace("_", " ").title()) for k in prova.index]
    rel = {"fator": fator, "cidades": prova[["real", "estimado"]].to_dict("index"),
           "erro_medio_pontos": float((prova.real - prova.estimado).abs().mean() * 100), "series": series}
    (c.RELATORIOS / "evolucao.json").write_text(json.dumps(rel, indent=2, ensure_ascii=False), encoding="utf-8")
    print(prova[["real", "estimado"]].round(3).to_string(), rel["erro_medio_pontos"], fator)
    for k, v in series.items():
        print(k, v)


if __name__ == "__main__":
    main()

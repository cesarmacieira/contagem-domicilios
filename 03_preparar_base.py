"""Etapa 3: junta mapas e endereços. Uma linha por célula, ano e município."""
import hashlib
import json
import re
import zipfile
from concurrent.futures import ProcessPoolExecutor

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely import area, box, intersection, prepare

import config as c
from domicilios import mapas


def nome(cod):
    return c.NOMES.get(cod, c.TODAS[cod].replace("_", " ").title())


def enderecos(cod):
    d = pd.read_csv(c.CNEFE / f"{cod}_{c.TODAS[cod]}.zip", sep=";",
                    usecols=["LATITUDE", "LONGITUDE", "NV_GEO_COORD", "COD_ESPECIE", "COD_TIPO_ESPECI"])
    d = d[d.COD_ESPECIE == 1]                      # domicílios particulares
    bons = d[d.NV_GEO_COORD <= 3]                  # 4 a 6 são só a face, a localidade ou o setor
    pts = gpd.points_from_xy(bons.LONGITUDE, bons.LATITUDE, crs=4674).to_crs(c.EPSG)
    e = pd.DataFrame({"ix": np.floor(pts.x / c.LADO).astype(int), "iy": np.floor(pts.y / c.LADO).astype(int),
                      "apto": (bons.COD_TIPO_ESPECI == 103).to_numpy()})
    g = e.groupby(["ix", "iy"]).agg(domicilios=("apto", "size"), apartamentos=("apto", "sum")).reset_index()
    return g, len(d), len(bons)


def celulas_do_municipio(cod):
    """Células com a área dentro do município e a situação urbana ou rural do centro."""
    s = gpd.read_file(c.MALHA, where=f"CD_MUN='{cod}'", columns=["CD_SETOR", "SITUACAO"]).to_crs(c.EPSG)
    contorno = s.geometry.buffer(0.5).union_all()
    x0, y0, x1, y1 = [int(np.floor(v / c.LADO)) for v in contorno.bounds]
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
    g = pd.DataFrame({"ix": gx.ravel(), "iy": gy.ravel()})
    L = c.LADO
    prepare(contorno)
    q = box(g.ix * L, g.iy * L, (g.ix + 1) * L, (g.iy + 1) * L)
    g["dentro"] = area(intersection(q, contorno)) / L**2
    centros = gpd.GeoDataFrame(g[["ix", "iy"]], geometry=gpd.points_from_xy((g.ix + .5) * L, (g.iy + .5) * L), crs=c.EPSG)
    j = gpd.sjoin(centros, s[["SITUACAO", "geometry"]], how="left").drop_duplicates(["ix", "iy"])
    g["situacao"] = j.SITUACAO.to_numpy()
    return g[g.dentro > 0].reset_index(drop=True)


LIGACOES_VIZ = ("uc_res", "uc_res_des", "uc_rural", "uc_outros", "uc_novas", "uc_baixo", "uc_kwh")
COLUNAS10 = ["dom2010", "apto2010", "end2010", "end_apto2010", "naores2010", "obras2010"]


def enderecos_2010():
    """Endereços de 2010 por setor: domicílios (inclui vagos e de temporada), apartamentos, outros usos e obras."""
    if c.SETORES10.exists():
        return pd.read_parquet(c.SETORES10)
    soma = {}
    for arq in sorted(c.CNEFE10.glob("*.zip")):
        with zipfile.ZipFile(arq) as z:
            for x in z.read(z.namelist()[0]).split(b"\n"):
                if len(x) > 472:
                    chave = x[:15], x[471:473], b"APARTAMENTO" in x[141:311]
                    soma[chave] = soma.get(chave, 0) + 1
    t = pd.DataFrame([(k[0].decode().replace(" ", "0"), k[1].decode(), k[2], n) for k, n in soma.items()],
                     columns=["setor", "especie", "apto", "n"])
    casa, fora = t.especie == "01", t.especie.isin(["02", "03", "04", "05", "06"])
    t = pd.DataFrame({"setor": t.setor, "end2010": t.n * casa, "end_apto2010": t.n * (casa & t.apto),
                      "naores2010": t.n * fora, "obras2010": t.n * (t.especie == "07")})
    t = t.groupby("setor").sum().astype("float64").reset_index()
    t.to_parquet(c.SETORES10)
    return t


def censo_2010(cod, cel):
    """Pares célula x setor de 2010, com a parte do setor em cada célula e os totais do setor."""
    partes = []
    for nome in ("SP_Capital", "SP_Exceto_Capital"):
        with zipfile.ZipFile(next(c.CENSO10.glob(f"{nome}_2*.zip"))) as z:
            csv = next(n for n in z.namelist() if re.search(r"Domicilio01_SP\d?\.csv$", n, re.I))
            t = pd.read_csv(z.open(csv), sep=";", encoding="latin1", dtype=str, usecols=["Cod_setor", "V002", "V005"])
        partes.append(t[t.Cod_setor.str.startswith(str(cod))])
    t = pd.concat(partes)
    for v in ("V002", "V005"):              # "X" é valor omitido por sigilo
        t[v] = pd.to_numeric(t[v].str.replace(",", "."), errors="coerce").fillna(0)
    t = t.rename(columns={"Cod_setor": "setor", "V002": "dom2010", "V005": "apto2010"})
    s = gpd.read_file(f"zip://{(c.CENSO10 / 'sp_setores_censitarios.zip').as_posix()}",
                      where=f"CD_GEOCODM='{cod}'", columns=["CD_GEOCODI", "CD_GEOCODM"]).to_crs(c.EPSG)
    if s.empty:
        raise ValueError(f"setores de 2010 não encontrados para {cod}")
    s["geometry"] = s.geometry.make_valid()
    s = s.rename(columns={"CD_GEOCODI": "setor"}).merge(t, on="setor", how="left").merge(enderecos_2010(), on="setor", how="left")
    s[COLUNAS10] = s[COLUNAS10].fillna(0)
    s["area"] = s.area
    q = gpd.GeoDataFrame(cel[["ix", "iy"]], crs=c.EPSG, geometry=box(
        cel.ix * c.LADO, cel.iy * c.LADO, (cel.ix + 1) * c.LADO, (cel.iy + 1) * c.LADO))
    i, j = s.sindex.query(q.geometry, predicate="intersects")
    metros = area(intersection(q.geometry.to_numpy()[i], s.geometry.to_numpy()[j]))
    r = s.iloc[j][["setor", *COLUNAS10]].reset_index(drop=True)
    r.insert(0, "metros", metros)
    r.insert(0, "iy", cel.iy.to_numpy()[i])
    r.insert(0, "ix", cel.ix.to_numpy()[i])
    return r[r.metros > 1].reset_index(drop=True)


def repartir_2010(d, pares):
    """Reparte os totais de cada setor pelas células, na proporção da área construída vista no mapa."""
    p = pares.merge(d[["ix", "iy", "px_construidos"]], on=["ix", "iy"], how="left")
    peso = p.metros * (p.px_construidos.fillna(0) + 1)      # o +1 cobre setores sem construção no mapa
    parte = peso / peso.groupby(p.setor).transform("sum")
    px_setor = (p.px_construidos.fillna(0) * p.metros / c.LADO**2).groupby(p.setor).transform("sum")
    r = p[COLUNAS10].mul(parte, axis=0)
    r["end_por_px2010"] = p.end2010 / px_setor.clip(lower=20) * p.metros
    r["metros"] = p.metros
    r = r.groupby([p.ix, p.iy]).sum()
    r["end_por_px2010"] /= r.pop("metros")
    d = d.merge(r.reset_index(), on=["ix", "iy"], how="left")
    novas = [*COLUNAS10, "end_por_px2010"]
    d[novas] = d[novas].fillna(0)
    return d


def mapas_do_ano(ano, cod, lim):
    urls = mapas.blocos(ano, lim)
    pastas = [c.CELULAS / str(ano) / (hashlib.md5(u.encode()).hexdigest()[:16] + ".parquet") for u, _, _ in urls]
    if not all(p.exists() for p in pastas):
        return None
    d = pd.concat([pd.read_parquet(p) for p in pastas])
    return juntar(d)


def juntar(d):
    """Junta os blocos. Eles se sobrepõem nas bordas, então cada pixel repetido conta uma vez só."""
    g = d.groupby(["ix", "iy"], as_index=False)[mapas.SOMAS].sum()
    cheio = (c.LADO / mapas.PIXEL) ** 2
    fator = (cheio / g.px_validos.clip(lower=1)).clip(upper=1)
    colunas = [s for s in mapas.SOMAS if s != "px_total"]
    g[colunas] = g[colunas].mul(fator, axis=0)
    g["altura_max"] = d.groupby(["ix", "iy"]).altura_max.max().to_numpy()
    return g.drop(columns="px_total")


def preparar(cod):
    pasta, L = c.RAIZ / "data" / "estaticos_v2", c.LADO
    guardado, guardado10 = pasta / f"{cod}.parquet", pasta / f"{cod}_2010.parquet"
    if guardado10.exists():              # a geometria e o Censo 2010 não mudam entre execuções
        cel, pares = pd.read_parquet(guardado), pd.read_parquet(guardado10)
    else:
        cel = celulas_do_municipio(cod)
        pares = censo_2010(cod, cel)
        pasta.mkdir(exist_ok=True)
        cel.to_parquet(guardado)
        pares.to_parquet(guardado10)
    lim = (cel.ix.min() * L - 2 * L, cel.iy.min() * L - 2 * L, cel.ix.max() * L + 3 * L, cel.iy.max() * L + 3 * L)
    end, total, com_ponto = enderecos(cod)
    partes, resumo = [], None
    for ano in (c.ANOS if cod in c.CIDADES else (c.ANO_CENSO,)):
        m = mapas_do_ano(ano, cod, lim)
        if m is None:
            print(f"{nome(cod)}: mapas de {ano} incompletos, rode a etapa 2", flush=True)
            continue
        # vizinhança de 3 x 3 células, calculada antes do recorte do município
        d = repartir_2010(cel.merge(vizinhos(m), on=["ix", "iy"], how="left"), pares)
        d = vizinhos(d, ("end2010", "end_apto2010", "naores2010"), (1, 2))
        d["cobertura"] = (d.px_validos.fillna(0) * mapas.PIXEL**2 / L**2).clip(upper=1)
        if ano == c.ANO_CENSO:
            d = d.merge(end, on=["ix", "iy"], how="left")
            d[["domicilios", "apartamentos"]] = d[["domicilios", "apartamentos"]].fillna(0)
            d = juntar_ligacoes(d, cod)
            resumo = resumir(d, total, com_ponto)
        d.insert(0, "municipio", cod)
        d.insert(1, "ano", ano)
        partes.append(d)
    print(nome(cod), "pronta", flush=True)
    return (pd.concat(partes, ignore_index=True) if partes else pd.DataFrame()), resumo


def main():
    enderecos_2010()                     # gera a tabela uma vez, antes de dividir o trabalho
    with ProcessPoolExecutor(4) as ex:
        saidas = dict(zip(c.TODAS, ex.map(preparar, c.TODAS)))
    base = pd.concat([b for b, _ in saidas.values()], ignore_index=True)
    base.to_parquet(c.BASE)
    resumo = {nome(k): r for k, (_, r) in saidas.items()}
    (c.RELATORIOS / "dados.json").write_text(json.dumps(resumo, indent=2, ensure_ascii=False), encoding="utf-8")


def vizinhos(m, colunas=("n_construcoes", "px_construidos", "volume", "area_h3", "area_h5"), raios=(1, 2)):
    """Soma das células em volta, sem a própria: raio 1 é o quadrado de 600 m e raio 2 o de 1 km."""
    x0, y0 = m.ix.min(), m.iy.min()
    forma = (m.iy.max() - y0 + 1, m.ix.max() - x0 + 1)
    for col in colunas:
        a = np.zeros(forma)
        a[m.iy - y0, m.ix - x0] = m[col].fillna(0)
        for r in raios:
            p = np.pad(np.pad(a, r).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
            k = 2 * r + 1
            soma = p[k:, k:] - p[:-k, k:] - p[k:, :-k] + p[:-k, :-k]
            m[f"{col}_viz" + ("" if r == 1 else str(r))] = (soma - a)[m.iy - y0, m.ix - x0].clip(min=0)
    return m


def juntar_ligacoes(d, cod):
    """Ligações de energia, só no ano do Censo: na célula e somadas em volta."""
    e = pd.read_parquet(c.LIGACOES)
    d = d.merge(e[e.municipio == cod].drop(columns="municipio"), on=["ix", "iy"], how="left")
    novas = [k for k in e if k.startswith("uc_")]
    d[novas] = d[novas].fillna(0)
    d = vizinhos(d, LIGACOES_VIZ, (1, 2))
    r = pd.read_parquet(c.REPARTIDAS)
    d = d.merge(r[r.municipio == cod].drop(columns="municipio"), on=["ix", "iy"], how="left")
    novas = ["uc_dv30", "uc_dv60", "uc_da30", "uc_g30"]
    d[novas] = d[novas].fillna(0)
    return vizinhos(d, ("uc_dv30", "uc_da30"), (1, 2))


def resumir(d, total, com_ponto):
    r = {"domicilios_cnefe": total, "com_coordenada_propria": com_ponto,
         "nas_celulas": int(d.domicilios.sum())}
    for s, g in d.groupby("situacao"):
        ok = g.cobertura >= .99
        r[s] = {"celulas": len(g), "area_com_mapa": round(float((g.cobertura * g.dentro).sum() / g.dentro.sum()), 3),
                "domicilios": int(g.domicilios.sum()),
                "domicilios_com_mapa": round(float(g.domicilios[ok].sum() / g.domicilios.sum()), 3)}
    return r


if __name__ == "__main__":
    main()

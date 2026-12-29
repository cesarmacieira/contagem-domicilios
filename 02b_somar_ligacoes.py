"""Etapa 2b: soma por célula as ligações de energia da ANEEL (BDGD), de cada distribuidora."""
import zipfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import pyogrio

import config as c

MESES = [f"ENE_{i:02d}" for i in range(1, 13)]
CHAVE = ["municipio", "ix", "iy"]


def ler(nome, ano=c.ANO_CENSO):
    """Lê uma vez a base da distribuidora e guarda só as ligações das nossas cidades."""
    guardado = c.LIGACOES_ANO / f"{nome}_{ano}.parquet"
    if not guardado.exists():
        guardado.parent.mkdir(exist_ok=True)
        extrair(nome, ano).to_parquet(guardado)
    return pd.read_parquet(guardado)


def extrair(nome, ano):
    """Ligações de baixa tensão das nossas cidades, com a posição do poste e a do transformador.

    Os nomes de camadas e colunas mudam de maiúsculas para minúsculas entre os anos.
    """
    z = c.BDGD / f"{nome}_{ano}.zip"
    with zipfile.ZipFile(z) as a:
        p = f"/vsizip/{z.as_posix()}/" + next(n[:n.index(".gdb") + 4] for n in a.namelist() if ".gdb" in n)
    camadas = {n.upper(): n for n, _ in pyogrio.list_layers(p)}

    def tabela(camada, colunas, **k):
        campos = {x.upper(): x for x in pyogrio.read_info(p, layer=camadas[camada])["fields"]}
        t = pyogrio.read_dataframe(p, layer=camadas[camada], columns=[campos[x] for x in colunas], **k)
        return t.rename(columns={v: n for n, v in campos.items()})

    onde = "MUN IN (" + ",".join(f"'{x}'" for x in c.TODAS) + ")"
    u = tabela("UCBT_TAB", ["PN_CON", "UNI_TR_MT", "MUN", "CLAS_SUB", "SIT_ATIV", "DAT_CON", *MESES], where=onde, read_geometry=False)
    u["kwh"], u["meses"] = u[MESES].mean(axis=1), (u[MESES] > 0).sum(axis=1)
    for camada, chave, x, y in (("PONNOT", "PN_CON", "px", "py"), ("UNTRMT", "UNI_TR_MT", "tx", "ty")):
        g = tabela(camada, ["COD_ID"]).drop_duplicates("COD_ID").to_crs(c.EPSG)
        u[x] = u[chave].map(pd.Series(g.geometry.x.to_numpy(), g.COD_ID))
        u[y] = u[chave].map(pd.Series(g.geometry.y.to_numpy(), g.COD_ID))
    u["municipio"] = u.MUN.astype(int)
    return u[["municipio", "PN_CON", "CLAS_SUB", "SIT_ATIV", "DAT_CON", "kwh", "meses", "px", "py", "tx", "ty"]]


def celula(u, x, y):
    ok = x.notna() & y.notna()
    return u[ok].assign(ix=np.floor(x[ok] / c.LADO).astype(int), iy=np.floor(y[ok] / c.LADO).astype(int))


def somar(u):
    """Uma linha por célula. Usa o poste; onde ele falta, o transformador."""
    v = celula(u, u.px.fillna(u.tx), u.py.fillna(u.ty))
    data = pd.to_datetime(v.DAT_CON, format="%d/%m/%Y", errors="coerce")
    casa, ativa, rural = v.CLAS_SUB.str.startswith("RE"), v.SIT_ATIV == "AT", v.CLAS_SUB.str.startswith("RU")
    antes = ~(data > c.DATA_CENSO)                      # ligadas depois do Censo não contam
    r = v[CHAVE].assign(
        uc_res=casa & ativa & antes, uc_res_des=casa & ~ativa, uc_rural=rural & ativa, uc_outros=~casa & ~rural & ativa,
        uc_novas=casa & ativa & antes & (data >= "2010-08-01"), uc_baixo=casa & ativa & (v.kwh < 30),
        uc_kwh=v.kwh.where(casa & ativa, 0)).astype({"uc_kwh": float}).groupby(CHAVE).sum().astype(float)
    u = u[u.CLAS_SUB.str.startswith("RE") & (u.SIT_ATIV == "AT")]
    longe = np.hypot(u.px - u.tx, u.py - u.ty) > 1500   # vínculo errado com o transformador
    t = celula(u, u.tx.where(~longe, u.px).fillna(u.px), u.ty.where(~longe, u.py).fillna(u.py))
    r = r.join(t.groupby(CHAVE).size().rename("uc_trafo"), how="outer")
    v = celula(u, u.px, u.py)
    poste = v.groupby([*CHAVE, "PN_CON"]).size()
    g = poste.groupby(level=[0, 1, 2])
    return r.join(pd.DataFrame({
        "uc_poste_max": g.max(), "uc_postes": g.size(), "uc_em_predio": poste.where(poste >= 20, 0).groupby(level=[0, 1, 2]).sum(),
        "uc_cheia": v[v.meses >= 11].groupby(CHAVE).size()}), how="outer").fillna(0)


def processar(nome):
    r = somar(ler(nome))
    print(f"{nome}: {int(r.uc_res.sum())} ligações residenciais ativas", flush=True)
    return r


def guardar(nome, ano):
    if not (c.LIGACOES_ANO / f"{nome}_{ano}.parquet").exists():
        ler(nome, ano)


def main():
    with ProcessPoolExecutor(2) as ex:                  # a Enel sozinha usa vários GB de memória
        r = pd.concat(ex.map(processar, c.DISTRIBUIDORAS))
        for ano, itens in c.BDGD_DEPOIS.items():        # guardadas para a etapa 5
            list(ex.map(guardar, itens, [ano] * len(itens)))
    r.groupby(level=[0, 1, 2]).sum().reset_index().to_parquet(c.LIGACOES)


if __name__ == "__main__":
    main()

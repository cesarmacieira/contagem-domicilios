"""Etapa 3b: treina a rede neural (GPU) e grava estimativas em que cada cidade ficou fora do treino.

Uso: python 03b_treinar_rede.py            validação, prova e modelo final
"""
import time

import numpy as np
import pandas as pd
import torch

import config as c
from domicilios import rede as R

PARTES, SEMENTES = 5, 3


def main():
    disp = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    base = pd.read_parquet(c.BASE)
    d = base[base.ano == c.ANO_CENSO].reset_index(drop=True)
    t = R.tabela(d)
    fora = ~d.municipio.isin(c.CIDADES_PROVA)       # a escala dos atributos também não vê a prova
    nomes = [k for k in t if k[0] != "_"]
    media, desvio = t.loc[fora, nomes].mean(), t.loc[fora, nomes].std() + 1e-6
    dados = R.carregar(d, t, media, desvio, disp)
    validas, prova = list(c.CIDADES), list(c.CIDADES_PROVA)
    grupos = [prova] + [validas[i::PARTES] for i in range(PARTES)]
    saida, inicio = np.full(len(d), np.nan), time.time()
    guarda = c.REDE.with_name("rede_partes")        # cada treino pronto fica guardado; dá para retomar
    guarda.mkdir(exist_ok=True)
    for n, alvo in enumerate(grupos):
        treino = {k: v for k, v in dados.items() if k not in alvo and k not in prova}
        for s in range(SEMENTES):
            arq = guarda / f"{n}_{s}.npz"
            if not arq.exists() or arq.stat().st_mtime < c.BASE.stat().st_mtime:
                m = R.treinar(treino, s)
                np.savez(arq, **{str(k): R.prever(m, dados[k]) for k in alvo})
                print(alvo, "semente", s, round(time.time() - inicio), "s", flush=True)
        for k in alvo:
            saida[dados[k]["indice"]] = np.mean([np.load(guarda / f"{n}_{s}.npz")[str(k)] for s in range(SEMENTES)], axis=0)
    r = d[["municipio", "ix", "iy"]].assign(rede=saida)
    r[r.rede.notna()].to_parquet(c.REDE)
    c.MODELOS.mkdir(exist_ok=True)
    pesos = [{k: v.half().cpu() for k, v in R.treinar(dados, s).state_dict().items()} for s in range(SEMENTES)]
    torch.save({"redes": pesos, "atributos": nomes, "media": media.tolist(), "desvio": desvio.tolist()}, c.MODELOS / "rede.pt")
    print("modelo final gravado", flush=True)


if __name__ == "__main__":
    main()

"""Etapa 2: lê os mapas do Google direto da nuvem e soma por célula de 200 m.

Uso: python 02_extrair_construcoes.py --anos 2022 --cidades 3549904
"""
import argparse
import hashlib
from concurrent.futures import ProcessPoolExecutor, as_completed

import geopandas as gpd

import config as c
from domicilios import mapas


def limites(cod):
    setores = gpd.read_file(c.MALHA, where=f"CD_MUN='{cod}'", columns=["CD_MUN"]).to_crs(c.EPSG)
    x0, y0, x1, y1 = setores.total_bounds
    m = 4 * c.LADO      # folga para a vizinhança das células da borda
    return x0 - m, y0 - m, x1 + m, y1 + m


def arquivo(ano, url):
    return c.CELULAS / str(ano) / (hashlib.md5(url.encode()).hexdigest()[:16] + ".parquet")


def processar(ano, url, x, y):
    destino = arquivo(ano, url)
    df = mapas.ler_bloco(url, x, y)
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_suffix(".part")
    df.to_parquet(parcial)
    parcial.replace(destino)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--anos", type=int, nargs="+", default=list(c.ANOS))
    p.add_argument("--cidades", type=int, nargs="+", default=None)
    p.add_argument("--processos", type=int, default=8)
    a = p.parse_args()
    # as cidades só de treino precisam apenas do ano do Censo
    pares = {(ano, cod) for ano in a.anos for cod in (a.cidades or c.CIDADES)}
    if not a.cidades and c.ANO_CENSO in a.anos:
        pares |= {(c.ANO_CENSO, cod) for cod in c.CIDADES_TREINO | c.CIDADES_PROVA}
    areas = {cod: limites(cod) for cod in {cod for _, cod in pares}}
    tarefas = sorted({(ano, *b) for ano, cod in pares for b in mapas.blocos(ano, areas[cod])})
    faltam = [t for t in tarefas if not arquivo(*t[:2]).exists()]
    print(f"{len(tarefas)} blocos, {len(faltam)} por ler", flush=True)
    with ProcessPoolExecutor(a.processos) as ex:
        fs, falhas = [ex.submit(processar, *t) for t in faltam], 0
        for n, f in enumerate(as_completed(fs), 1):
            if f.exception():           # segue com os outros; rode de novo para completar
                falhas += 1
                print(f"falha: {f.exception()!r}"[:200], flush=True)
            if n % 10 == 0 or n == len(fs):
                print(f"{n}/{len(fs)}", flush=True)
    if falhas:
        raise SystemExit(f"{falhas} blocos falharam. Rode este comando de novo para completar.")


if __name__ == "__main__":
    main()

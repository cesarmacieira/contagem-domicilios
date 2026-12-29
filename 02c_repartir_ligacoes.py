"""Etapa 2c: guarda os mapas de 2022 em 4 m e reparte as ligações de cada poste pelas construções em volta.

O poste pode estar em uma célula e as casas dele em outra. A repartição corrige isso sem mudar o total.
"""
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from scipy.ndimage import gaussian_filter

import config as c
from domicilios import mapas

POR_CELULA = int(c.LADO / mapas.PIXEL)      # 50 pixels de 4 m
FINO = 5                                    # a conta usa pixels de 20 m


def grade(cod):
    s = gpd.read_file(c.MALHA, where=f"CD_MUN='{cod}'", columns=["CD_MUN"]).to_crs(c.EPSG)
    x0, y0, x1, y1 = np.floor(np.array(s.total_bounds) / c.LADO).astype(int)
    return x0 - 3, y0 - 3, x1 + 4, y1 + 4


def ler(url):
    for n in range(8):
        try:
            return mapas.baixar_reduzido(url, 3125)
        except (OSError, rasterio.errors.RasterioError):
            time.sleep(4 * (n + 1))
    raise OSError(f"não consegui ler {url}")


def guardar_mapa(cod):
    """Contagem, altura e presença em 8 bits. A linha 0 é o norte."""
    destino, origem = c.MAPAS / f"{cod}.npy", c.MAPAS / f"{cod}_o.npy"
    if origem.exists():
        return
    x0, y0, x1, y1 = grade(cod)
    a = np.zeros((3, (y1 - y0) * POR_CELULA, (x1 - x0) * POR_CELULA), "uint8")

    def um(bloco):
        url, bx, by = bloco
        m = ler(url)
        m = np.where((m >= 0).all(0), m, 0)
        q = np.stack([m[0] * 6000, m[1] * 3, m[2] * 255]).clip(0, 255).round().astype("uint8")
        l0, k0 = y1 * POR_CELULA - round(by / mapas.PIXEL), round(bx / mapas.PIXEL) - x0 * POR_CELULA
        la, lb = max(l0, 0), min(l0 + q.shape[1], a.shape[1])
        ka, kb = max(k0, 0), min(k0 + q.shape[2], a.shape[2])
        if la < lb and ka < kb:
            a[:, la:lb, ka:kb] = np.maximum(a[:, la:lb, ka:kb], q[:, la - l0:lb - l0, ka - k0:kb - k0])

    with ThreadPoolExecutor(8) as ex:
        list(ex.map(um, mapas.blocos(c.ANO_CENSO, (x0 * c.LADO, y0 * c.LADO, x1 * c.LADO, y1 * c.LADO))))
    np.save(destino, a)
    np.save(origem, [x0, y1])
    print(f"{cod}: mapa guardado", flush=True)


def soma_blocos(a, n):
    return np.add.reduceat(np.add.reduceat(a, np.arange(0, a.shape[0], n), 0), np.arange(0, a.shape[1], n), 1)


def pontos(u, x0, y1, lado, forma):
    """Ligações por pixel, na posição do poste ou, sem ele, do transformador."""
    x, y = u.px.fillna(u.tx).to_numpy(), u.py.fillna(u.ty).to_numpy()
    ok = np.isfinite(x) & np.isfinite(y)
    i = np.floor((y1 * c.LADO - y[ok]) / lado).astype(int)
    j = np.floor((x[ok] - x0 * c.LADO) / lado).astype(int)
    d = (i >= 0) & (j >= 0) & (i < forma[0]) & (j < forma[1])
    p = np.zeros(forma, "float32")
    np.add.at(p, (i[d], j[d]), 1)
    return p


def espalhar(p, peso, sigma):
    """Cada ligação vai para os pixels vizinhos na proporção do peso. O total se mantém, salvo na borda."""
    if peso is None:
        return gaussian_filter(p, sigma)
    peso = peso + 0.02
    return peso * gaussian_filter(p / np.maximum(gaussian_filter(peso, sigma), 1e-6), sigma)


def repartir(cod, u):
    m = np.load(c.MAPAS / f"{cod}.npy", mmap_mode="r")
    x0, y1 = np.load(c.MAPAS / f"{cod}_o.npy")
    presenca, altura = np.asarray(m[2], "float32"), np.asarray(m[1], "float32") / 3
    constr = np.where(presenca > 87, presenca / 255, 0)
    area, volume = soma_blocos(constr, FINO), soma_blocos(constr * altura.clip(2.5, 60), FINO)
    p = pontos(u, x0, y1, FINO * mapas.PIXEL, area.shape)
    s = {k: soma_blocos(espalhar(p, w, sg), POR_CELULA // FINO) for k, w, sg in (
        ("uc_dv30", volume, 1.5), ("uc_dv60", volume, 3), ("uc_da30", area, 1.5), ("uc_g30", None, 1.5))}
    h, w = s["uc_g30"].shape
    ix, iy = np.meshgrid(x0 + np.arange(w), y1 - 1 - np.arange(h))
    d = pd.DataFrame({"municipio": cod, "ix": ix.ravel(), "iy": iy.ravel(), **{k: v.ravel() for k, v in s.items()}})
    # pontos em 8 m, que a rede neural lê junto com o mapa
    f = pontos(u, x0, y1, 2 * mapas.PIXEL, (m.shape[1] // 2, m.shape[2] // 2))
    np.save(c.MAPAS / f"{cod}_uc.npy", np.stack([
        np.clip(np.log1p(f * 4) * 32, 0, 255), np.clip(np.log1p(gaussian_filter(f, 3) * 60) * 40, 0, 255)]).astype("uint8"))
    return d[d.uc_g30 > 0.01]


def main():
    c.MAPAS.mkdir(parents=True, exist_ok=True)
    for cod in c.TODAS:
        guardar_mapa(cod)
    partes = []
    for nome in c.DISTRIBUIDORAS:
        u = pd.read_parquet(c.LIGACOES_ANO / f"{nome}_{c.ANO_CENSO}.parquet")
        depois = pd.to_datetime(u.DAT_CON, format="%d/%m/%Y", errors="coerce") > c.DATA_CENSO
        partes.append(u.loc[u.CLAS_SUB.str.startswith("RE") & (u.SIT_ATIV == "AT") & ~depois, ["municipio", "px", "py", "tx", "ty"]])
    grupos = [(k, g) for k, g in pd.concat(partes).groupby("municipio")]
    with ProcessPoolExecutor(3) as ex:
        r = pd.concat(ex.map(repartir, *zip(*grupos)))
    r.to_parquet(c.REPARTIDAS)
    print(f"{len(grupos)} cidades, {r.uc_dv30.sum():.0f} ligações repartidas")


if __name__ == "__main__":
    main()

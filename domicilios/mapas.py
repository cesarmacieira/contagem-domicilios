"""Leitura dos mapas Open Buildings Temporal e soma por célula de 200 m."""
import json
import struct
import time
import warnings
from functools import lru_cache

import numpy as np
import pandas as pd
import rasterio
import requests

import config as c

FATOR = 8               # lê a versão reduzida de 4 m, a resolução efetiva do mapa; é a média exata dos pixels
PIXEL = 0.5 * FATOR
LIMIAR = 0.34           # presença mínima para o pixel contar como construído
ALTURAS = (0, 4, 8, 12, 18, 25, 35, 1000)
SOMAS = ["px_total", "px_validos", "n_construcoes", "presenca", "px_construidos",
         "volume"] + [f"area_h{i}" for i in range(len(ALTURAS) - 1)]


@lru_cache(None)
def manifesto(token, ano):
    copia = c.BRUTO / "manifestos" / f"{token}_{ano}.json"
    if not copia.exists():
        r = requests.get(f"{c.URL_GOOGLE}manifests/{token}_EPSG_{c.EPSG}_{ano}_06_30.json", timeout=60)
        r.raise_for_status()
        copia.parent.mkdir(parents=True, exist_ok=True)
        copia.write_text(r.text, encoding="utf-8")
    return json.loads(copia.read_text(encoding="utf-8"))


def blocos(ano, limites):
    """(endereço, x, y) dos blocos do ano que tocam o retângulo (xmin, ymin, xmax, ymax)."""
    x0, y0, x1, y1 = limites
    achados = []
    for token in c.S2_TOKENS:
        m = manifesto(token, ano)
        prefixo = m["uriPrefix"].replace("gs://", "https://storage.googleapis.com/")
        for conjunto in m["tilesets"]:
            for s in conjunto["sources"]:
                t, d = s["affineTransform"], s["dimensions"]
                bx, by = t["translateX"], t["translateY"]
                if bx < x1 and bx + d["width"] * .5 > x0 and by > y0 and by - d["height"] * .5 < y1:
                    achados.append((prefixo + s["uris"][0], bx, by))
    return sorted(set(achados))


def somar(contagem, altura, presenca, x0, y0, pixel=PIXEL, lado=c.LADO):
    """Soma os pixels por célula. Pixels sem dado (-99) não entram, mas são contados."""
    nl, nc = contagem.shape
    ix = np.floor((x0 + (np.arange(nc) + .5) * pixel) / lado).astype(int)
    iy = np.floor((y0 - (np.arange(nl) + .5) * pixel) / lado).astype(int)
    cx, cy = np.flatnonzero(np.r_[True, np.diff(ix) != 0]), np.flatnonzero(np.r_[True, np.diff(iy) != 0])

    def bloco(a):
        return np.add.reduceat(np.add.reduceat(a, cy, axis=0, dtype="float64"), cx, axis=1)

    ok = (contagem >= 0) & (presenca >= 0) & (altura >= 0)
    constr = ok & (presenca >= LIMIAR)
    area = pixel * pixel
    saida = {
        "px_total": bloco(np.ones_like(contagem)), "px_validos": bloco(ok),
        # o valor do pixel é a fração de construção em 0,5 m; a média precisa voltar à soma
        "n_construcoes": bloco(np.where(ok, contagem, 0)) * (pixel / .5) ** 2,
        "presenca": bloco(np.where(ok, presenca, 0)) * area,
        "px_construidos": bloco(constr) * area,
        "volume": bloco(np.where(constr, altura, 0)) * area,
    }
    for i, (a, b) in enumerate(zip(ALTURAS[:-1], ALTURAS[1:])):
        saida[f"area_h{i}"] = bloco(constr & (altura >= a) & (altura < b)) * area
    altos = np.where(constr, altura, 0)
    saida["altura_max"] = np.maximum.reduceat(np.maximum.reduceat(altos, cy, axis=0), cx, axis=1)
    gx, gy = np.meshgrid(ix[cx], iy[cy])
    return pd.DataFrame({"ix": gx.ravel(), "iy": gy.ravel(), **{k: v.ravel() for k, v in saida.items()}})


class _Trecho:
    """Arquivo em memória com o cabeçalho e um único trecho do original; o resto fica vazio."""
    def __init__(self, cabecalho, inicio, dados):
        self.partes, self.pos = ((0, cabecalho), (inicio, dados)), 0
        self.fim = inicio + len(dados)

    def seek(self, pos, modo=0):
        self.pos = pos + (0, self.pos, self.fim)[modo]
        return self.pos

    def tell(self):
        return self.pos

    def read(self, n=-1):
        n = self.fim - self.pos if n < 0 else max(0, min(n, self.fim - self.pos))
        saida = bytearray(n)
        for inicio, dados in self.partes:
            a, b = max(self.pos, inicio), min(self.pos + n, inicio + len(dados))
            if a < b:
                saida[a - self.pos:b - self.pos] = dados[a - inicio:b - inicio]
        self.pos += n
        return bytes(saida)

    def close(self):
        pass


def _ifds(h):
    """Lista (posição, largura, posições e tamanhos dos blocos) de cada versão guardada no TIFF."""
    if h[:4] != b"II*\x00":
        raise ValueError("TIFF fora do formato esperado")
    pos, achados = struct.unpack_from("<I", h, 4)[0], []
    while pos:
        n, tags = struct.unpack_from("<H", h, pos)[0], {}
        for i in range(n):
            tag, tipo, qtd = struct.unpack_from("<HHI", h, pos + 2 + 12 * i)
            if tag in (256, 324, 325):
                fmt = f"<{qtd}{'H' if tipo == 3 else 'I'}"
                onde = pos + 10 + 12 * i
                if struct.calcsize(fmt) > 4:
                    onde = struct.unpack_from("<I", h, onde)[0]
                tags[tag] = struct.unpack_from(fmt, h, onde)
        achados.append((pos, tags[256][0], tags[324], tags[325], pos + 2 + 12 * n))
        pos = struct.unpack_from("<I", h, pos + 2 + 12 * n)[0]
    return achados


def baixar_reduzido(url, largura):
    """Baixa em um só pedido a versão reduzida, em vez dos cerca de 650 MB do arquivo inteiro."""
    def pedir(a, b):
        r = requests.get(url, headers={"Range": f"bytes={a}-{b}"}, timeout=120)
        r.raise_for_status()
        return r.content

    h = bytearray(pedir(0, 400_000))
    pos, _, inicios, tamanhos, prox = next(i for i in _ifds(h) if i[1] == largura)
    a, b = min(inicios), max(i + t for i, t in zip(inicios, tamanhos))
    dados = pedir(a, b - 1)
    if len(dados) != b - a:
        raise OSError("download incompleto")
    struct.pack_into("<I", h, 4, pos)       # a versão reduzida passa a ser a imagem principal
    struct.pack_into("<I", h, prox, 0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", rasterio.errors.NotGeoreferencedWarning)
        with rasterio.open(_Trecho(bytes(h), a, dados)) as r:
            return r.read()


def ler_bloco(url, x0, y0, largura=25000, tentativas=8):
    for n in range(tentativas):
        try:
            a = baixar_reduzido(url, largura // FATOR)
            break
        except (OSError, rasterio.errors.RasterioError):
            if n == tentativas - 1:
                raise
            time.sleep(5 * (n + 1))
    d = somar(a[0], a[1], a[2], x0, y0)
    return d[d.px_validos > 0].reset_index(drop=True)

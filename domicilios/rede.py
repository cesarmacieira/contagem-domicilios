"""Rede neural que lê os mapas de 4 m, os postes e os atributos de cada célula."""
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F

import config as c
from domicilios import modelo as M

JANELA, PX = 16, 25          # 16 x 16 células por exemplo; 25 pixels de 8 m por célula
PASSOS, LOTE, TAXA = 2000, 12, 1.5e-3


def tabela(d):
    """Atributos em escala log, menos as frações. As últimas colunas são resposta, partida, uso e sinal."""
    x = M.atributos_energia(d)
    x = x[[k for k in x if not k.endswith("_viz2")]]
    diretos = [k for k in x if "fracao" in k or k in (
        "tamanho_medio", "altura_media", "altura_max", "altura_viz", "densidade2010_viz", "vagos2010", "uc_por_px")]
    t = pd.DataFrame({k: (x[k] if k in diretos else np.log1p(x[k].clip(lower=0))).fillna(0).astype("float32") for k in x})
    t["_y"], t["_base"] = d.domicilios, M.partida_energia(d)
    t["_ok"] = ((d.cobertura >= .99) & (d.dentro > .999)).astype("float32")
    t["_sinal"] = M.com_sinal(d).astype("float32")
    return t


def carregar(d, t, media, desvio, disp):
    """Por cidade: mapa em 8 m com cinco canais, grade de atributos e onde começar as janelas."""
    nomes, cidades = [k for k in t if k[0] != "_"], {}
    for cod, g in d.groupby("municipio"):
        m = np.load(c.MAPAS / f"{cod}.npy", mmap_mode="r")
        x0, y1 = np.load(c.MAPAS / f"{cod}_o.npy")
        z = [((a := np.asarray(m[q], "uint16"))[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) // 4 for q in range(3)]
        z = np.concatenate([np.stack(z).astype("uint8"), np.load(c.MAPAS / f"{cod}_uc.npy")])
        i, j, q = (y1 - 1 - g.iy).to_numpy(), (g.ix - x0).to_numpy(), t.loc[g.index]
        a = np.zeros((len(nomes) + 4, m.shape[1] // 50, m.shape[2] // 50), "float32")
        a[:len(nomes), i, j] = ((q[nomes] - media) / desvio).clip(-5, 5).to_numpy().T
        a[len(nomes):, i, j] = q[["_y", "_base", "_ok", "_sinal"]].to_numpy().T
        cidades[cod] = dict(mapa=torch.from_numpy(z).to(disp), grade=torch.from_numpy(a).to(disp),
                            inicio=np.argwhere((a[-1] > 0) & (a[-2] > 0)), indice=g.index.to_numpy(), i=i, j=j)
    return cidades


def bloco(a, b, passo):
    return nn.Sequential(nn.Conv2d(a, b, 3, padding=1), nn.GroupNorm(8, b), nn.GELU(),
                         nn.Conv2d(b, b, passo, stride=passo) if passo > 1 else nn.Identity())


class Rede(nn.Module):
    """Resume cada célula do mapa em 64 números, junta com os atributos e corrige a conta de partida."""
    def __init__(self, n):
        super().__init__()
        self.mapa = nn.Sequential(bloco(5, 48, 1), bloco(48, 96, 5), bloco(96, 128, 5), nn.Conv2d(128, 64, 1), nn.GELU())
        self.grade = nn.Sequential(nn.Conv2d(n + 1, 96, 1), nn.GELU(), nn.Conv2d(96, 96, 1), nn.GELU())
        self.fim = nn.Sequential(nn.Dropout2d(.15), nn.Conv2d(160, 128, 3, padding=1), nn.GroupNorm(8, 128), nn.GELU(),
                                 nn.Dropout2d(.15), nn.Conv2d(128, 128, 3, padding=1), nn.GELU(), nn.Conv2d(128, 1, 1))
        nn.init.zeros_(self.fim[-1].weight)
        nn.init.zeros_(self.fim[-1].bias)

    def forward(self, mapa, grade):
        n = grade.shape[1] - 4
        base, sinal = grade[:, n + 1:n + 2].clamp(min=.3), grade[:, n + 3:n + 4]
        x = torch.cat([self.mapa(mapa.float() / 255), self.grade(torch.cat([grade[:, :n], base.log()], 1))], 1)
        return torch.exp(self.fim(x).float().clamp(-4, 4)) * base * sinal


def perda(p, y, ok):
    """Erro absoluto em 200 m, 600 m e 1 km ao mesmo tempo."""
    p, y = p * ok, y * ok
    return sum((F.avg_pool2d(p, k, 1) - F.avg_pool2d(y, k, 1)).abs().mean() for k in (1, 3, 5)) / (y.mean() + 1)


def treinar(cidades, semente, passos=PASSOS):
    torch.manual_seed(semente)
    rng, nomes = np.random.default_rng(semente), list(cidades)
    disp, n = cidades[nomes[0]]["grade"].device, cidades[nomes[0]]["grade"].shape[0] - 4
    chance = np.array([len(cidades[k]["inicio"]) ** .5 for k in nomes])
    rede = Rede(n).to(disp).train()
    otim = torch.optim.AdamW(rede.parameters(), TAXA, weight_decay=.02)
    ritmo = torch.optim.lr_scheduler.OneCycleLR(otim, TAXA, passos, pct_start=.1)
    for _ in range(passos):
        mapas, grades = [], []
        for k in rng.choice(nomes, LOTE, p=chance / chance.sum()):
            d = cidades[k]
            i, j = d["inicio"][rng.integers(len(d["inicio"]))]
            i = min(max(0, i - rng.integers(JANELA)), d["grade"].shape[1] - JANELA)
            j = min(max(0, j - rng.integers(JANELA)), d["grade"].shape[2] - JANELA)
            a = d["mapa"][:, i * PX:(i + JANELA) * PX, j * PX:(j + JANELA) * PX]
            b, giro, espelho = d["grade"][:, i:i + JANELA, j:j + JANELA], int(rng.integers(4)), rng.random() < .5
            a, b = torch.rot90(a, giro, (1, 2)), torch.rot90(b, giro, (1, 2))
            mapas.append(a.flip(2) if espelho else a)
            grades.append(b.flip(2) if espelho else b)
        g = torch.stack(grades)
        with torch.autocast(disp.type, dtype=torch.bfloat16):
            p = rede(torch.stack(mapas), g)
        erro = perda(p, g[:, n:n + 1], g[:, n + 2:n + 3])
        otim.zero_grad()
        erro.backward()
        nn.utils.clip_grad_norm_(rede.parameters(), 1.)
        otim.step()
        ritmo.step()
    return rede.eval()


@torch.no_grad()
def prever(rede, d, lado=24, folga=3):
    h, w = d["grade"].shape[1:]
    z = np.zeros((h, w), "float32")
    for i in range(0, h, lado):
        for j in range(0, w, lado):
            a, b, e, f = max(i - folga, 0), min(i + lado + folga, h), max(j - folga, 0), min(j + lado + folga, w)
            with torch.autocast(d["grade"].device.type, dtype=torch.bfloat16):
                p = rede(d["mapa"][None, :, a * PX:b * PX, e * PX:f * PX], d["grade"][None, :, a:b, e:f])
            p = p[0, 0].float().cpu().numpy()
            z[i:i + lado, j:j + lado] = p[i - a:i - a + min(lado, h - i), j - e:j - e + min(lado, w - j)]
    return z[d["i"], d["j"]]

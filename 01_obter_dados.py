"""Etapa 1: baixa os endereços do Censo 2022, a malha de setores e o Censo 2010 por setor, do IBGE, e as ligações de energia, da ANEEL."""
import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor

import requests

import config as c


def baixar(url, destino):
    if not destino.exists():
        destino.parent.mkdir(parents=True, exist_ok=True)
        parcial = destino.with_name(destino.name + ".part")
        for n in range(8):          # o servidor do IBGE às vezes cai; continua de onde parou
            feito = parcial.stat().st_size if parcial.exists() else 0
            try:
                with requests.get(url, stream=True, timeout=30,
                                  headers={"Range": f"bytes={feito}-"} if feito else {}) as r:
                    r.raise_for_status()
                    continua = r.status_code == 206
                    total = int(r.headers["Content-Length"]) + (feito if continua else 0)
                    with open(parcial, "ab" if continua else "wb") as f:
                        for bloco in r.iter_content(1 << 20):
                            f.write(bloco)
                if parcial.stat().st_size == total:
                    break
            except requests.RequestException:
                if n == 7:
                    raise
            time.sleep(3 * (n + 1))
        else:
            raise OSError(f"download incompleto: {destino.name}")
        parcial.replace(destino)
    h = hashlib.sha256()
    with open(destino, "rb") as f:
        while bloco := f.read(1 << 20):
            h.update(bloco)
    print(f"{destino.name}: {destino.stat().st_size / 1e6:.1f} MB", flush=True)
    return {"arquivo": destino.name, "url": url, "sha256": h.hexdigest()}


def main():
    tarefas = [(c.URL_CNEFE + f"{cod}_{nome}.zip", c.CNEFE / f"{cod}_{nome}.zip")
               for cod, nome in c.TODAS.items()]
    tarefas.append((c.URL_MALHA, c.MALHA))
    for nome in ("SP_Capital_20260615.zip", "SP_Exceto_Capital_20260615.zip",
                 "Documentacao_Agregado_dos_Setores_2010_20231030.zip"):
        tarefas.append((c.URL_CENSO10 + nome, c.CENSO10 / nome))
    tarefas.append((c.URL_MALHA10, c.CENSO10 / "sp_setores_censitarios.zip"))
    lista = requests.get(c.URL_CNEFE10, timeout=60).text
    for nome in sorted(set(re.findall(r'href="(\d{11}\.zip)"', lista))):
        if int(nome[:7]) in c.TODAS:
            tarefas.append((c.URL_CNEFE10 + nome, c.CNEFE10 / nome))
    tarefas += [(c.URL_BDGD.format(item), c.BDGD / f"{nome}_2022.zip") for nome, item in c.DISTRIBUIDORAS.items()]
    tarefas += [(c.URL_BDGD.format(item), c.BDGD / f"{nome}_{ano}.zip") for ano, itens in c.BDGD_DEPOIS.items()
                for nome, item in itens.items() if not (c.LIGACOES_ANO / f"{nome}_{ano}.parquet").exists()]
    with ThreadPoolExecutor(6) as ex:
        itens = list(ex.map(lambda t: baixar(*t), tarefas))
    c.RELATORIOS.mkdir(exist_ok=True)
    (c.RELATORIOS / "fontes.json").write_text(
        json.dumps(itens, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()

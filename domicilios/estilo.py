"""Identidade visual do app: folha de carta topográfica, com quadrícula e a mancha real de domicílios."""
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import streamlit as st

RAIZ = Path(__file__).resolve().parents[1]
TINTA, VERDE, TELHA, CINZA = "#0c3233", "#00897b", "#c8541b", "#8a8f8d"
# quantidade: do claro ao escuro; diferença: telha e verde, com cinza no meio
FAIXAS_QTD = [(1, "#c5e3dc"), (5, "#93cbc1"), (20, "#56aca3"), (50, "#178781"), (100, "#0d5f5e"), (200, "#0c3233")]
FAIXAS_DIF = [(-1e9, "#8f3508"), (-50, "#c8541b"), (-10, "#eba888"), (-3, "#d9dcda"), (3, "#93cbc1"), (10, "#178781"), (50, "#0c4546")]


@st.cache_data
def mancha(municipio=3549904):
    """Domicílios do Censo 2022 em quadrados de 400 m, como imagem SVG para o cabeçalho."""
    d = pd.read_parquet(RAIZ / "modelos" / "celulas.parquet", columns=["municipio", "ix", "iy", "domicilios"])
    d = d[(d.municipio == municipio) & (d.domicilios > 0)]
    d = d.groupby([d.ix // 2, d.iy // 2]).domicilios.sum().reset_index()
    d = d[d.iy < d.iy.min() + 72]
    x, y = d.ix - d.ix.min(), d.iy.max() - d.iy
    faixa = pd.cut(d.domicilios, [0, 20, 100, 300, 1e9], labels=False)
    partes = []
    for i, cor in enumerate(("#2f6d6a", "#4f9c94", "#8fcfc3", "#f0a37c")):
        caminho = "".join(f"M{a} {b}h.86v.86h-.86z" for a, b in zip(x[faixa == i], y[faixa == i]))
        partes.append(f'<path fill="{cor}" d="{caminho}"/>')
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {x.max() + 1} {y.max() + 1}">{"".join(partes)}</svg>'
    return "data:image/svg+xml," + quote(svg)


def aplicar():
    st.html(f"""<style>
[data-testid="stMainBlockContainer"] {{max-width: 1360px; padding-top: 4.6rem; padding-bottom: 3rem}}
[data-testid="stHeader"] {{background: #fff; border-bottom: 3px solid {TINTA}}}
.folha {{position: relative; overflow: hidden; background-color: {TINTA}; color: #fff; padding: 30px 34px 34px;
  background-image: linear-gradient(#ffffff17 1px, transparent 1px), linear-gradient(90deg, #ffffff17 1px, transparent 1px);
  background-size: 56px 56px; background-position: 33px 27px}}
.folha::after {{content: ""; position: absolute; right: 34px; top: 0; bottom: 0; width: 36%;
  background: url("{mancha()}") right 62% / 100% auto no-repeat}}
.folha.baixa {{padding: 18px 34px 20px}}
.folha > div {{position: relative; z-index: 1; max-width: 60%}}
.folha .rotulo {{font-size: .95rem; color: #a9d8cf; margin: 0 0 6px}}
.folha h1 {{color: #fff; padding: 0; margin: 0; font-size: clamp(1.8rem, 3.6vw, 3rem); font-weight: 600; line-height: 1.08}}
.folha.baixa h1 {{font-size: clamp(1.5rem, 2.6vw, 2.1rem)}}
.folha .texto {{font-size: 1.06rem; line-height: 1.5; margin: 12px 0 0; color: #e2efec}}
.regua {{text-align: right; font-size: .78rem; color: #46605d; border: 1px solid {TINTA}; border-top: 0;
  padding: 3px 10px; font-variant-numeric: tabular-nums; margin-bottom: 10px}}
[data-testid="stMetric"] {{border-left: 3px solid {VERDE}; padding: 2px 0 2px 12px}}
[data-testid="stMetricValue"] {{font-variant-numeric: tabular-nums; font-weight: 600}}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-ficha) {{flex-wrap: wrap}}
[data-testid="stColumn"]:has(.st-key-ficha) {{flex: 1 1 15rem; min-width: min(100%, 15rem)}}
[data-testid="stColumn"]:has(.st-key-carta) {{flex: 3 1 23rem; min-width: min(100%, 23rem)}}
.st-key-ficha {{background: #e9f1ef; border: 1px solid {TINTA}; padding: 18px 18px 20px}}
.st-key-carta {{border: 1px solid {TINTA}; padding: 8px}}
.st-key-indice {{position: sticky; top: 5rem; border-left: 3px solid {TELHA}; padding-left: 16px}}
.st-key-indice p {{font-size: .95rem; line-height: 1.35; margin-bottom: 8px}}
.st-key-indice a {{text-decoration: none; color: #17302f}}
.st-key-indice a:hover {{text-decoration: underline}}
[data-testid="stTable"] table {{border-top: 2px solid {TINTA}; border-bottom: 2px solid {TINTA}; font-variant-numeric: tabular-nums}}
[data-testid="stTable"] thead th {{color: {TINTA} !important; font-weight: 600; border-bottom: 1px solid {TINTA} !important}}
[data-testid="stTable"] th, [data-testid="stTable"] td {{border-left: 0 !important; border-right: 0 !important}}
.folha h1 {{text-wrap: balance; overflow-wrap: anywhere}}
.legenda {{display: flex; flex-wrap: wrap; gap: 6px 14px}}
.legenda span {{white-space: nowrap; font-size: .92rem}}
.legenda i {{display: inline-block; width: 14px; height: 14px; margin-right: 5px; vertical-align: -2px}}
.pista {{border-top: 4px solid var(--c); padding-top: 12px}}
.pista b {{font-size: 1.15rem}} .pista p {{margin: 6px 0 0; line-height: 1.5}}
@media (max-width: 760px) {{
  .legenda {{display: grid; grid-template-columns: repeat(auto-fit, minmax(7rem, 1fr))}}
  .folha .texto {{font-size: 1rem; line-height: 1.4; margin-top: 8px}}
  [data-testid="stColumn"]:has(.st-key-indice) {{order: -1}}
  .st-key-indice {{position: static}}
  .folha, .folha.baixa {{padding: 20px 18px}} .folha > div {{max-width: 100%}} .folha::after {{opacity: .22; right: 0; width: 80%}}
}}
[data-testid="stTabs"] [role="tablist"] {{flex-wrap: wrap; row-gap: .25rem}}
[data-testid="stTabs"] [role="tab"] {{min-height: 2.5rem}}
@media (min-width: 769px) {{
  [data-testid="stSidebar"] {{transition: none !important}}
  [data-testid="stMainBlockContainer"] {{padding-inline: clamp(1.5rem, 3vw, 3rem)}}
  [data-testid="stLayoutWrapper"]:has(> .st-key-atalhos), [data-testid="stLayoutWrapper"]:has(> .st-key-capitulos) {{display: none}}
}}
@media (max-width: 768px) {{
  .st-key-atalhos {{display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .25rem;
    border-bottom: 1px solid var(--st-border-color, #b9c5c6); padding-bottom: .5rem}}
  .st-key-atalhos > div {{width: 100%}}
  .st-key-atalhos p {{white-space: normal; overflow-wrap: anywhere}}
  .st-key-atalhos a {{min-height: 2.5rem}}
}}
/* tela estreita: filtros antes do mapa e números em duas colunas */
@media (max-width: 980px) {{
  [data-testid="stColumn"]:has(.st-key-ficha) {{order: -1}}
  .st-key-ficha {{display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem}}
  .st-key-ficha > :nth-child(-n+3) {{grid-column: 1 / -1}}
  .st-key-ficha [data-testid="stMetricValue"] {{font-size: 1.6rem}}
  .st-key-ficha [data-testid="stMetricLabel"] * {{white-space: normal; overflow: visible}}
}}
[data-testid="stSidebarNav"] a[aria-current="page"] {{font-weight: 600; box-shadow: inset 3px 0 var(--st-primary-color)}}
</style>""")


def cabecalho(titulo, texto="", rotulo="", baixa=False):
    """Faixa do topo, com a legenda da imagem de fundo."""
    r = f'<p class="rotulo">{rotulo}</p>' if rotulo else ""
    t = f'<p class="texto">{texto}</p>' if texto else ""
    st.html(f'<div class="folha{" baixa" if baixa else ""}"><div>{r}<h1>{titulo}</h1>{t}</div></div>'
            '<div class="regua"><span>Ao fundo: São José dos Campos, domicílios do Censo 2022 em quadrados de 400&nbsp;m</span></div>')


def legenda(faixas, rotulos):
    st.html('<div class="legenda">' + "".join(f'<span><i style="background:{h}"></i>{r}</span>' for (_, h), r in zip(faixas, rotulos)) + "</div>")

"""App do piloto: domicílios estimados por satélite, evolução anual e conferência com o Censo 2022.

Rodar:  streamlit run app.py
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import pydeck as pdk
import streamlit as st

RAIZ = Path(__file__).parent
NOMES = {
    3549904: "São José dos Campos", 3554102: "Taubaté", 3508504: "Caçapava",
    3538006: "Pindamonhangaba", 3510500: "Caraguatatuba", 3507605: "Bragança Paulista",
    3513009: "Cotia", 3519709: "Ibiúna", 3516200: "Franca", 3542602: "Registro",
}
# OpenFreeMap: uso comercial permitido, sem chave. O provedor "carto" do pydeck só escolhe o leitor MapLibre.
FUNDO = "https://tiles.openfreemap.org/styles/positron"
AZUL, LARANJA, CINZA = "#257de0", "#f47230", "#8a8a8a"
# cores do mapa: azul para quantidade; laranja e azul com cinza no meio para diferença
FAIXAS_QTD = [(1, "#cce3fd"), (5, "#9dc8f7"), (20, "#6aabf1"), (50, "#338ced"), (100, "#1b64be"), (200, "#0e3d7e")]
FAIXAS_DIF = [(-1e9, "#c2500f"), (-50, "#f47230"), (-10, "#f9b795"), (-3, "#d9d9d9"),
              (3, "#9dc8f7"), (10, "#338ced"), (50, "#0f4a96")]

st.set_page_config(page_title="Domicílios por satélite", page_icon="🛰️", layout="wide")


@st.cache_data
def carregar():
    t = pd.read_parquet(RAIZ / "modelos" / "celulas.parquet")
    return t, *(json.loads((RAIZ / "relatorios" / f"{n}.json").read_text(encoding="utf-8"))
                   for n in ("avaliacao", "avaliacao_v3", "evolucao"))


def num(v: float) -> str:
    return f"{v:,.0f}".replace(",", ".")


def num1(v: float) -> str:
    return f"{v:.1f}".replace(".", ",")


def pct(v: float, sinal=False) -> str:
    v = round(100 * v, 1) or 0.0        # evita "-0,0%"
    return f"{v:{'+' if sinal and v else ''}.1f}%".replace(".", ",")


def cor(valores: pd.Series, faixas) -> list[list[int]]:
    i = pd.cut(valores, [f[0] for f in faixas] + [1e9], right=False, labels=False).fillna(0).astype(int)
    rgb = [[int(h[k:k + 2], 16) for k in (1, 3, 5)] + [190] for _, h in faixas]
    return [rgb[k] for k in i]


def legenda(faixas, rotulos):
    st.markdown(" ".join(
        f"<span style='white-space:nowrap;margin-right:14px'><span style='display:inline-block;width:12px;height:12px;"
        f"background:{h};border-radius:3px;vertical-align:-1px;margin-right:5px'></span>{r}</span>"
        for (_, h), r in zip(faixas, rotulos)), unsafe_allow_html=True)


def grafico(altura):
    f = go.Figure()
    f.update_layout(height=altura, margin=dict(l=0, r=10, t=30, b=0), separators=",.",
                    legend=dict(orientation="h", y=1.08, x=0))
    return f


if not (RAIZ / "modelos" / "celulas.parquet").exists():
    st.error("Dados não encontrados em modelos/celulas.parquet. Rode as etapas 1 a 4 descritas no README.")
    st.stop()
dados, rel, antes, evo = carregar()
anos = sorted(int(k[1:]) for k in dados.columns if k[0] == "p" and k[1:].isdigit())

st.title("Contagem de domicílios por satélite e ligações de energia")
st.caption("Piloto com dados públicos: mapas de construções do Google (Sentinel-2), ligações de energia da ANEEL e Censos do IBGE. "
           "O erro mostrado é o do modelo que estima cada cidade sem ver o Censo 2022 dela.")

a, b, d = st.columns([2, 2, 3])
cidade = a.selectbox("Cidade", list(NOMES), format_func=NOMES.get)
zona = b.segmented_control("Área", ["Toda", "Urbana", "Rural"], default="Toda") or "Toda"
if len(anos) > 1:
    ini, fim = d.select_slider("Período", anos, value=(2018 if 2018 in anos else anos[0], anos[-1]))
else:
    ini = fim = anos[0]
t = dados[dados.municipio == cidade]
if zona != "Toda":
    t = t[t.situacao == zona]
t = t.assign(estimado=t[f"p{fim}"], variacao=t[f"p{fim}"] - t[f"p{ini}"], diferenca=t.estimativa_2022 - t.domicilios)

est22, censo = t.estimativa_2022.sum(), t.domicilios.sum()
k = st.columns(4)
k[0].metric(f"Domicílios em {fim}", num(t.estimado.sum()),
            help="Contagem real do Censo 2022 mais a mudança estimada desde então (ou menos, para trás).")
k[1].metric(f"Variação estimada {ini} a {fim}", num(t.variacao.sum()) if ini != fim else "-",
            pct(t.variacao.sum() / t[f"p{ini}"].sum(), True) if ini != fim else None)
k[2].metric("Domicílios no Censo 2022", num(censo))
k[3].metric("Erro do modelo em 2022", pct(est22 / censo - 1, True),
            help="Total estimado sem usar o Censo 2022 da cidade, comparado com o Censo.")

mapa, evolucao, qualidade = st.tabs(["Mapa", "Evolução", "Qualidade da estimativa"])

with mapa:
    opcoes = {"Quantidade": "estimado", "Variação no período": "variacao", "Erro do modelo em 2022": "diferenca"}
    modo = st.segmented_control("Mostrar", list(opcoes), default="Quantidade") or "Quantidade"
    col = opcoes[modo]
    if col == "estimado":
        v, faixas = t[t.estimado >= 1], FAIXAS_QTD
        rotulos = ["1 a 4", "5 a 19", "20 a 49", "50 a 99", "100 a 199", "200 ou mais"]
    else:
        v, faixas = t[t[col].abs() >= 3], FAIXAS_DIF
        rotulos = ["-50 ou menos", "-50 a -10", "-10 a -3", "-3 a 3", "3 a 10", "10 a 50", "50 ou mais"]
    legenda(faixas, rotulos)
    v = v.assign(cor=cor(v[col], faixas), poligono=[
        [[r.lon0, r.lat0], [r.lon1, r.lat1], [r.lon2, r.lat2], [r.lon3, r.lat3]] for r in v.itertuples()])
    for c_ in ("estimado", "variacao", "diferenca", "domicilios"):
        v[f"{c_}_txt"] = v[c_].map(num)
    if v.empty:
        st.info("Nenhuma célula para mostrar com estes filtros.")
    else:
        st.pydeck_chart(pdk.Deck(
            map_provider="carto", map_style=FUNDO,
            initial_view_state=pdk.data_utils.compute_view(t[["lon0", "lat0"]].rename(columns={"lon0": "lng", "lat0": "lat"}), 0.8),
            layers=[pdk.Layer("PolygonLayer", v[["poligono", "cor", "situacao", "estimado_txt", "variacao_txt", "domicilios_txt"]],
                              get_polygon="poligono", get_fill_color="cor", stroked=False, pickable=True, auto_highlight=True)],
            tooltip={"text": f"Domicílios em {fim}: {{estimado_txt}}\nVariação {ini} a {fim}: {{variacao_txt}}\n"
                             "Censo 2022: {domicilios_txt}\nÁrea: {situacao}"}), height=560)
    st.caption("Cada quadrado tem 200 m de lado. O erro por quadrado é alto; use o mapa para achar regiões, não endereços.")
    saida = t[["situacao", "lat0", "lon0", *[f"p{x}" for x in anos], "domicilios", "estimativa_2022"]].rename(
        columns={"lat0": "latitude_sul", "lon0": "longitude_oeste", "domicilios": "censo_2022",
                 "estimativa_2022": "modelo_2022_sem_censo",
                 **{f"p{x}": f"domicilios_{x}" for x in anos}})
    st.download_button("Baixar as células em CSV", saida.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                       f"domicilios_{cidade}.csv", "text/csv")

with evolucao:
    serie = t[[f"p{x}" for x in anos]].sum()
    f = grafico(360)
    f.add_scatter(x=anos, y=serie, mode="lines+markers", name="Censo mais mudança estimada", line=dict(color=AZUL, width=2), marker=dict(size=8),
                  hovertemplate="%{x}: %{y:,.0f}<extra>Domicílios</extra>")
    f.add_scatter(x=[2022], y=[censo], mode="markers", name="Censo 2022", marker=dict(color=LARANJA, size=12, symbol="diamond"),
                  hovertemplate="%{x}: %{y:,.0f}<extra>Censo</extra>")
    f.update_yaxes(rangemode="tozero", title="Domicílios", tickformat=",.0f")
    f.update_xaxes(dtick=1)
    st.plotly_chart(f, width="stretch")
    if evo["series"][NOMES[cidade]]["metodo"] == "datas":
        st.info("A série parte da contagem real do Censo 2022. A mudança vem da data de cada ligação de energia, conferida com o "
                f"crescimento real de 2010 a 2022 em {len(evo['cidades'])} cidades: a diferença média foi de "
                f"{num1(evo['erro_medio_pontos'])} pontos percentuais em 12 anos. Não há Censo para conferir os anos depois de 2022.")
    else:
        st.warning("A série parte da contagem real do Censo 2022, mas nesta cidade a mudança é aproximada: a distribuidora refaz a data da "
                   "ligação quando troca o titular. Até 2022 ela vem do satélite e, depois, do total de ligações com consumo.")
    st.dataframe(pd.DataFrame({"Ano": anos, "Domicílios": [num(x) for x in serie]}), hide_index=True)

with qualidade:
    g = rel["todas"]
    q = st.columns(4)
    q[0].metric("Erro no total das 10 cidades", pct(g["celula_200m"]["erro_total"], True))
    q[1].metric("Erro típico em 1 km²", pct(g["quadrado_1km"]["wape"]), help="Soma dos erros absolutos dividida pelo total de domicílios.")
    q[2].metric("Erro típico em 200 m", pct(g["celula_200m"]["wape"]))
    q[3].metric("Erro típico em 1 km², rural", pct(g["rural"]["wape_1km"]))
    st.subheader("Erro no total de cada cidade em 2022")
    linhas = [(n, r["celula_200m"]["erro_total"], antes["cidades"][n]["celula_200m"]["erro_total"],
               r["quadrado_1km"]["wape"], r["celula_200m"]["real"], r["celula_200m"]["previsto"]) for n, r in rel["cidades"].items()]
    q = pd.DataFrame(linhas, columns=["Cidade", "modelo", "antes", "km", "real", "previsto"]).sort_values("modelo", key=abs, ascending=False)
    f = grafico(420)
    f.add_bar(y=q.Cidade, x=q.modelo, orientation="h", name="Versão atual", marker_color=AZUL,
              hovertemplate="%{y}: %{x:+.1%}<extra>Versão atual</extra>")
    f.add_bar(y=q.Cidade, x=q.antes, orientation="h", name="Só satélite", marker_color=CINZA,
              hovertemplate="%{y}: %{x:+.1%}<extra>Só satélite</extra>")
    f.update_layout(barmode="group", bargap=.35)
    f.update_xaxes(tickformat="+.0%", zeroline=True)
    st.plotly_chart(f, width="stretch")
    st.subheader("Onde o modelo erra")
    st.write("Bairros de prédios ainda são subestimados, mas bem menos do que só com satélite.")
    st.dataframe(pd.DataFrame([{"Tipo de célula": n, "Censo 2022": num(r["real"]), "Estimado": num(r["previsto"]),
                                "Erro só com satélite": pct(antes["verticalizacao"][n]["erro_total"], True),
                                "Erro atual": pct(r["erro_total"], True)} for n, r in rel["verticalizacao"].items()]), hide_index=True)
    st.subheader("Prova em cidades nunca usadas")
    st.write("Seis cidades ficaram fora do treino da avaliação e de todas as escolhas do modelo. É a melhor medida do que esperar em uma cidade nova.")
    p = rel["prova"]
    q1 = st.columns(4)
    q1[0].metric("Erro no total das 6 cidades", pct(p["todas"]["celula_200m"]["erro_total"], True))
    q1[1].metric("Erro típico em 1 km² na prova", pct(p["todas"]["quadrado_1km"]["wape"]))
    st.dataframe(pd.DataFrame([{"Cidade": n, "Censo 2022": num(r["celula_200m"]["real"]), "Estimado": num(r["celula_200m"]["previsto"]),
                                "Erro no total": pct(r["celula_200m"]["erro_total"], True),
                                "Erro típico em 1 km²": pct(r["quadrado_1km"]["wape"])} for n, r in p["cidades"].items()]), hide_index=True)
    st.subheader("De onde vem cada ganho")
    st.dataframe(pd.DataFrame([{"Modelo": n, "Erro típico em 1 km², 10 cidades": pct(rel[k]["quadrado_1km"]["wape"]),
                                "Erro típico em 1 km², prova": pct(p[k]["quadrado_1km"]["wape"])} for n, k in (
        ("Só satélite", "so_satelite"), ("Só somar as ligações de energia", "so_ligacoes"), ("Modelos de árvores", "so_arvores"),
        ("Rede neural", "so_rede"), ("Média dos dois, versão final", "todas"))]), hide_index=True)
    with st.expander("Tabela por cidade"):
        st.dataframe(pd.DataFrame({"Cidade": q.Cidade, "Censo 2022": q.real.map(num), "Estimado": q.previsto.map(num),
                                   "Erro só com satélite": [pct(antes["cidades"][n]["celula_200m"]["erro_total"], True) for n in q.Cidade],
                                   "Erro atual": q.modelo.map(lambda x: pct(x, True)), "Erro típico em 1 km²": q.km.map(pct)}), hide_index=True)
    st.caption("As medidas usam só células inteiras dentro do município, por isso os totais diferem um pouco dos cartões do topo.")

"""Painel: domicílios por célula, evolução anual e conferência com o Censo 2022."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import pydeck as pdk
import streamlit as st

from domicilios.estilo import CINZA, FAIXAS_DIF, FAIXAS_QTD, TELHA, VERDE, cabecalho, legenda

RAIZ = Path(__file__).parents[1]
NOMES = {
    3549904: "São José dos Campos", 3554102: "Taubaté", 3508504: "Caçapava",
    3538006: "Pindamonhangaba", 3510500: "Caraguatatuba", 3507605: "Bragança Paulista",
    3513009: "Cotia", 3519709: "Ibiúna", 3516200: "Franca", 3542602: "Registro",
}
# OpenFreeMap: uso comercial permitido, sem chave. O provedor "carto" do pydeck só escolhe o leitor MapLibre.
FUNDO = "https://tiles.openfreemap.org/styles/positron"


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


def grafico(altura):
    f = go.Figure()
    f.update_layout(height=altura, margin=dict(l=0, r=10, t=30, b=0), separators=",.", font=dict(family="Barlow, sans-serif", size=14),
                    legend=dict(orientation="h", y=1.08, x=0))
    return f


if not (RAIZ / "modelos" / "celulas.parquet").exists():
    st.error("Dados não encontrados em modelos/celulas.parquet. Execute as etapas descritas no README.")
    st.stop()
dados, rel, antes, evo = carregar()
anos = sorted(int(k[1:]) for k in dados.columns if k[0] == "p" and k[1:].isdigit())

cabecalho("Quantos domicílios há em cada parte da cidade",
          "Estimativa em quadrados de 200 m, com imagens de satélite, ligações de energia e Censos. Dez cidades paulistas, de 2016 a 2025.", baixa=True)

# a ficha ao lado do mapa reúne os filtros e os números da área escolhida
carta, lado = st.columns([2.5, 1], gap="medium")
ficha = lado.container(key="ficha")
cidade = ficha.selectbox("Cidade", list(NOMES), format_func=NOMES.get)
zona = ficha.segmented_control("Área", ["Toda", "Urbana", "Rural"], default="Toda") or "Toda"
ini, fim = ficha.select_slider("Período", anos, value=(2018 if 2018 in anos else anos[0], anos[-1]))
t = dados[dados.municipio == cidade]
if zona != "Toda":
    t = t[t.situacao == zona]
t = t.assign(estimado=t[f"p{fim}"], variacao=t[f"p{fim}"] - t[f"p{ini}"], diferenca=t.estimativa_2022 - t.domicilios)

est22, censo = t.estimativa_2022.sum(), t.domicilios.sum()
ficha.metric(f"Domicílios em {fim}", num(t.estimado.sum()),
            help="Contagem real do Censo 2022, ajustada pela mudança estimada até o ano escolhido.")
ficha.metric(f"Variação estimada {ini} a {fim}", num(t.variacao.sum()) if ini != fim else "-",
            pct(t.variacao.sum() / t[f"p{ini}"].sum(), True) if ini != fim else None)
ficha.metric("Domicílios no Censo 2022", num(censo))
ficha.metric("Erro do modelo em 2022", pct(est22 / censo - 1, True),
            help="Total estimado sem usar o Censo 2022 da cidade, comparado com o Censo.")

lado.page_link("paginas/como_funciona.py", label="Veja como funciona", icon=":material/help:")

with carta.container(key="carta"):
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
                             "Censo 2022: {domicilios_txt}\nÁrea: {situacao}"}), height=600)
    st.caption("Cada quadrado tem 200 m de lado. O erro por quadrado é alto; use o mapa para achar regiões, não endereços.")
    saida = t[["situacao", "lat0", "lon0", *[f"p{x}" for x in anos], "domicilios", "estimativa_2022"]].rename(
        columns={"lat0": "latitude_sul", "lon0": "longitude_oeste", "domicilios": "censo_2022",
                 "estimativa_2022": "modelo_2022_sem_censo",
                 **{f"p{x}": f"domicilios_{x}" for x in anos}})
    st.download_button("Baixar as células em CSV", saida.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                       f"domicilios_{cidade}.csv", "text/csv")

evolucao, comparacao, qualidade = st.tabs(["Evolução", "Comparar cidades", "Qualidade da estimativa"])

with evolucao:
    serie = t[[f"p{x}" for x in anos]].sum()
    f = grafico(360)
    f.add_scatter(x=anos, y=serie, mode="lines+markers", name="Censo mais mudança estimada", line=dict(color=VERDE, width=2), marker=dict(size=8),
                  hovertemplate="%{x}: %{y:,.0f}<extra>Domicílios</extra>")
    f.add_scatter(x=[2022], y=[censo], mode="markers", name="Censo 2022", marker=dict(color=TELHA, size=12, symbol="diamond"),
                  hovertemplate="%{x}: %{y:,.0f}<extra>Censo</extra>")
    f.update_yaxes(rangemode="tozero", title="Domicílios", tickformat=",.0f")
    f.update_xaxes(dtick=1)
    st.plotly_chart(f, width="stretch")
    if evo["series"][NOMES[cidade]]["metodo"] == "datas":
        st.info("A série parte da contagem real do Censo 2022. A mudança vem da data de cada ligação de energia, conferida com o "
                f"crescimento real de 2010 a 2022 em {len(evo['cidades'])} cidades: a diferença média foi de "
                f"{num1(evo['erro_medio_pontos'])} pontos percentuais em 12 anos. Não há Censo para conferir os anos depois de 2022.")
    else:
        st.warning("A série parte da contagem real do Censo 2022, mas nesta cidade a mudança é aproximada: a distribuidora atualiza a data da "
                   "ligação quando o titular muda. Até 2022, a mudança vem do satélite e, depois, do total de ligações com consumo.")
    st.dataframe(pd.DataFrame({"Ano": anos, "Domicílios": [num(x) for x in serie]}), hide_index=True)

with comparacao:
    st.write(f"Todas as cidades do aplicativo, com a área toda, de {ini} a {fim}.")
    g = dados.groupby("municipio")[[f"p{x}" for x in anos] + ["domicilios", "estimativa_2022"]].sum()
    g["cresce"] = g[f"p{fim}"] / g[f"p{ini}"] - 1
    g = g.sort_values("cresce")
    f = grafico(400)
    f.add_bar(y=[NOMES[x] for x in g.index], x=g.cresce, orientation="h", marker_color=VERDE, hovertemplate="%{y}: %{x:+.1%}<extra></extra>")
    f.update_layout(margin=dict(t=10), bargap=.35)
    f.update_xaxes(tickformat="+.0%", title=f"Variação estimada de domicílios, {ini} a {fim}")
    st.plotly_chart(f, width="stretch")
    g = g.iloc[::-1]
    st.dataframe(pd.DataFrame({
        "Cidade": [NOMES[x] for x in g.index], f"Domicílios em {ini}": g[f"p{ini}"].map(num), "Censo 2022": g.domicilios.map(num),
        f"Domicílios em {fim}": g[f"p{fim}"].map(num), "Variação estimada": g.cresce.map(lambda x: pct(x, True)),
        "Erro do modelo em 2022": (g.estimativa_2022 / g.domicilios - 1).map(lambda x: pct(x, True)),
        "Origem da mudança": ["Datas das ligações" if evo["series"][NOMES[x]]["metodo"] == "datas" else "Aproximada" for x in g.index]}), hide_index=True)
    st.caption("Só 2022 é contagem. A variação aproximada é menos confiável; veja a página Método.")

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
    f.add_bar(y=q.Cidade, x=q.modelo, orientation="h", name="Versão atual", marker_color=VERDE,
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
    st.write("Seis cidades ficaram fora do treinamento usado na avaliação e de todas as escolhas do modelo. É a melhor medida do que esperar em uma cidade nova.")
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
    st.caption("As medidas usam só células inteiras dentro do município; por isso, os totais diferem um pouco dos números ao lado do mapa.")

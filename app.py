"""App do piloto de contagem de domicílios.

Rodar:  streamlit run app.py
"""
import streamlit as st

from domicilios.estilo import aplicar

st.set_page_config(page_title="Contagem de domicílios", page_icon=":material/map:", layout="wide")
aplicar()
st.logo("paginas/marca.svg", size="large", icon_image="paginas/marca-icone.svg")


def pagina(arquivo, titulo, icone, **k):
    return st.Page(f"paginas/{arquivo}.py", title=titulo, icon=f":material/{icone}:", **k)


grupos = {
    "": [pagina("painel", "Mapa", "map", default=True), pagina("como_funciona", "Como funciona", "help")],
    "Estudo técnico": [
        pagina("problema", "1 Introdução", "flag"), pagina("dados", "2 Dados e fontes", "database"),
        pagina("preparacao", "3 Preparação dos dados", "grid_on"), pagina("metodo", "4 Método", "account_tree"),
        pagina("validacao", "5 Validação", "fact_check"), pagina("resultados", "6 Resultados", "bar_chart"),
        pagina("limitacoes", "7 Limitações", "warning"), pagina("reproduzir", "8 Como reproduzir", "terminal")],
    "Relatório": [pagina("relatorio", "PDF e referências", "description")],
}
pagina_atual = st.navigation(grupos, position="sidebar", expanded=True)
no_estudo = pagina_atual in grupos["Estudo técnico"]
with st.container(key="atalhos_estudo" if no_estudo else "atalhos", horizontal=True, gap="small"):
    st.page_link(grupos[""][0], label="Mapa", width="stretch")
    st.page_link(grupos[""][1], label="Como funciona", width="stretch")
    st.page_link(grupos["Estudo técnico"][0], label="Estudo", width="stretch")
    st.page_link(grupos["Relatório"][0], label="PDF", width="stretch")
if no_estudo:
    with st.container(key="capitulos", horizontal=True, gap="small"):
        for capitulo in grupos["Estudo técnico"]:
            if capitulo == pagina_atual:
                st.container(key="capitulo_atual", width="content").page_link(capitulo, width="content")
            else:
                st.page_link(capitulo, width="content")
pagina_atual.run()

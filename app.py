"""App do piloto de contagem de domicílios.

Rodar:  streamlit run app.py
"""
import streamlit as st

from domicilios.estilo import aplicar

st.set_page_config(page_title="Contagem de domicílios", page_icon=":material/map:", layout="wide")
aplicar()


def pagina(arquivo, titulo, icone, **k):
    return st.Page(f"paginas/{arquivo}.py", title=titulo, icon=f":material/{icone}:", **k)


st.navigation({
    "": [pagina("painel", "Mapa", "map", default=True), pagina("como_funciona", "Como funciona", "help")],
    "Estudo técnico": [
        pagina("problema", "1 Introdução", "flag"), pagina("dados", "2 Dados e fontes", "database"),
        pagina("preparacao", "3 Preparação dos dados", "grid_on"), pagina("metodo", "4 Método", "account_tree"),
        pagina("validacao", "5 Validação", "fact_check"), pagina("resultados", "6 Resultados", "bar_chart"),
        pagina("limitacoes", "7 Limitações", "warning"), pagina("reproduzir", "8 Como reproduzir", "terminal")],
    "Relatório": [pagina("relatorio", "Relatório em PDF e referências", "description")],
}, position="top").run()

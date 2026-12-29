"""Mostra no Streamlit as seções da documentação."""
import streamlit as st

from domicilios import conteudo as k
from domicilios.estilo import cabecalho

PAGINAS = [("problema", "Introdução"), ("dados", "Dados e fontes"), ("preparacao", "Preparação dos dados"), ("metodo", "Método"),
           ("validacao", "Validação"), ("resultados", "Resultados"), ("limitacoes", "Limitações"), ("reproduzir", "Como reproduzir"),
           ("relatorio", "Relatório e referências")]


def mostrar(blocos):
    for b in blocos:
        if b[0] == "h":
            st.subheader(f"{b[1]} {b[2]}", anchor=f"s{b[1].replace('.', '-')}")
        elif b[0] == "eq":
            st.latex(f"{b[2]} \\qquad ({b[1]})")
        elif b[0] == "cod":
            st.code(b[1], language="bash")
        elif b[0] == "fig":
            st.markdown(f"**Figura {b[1]} – {b[3]}**")
            st.image(k.RAIZ / "relatorios" / "figuras" / f"{b[2]}.png", width=760)
            st.caption(f"Fonte: {b[4]}")
        elif b[0] in ("tab", "quadro"):
            st.markdown(f"**{k.ROTULO[b[0]]} {b[1]} – {b[2]}**")
            with st.container(key=f"{'numeros' if b[0] == 'tab' else 'texto'}{b[1]}"):
                st.table(b[3].set_index(b[3].columns[0]))
            st.caption(f"Fonte: {b[4]}")
        else:
            st.markdown(k.markdown([b]))


def vizinhas(n):
    """Atalhos para a página anterior e a seguinte, como as folhas vizinhas de uma carta."""
    st.divider()
    a, b = st.columns(2)
    if n > 1:
        a.page_link(f"paginas/{PAGINAS[n - 2][0]}.py", label=f"Anterior: {PAGINAS[n - 2][1]}", icon=":material/arrow_back:")
    if n < len(PAGINAS):
        b.page_link(f"paginas/{PAGINAS[n][0]}.py", label=f"Próxima: {PAGINAS[n][1]}", icon=":material/arrow_forward:")


def secao(n):
    numero, titulo, blocos = k.secoes()[n - 1]
    cabecalho(f"{numero} {titulo}", rotulo="Estudo técnico")
    texto, lado = st.columns([3, 1], gap="large")
    sub = [b for b in blocos if b[0] == "h"]
    if sub:
        with lado.container(key="indice"):
            st.markdown("**Nesta página**\n\n" + "\n\n".join(f"[{b[1]} {b[2]}](#s{b[1].replace('.', '-')})" for b in sub))
    with texto:
        mostrar(blocos)
        vizinhas(n)

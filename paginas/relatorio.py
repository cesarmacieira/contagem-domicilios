"""Página: relatório técnico para baixar, resumo, conclusão e referências."""
import streamlit as st

from domicilios import conteudo as k
from domicilios.estilo import cabecalho
from domicilios.tela import mostrar, vizinhas

cabecalho("Relatório técnico e referências", "Todo o estudo em um documento único, com sumário, listas de tabelas e figuras e referências.", "Estudo técnico")

with st.container(width=900):
    botoes = st.container(horizontal=True)
    botoes.download_button("Baixar o relatório técnico em PDF", (k.RAIZ / "documentos" / "relatorio-tecnico.pdf").read_bytes(),
                       "relatorio-tecnico-contagem-domicilios.pdf", "application/pdf", type="primary", icon=":material/download:")
    botoes.link_button("Ver o código no GitHub", k.CODIGO, icon=":material/code:")
    st.header("Resumo")
    st.write(k.resumo())
    st.markdown(f"**Palavras-chave:** {k.PALAVRAS}")
    numero, titulo, blocos = k.secoes()[8]
    st.header(f"{numero} {titulo}")
    mostrar(blocos)
    st.header("Referências")
    for r in k.REFERENCIAS:
        st.markdown(r)
    st.header("Siglas")
    st.markdown("\n".join(f"- **{a}:** {b}" for a, b in k.SIGLAS))
    vizinhas(9)

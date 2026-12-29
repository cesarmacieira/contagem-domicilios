"""Página: explicação do piloto em linguagem simples."""
import streamlit as st

from domicilios import conteudo as k
from domicilios.estilo import CINZA, TELHA, VERDE, cabecalho

r = k.ler("avaliacao")
prova, total = r["prova"]["todas"], r["prova"]["todas"]["quadrado_1km"]
erro = 100 * total["wape"]

cabecalho("Como funciona", "O aplicativo estima quantos domicílios existem em cada quadrado de 200&nbsp;m. Ele junta três pistas públicas, "
          "aprende com cidades onde a contagem é conhecida e mede o próprio erro em cidades que não usou para aprender.")

with st.container(width=900):
    st.header("As três pistas")
    pistas = (("Construções", "Mapas feitos de imagens de satélite mostram onde há construções, com o tamanho e a altura de cada uma.", VERDE),
              ("Ligações de energia", "O cadastro público das distribuidoras mostra quantas ligações residenciais há em cada poste.", TELHA),
              ("Censo 2010", "A contagem antiga mostra onde já havia casas, prédios e comércio.", CINZA))
    quadro = st.container(key="pistas")
    for nome, texto, cor in pistas:
        quadro.html(f'<div class="pista" style="--c:{cor}"><b>{nome}</b><p>{texto}</p></div>')

    st.header("Passo a passo")
    st.image(k.RAIZ / "relatorios" / "figuras" / "fluxo.png", width=760)
    st.caption("Fonte: elaborado pelo autor (2026).")
    st.markdown("""
1. **Dividir a cidade em quadrados de 200 m.** Todas as informações vão para a mesma grade.
2. **Levar cada ligação até as construções.** O poste fica na rua; a ligação é repartida pelas construções em volta dele.
3. **Fazer uma primeira conta.** Cada ligação residencial vale cerca de um domicílio.
4. **Corrigir a conta.** Dois tipos de modelo aprendem onde a primeira conta erra: um analisa os números de cada quadrado; o outro, o desenho das construções no mapa.
5. **Tirar a média.** Os dois modelos erram de formas diferentes, e a média erra menos.
6. **Conferir com o Censo 2022.** A estimativa de cada cidade é feita sem ver a contagem dela.
""")

    st.header("Quanto o modelo acerta")
    st.write("Seis cidades ficaram guardadas para uma prova final. O modelo não as usou para aprender nem para ser escolhido.")
    q = st.columns(3)
    q[0].metric("Erro no total das seis cidades", k.pct(total["erro_total"], True), height="stretch")
    q[1].metric("Erro típico em 1 km²", k.km(prova), height="stretch")
    q[2].metric("Domicílios na prova", k.num(total["real"]), height="stretch")
    st.info(f"**Como ler o erro típico:** em uma região com 1.000 domicílios por quilômetro quadrado, a diferença típica entre a estimativa e o Censo "
            f"seria de cerca de {round(erro * 10)} domicílios. No total da cidade, erros para mais e para menos se compensam.")

    st.header("O que os números do painel significam")
    st.markdown("""
| No painel | O que é |
|---|---|
| Domicílios no Censo 2022 | Contagem oficial, por endereço |
| Domicílios em outro ano | A contagem de 2022, ajustada pela mudança estimada |
| Erro do modelo em 2022 | Quanto o modelo erra no total da área escolhida, sem ver o Censo dela |
""")

    st.header("Perguntas comuns")
    st.subheader("Se já existe o Censo, para que estimar?")
    st.write("O Censo é feito a cada dez anos ou mais. O modelo mostra o que mudou entre um e outro. O Censo 2022 serve para medir se o modelo é confiável.")
    st.subheader("Posso usar para um endereço ou um quarteirão?")
    st.write("Não. O erro em um único quadrado é alto. Use somas de 1 km² ou maiores, como um bairro.")
    st.subheader("Domicílio é o mesmo que ligação de energia?")
    st.write("Não. Um domicílio vago pode ter a ligação desligada, e um prédio pode ter ligações de áreas comuns. O modelo aprende a corrigir essas diferenças.")
    st.subheader("Os anos de 2023 a 2025 são confiáveis?")
    st.write("São estimativas sem conferência, porque ainda não há outra contagem oficial. O método foi conferido com o crescimento de 2010 a 2022.")
    st.subheader("Onde o modelo erra mais?")
    st.write("Em bairros de prédios, onde conta menos domicílios do que existem, e na área rural. Veja a página Limitações.")

    st.header("Para saber mais")
    st.page_link("paginas/painel.py", label="Abrir o mapa", icon=":material/map:")
    st.page_link("paginas/metodo.py", label="Método, com as equações", icon=":material/account_tree:")
    st.page_link("paginas/resultados.py", label="Resultados completos", icon=":material/bar_chart:")
    st.page_link("paginas/relatorio.py", label="Relatório técnico em PDF", icon=":material/description:")

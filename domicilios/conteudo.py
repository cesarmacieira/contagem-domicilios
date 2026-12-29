"""Texto da documentação. O app, o relatório em PDF e o README usam este mesmo conteúdo, com os números dos relatórios."""
import json
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
TITULO = "Contagem de domicílios por satélite e ligações de energia"
SUBTITULO = "relatório técnico do piloto em municípios do estado de São Paulo"
AUTOR, ANO = "César Macieira", 2026
APP = "https://contagem-domicilios.streamlit.app"
CODIGO = "https://github.com/cesarmacieira/contagem-domicilios"
PROPRIA = "elaborado pelo autor (2026)."


ACENTOS = {"Guaratingueta": "Guaratinguetá", "Itanhaem": "Itanhaém", "Mairipora": "Mairiporã", "Mogi Das Cruzes": "Mogi das Cruzes",
           "Mongagua": "Mongaguá", "Peruibe": "Peruíbe", "Sao Sebastiao": "São Sebastião"}


def ler(nome):
    return json.loads((RAIZ / "relatorios" / f"{nome}.json").read_text(encoding="utf-8"))


def num(v):
    return f"{round(v):,}".replace(",", ".")


def pct(v, sinal=False, casas=1):
    v = round(100 * v, casas) or 0.0
    return f"{v:{'+' if sinal and v else ''}.{casas}f}%".replace(".", ",")


def km(q):
    return pct(q["quadrado_1km"]["wape"])


def resumo():
    r = ler("avaliacao")
    p, a, e = r["prova"], r["todas"], ler("evolucao")
    ic = p["ic95_wape_1km"]
    return (
        "Contar domicílios entre dois Censos é necessário para planejar serviços como água, esgoto e energia. Este relatório descreve um "
        "piloto que estima quantos domicílios existem em cada quadrado de 200 m, com dados públicos: mapas anuais de construções obtidos de "
        "imagens de satélite, ligações de energia elétrica e Censos Demográficos. A estimativa é a média de modelos de árvores de decisão e "
        "de uma rede neural convolucional. O treinamento e a avaliação usaram 43 municípios do estado de São Paulo, com o Censo 2022 como "
        f"referência. Em seis municípios reservados para a prova final, o erro absoluto percentual ponderado foi de {km(p['todas'])} em "
        f"quadrados de 1 km (intervalo de 95%: {pct(ic[0])} a {pct(ic[1])}), e o erro no total foi de {pct(p['todas']['quadrado_1km']['erro_total'], True)}. "
        f"Só com imagens de satélite, o erro em 1 km foi de {km(p['so_satelite'])}. Nos dez municípios do aplicativo, o erro em 1 km foi de "
        f"{km(a)}. A principal limitação está nas áreas com predomínio de apartamentos, em que a estimativa fica cerca de 16% abaixo do Censo. "
        f"A evolução de 2016 a 2025 foi estimada a partir da contagem de 2022; o método foi conferido em {len(e['cidades'])} municípios para o "
        "período de 2010 a 2022, mas não há contagem oficial para conferir os anos posteriores.")


PALAVRAS = "domicílios; sensoriamento remoto; ligações de energia elétrica; Censo Demográfico; aprendizado de máquina."

REFERENCIAS = [
    "AGÊNCIA NACIONAL DE ENERGIA ELÉTRICA (Brasil). **Base de Dados Geográfica da Distribuidora – BDGD**. Brasília, DF: ANEEL, 2025. Disponível em: https://dadosabertos.aneel.gov.br/dataset/base-de-dados-geografica-da-distribuidora-bdgd. Acesso em: 28 dez. 2026.",
    "GOOGLE RESEARCH. **Open Buildings 2.5D Temporal Dataset**. [*S. l.*]: Google, [2024?]. Disponível em: https://sites.research.google/gr/open-buildings/temporal. Acesso em: 28 dez. 2026.",
    "INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA. **Cadastro Nacional de Endereços para Fins Estatísticos**: Censo Demográfico 2010. Rio de Janeiro: IBGE, [2012?]. Disponível em: https://ftp.ibge.gov.br/Censos/Censo_Demografico_2010/Cadastro_Nacional_de_Enderecos_Fins_Estatisticos/. Acesso em: 28 dez. 2026.",
    "INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA. **Cadastro Nacional de Endereços para Fins Estatísticos**: Censo Demográfico 2022. Rio de Janeiro: IBGE, [2024?]a. Disponível em: https://www.ibge.gov.br/estatisticas/sociais/populacao/38734-cadastro-nacional-de-enderecos-para-finsestatisticos.html. Acesso em: 28 dez. 2026.",
    "INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA. **Censo Demográfico 2010**: resultados do universo: agregados por setores censitários. Rio de Janeiro: IBGE, 2011. Disponível em: https://ftp.ibge.gov.br/Censos/Censo_Demografico_2010/Resultados_do_Universo/. Acesso em: 28 dez. 2026.",
    "INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA. **Malha de setores censitários**: Censo Demográfico 2022. Rio de Janeiro: IBGE, [2024?]b. Disponível em: https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/malhas_de_setores_censitarios__divisoes_intramunicipais/censo_2022/. Acesso em: 28 dez. 2026.",
    "KE, Guolin *et al.* LightGBM: a highly efficient gradient boosting decision tree. *In*: ADVANCES IN NEURAL INFORMATION PROCESSING SYSTEMS, 30., 2017, Long Beach. **Proceedings** [...]. [*S. l.*]: Curran Associates, 2017. p. 3146-3154. Disponível em: https://proceedings.neurips.cc/paper/2017/file/6449f44a102fde848669bdd9eb6b76fa-Paper.pdf. Acesso em: 29 dez. 2026.",
    "MENNIS, Jeremy. Generating surface models of population using dasymetric mapping. **The Professional Geographer**, [*s. l.*], v. 55, n. 1, p. 31-42, 2003. DOI: https://doi.org/10.1111/0033-0124.10042.",
    "ROBERTS, David R. *et al.* Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. **Ecography**, [*s. l.*], v. 40, n. 8, p. 913-929, 2017. DOI: https://doi.org/10.1111/ecog.02881.",
    "SIRKO, Wojciech *et al.* High-resolution building and road detection from Sentinel-2. **arXiv**, [*s. l.*], 2023. Disponível em: https://arxiv.org/abs/2310.11622. Acesso em: 29 dez. 2026.",
]

SIGLAS = [("ANEEL", "Agência Nacional de Energia Elétrica"), ("BDGD", "Base de Dados Geográfica da Distribuidora"),
          ("CNEFE", "Cadastro Nacional de Endereços para Fins Estatísticos"), ("IBGE", "Instituto Brasileiro de Geografia e Estatística"),
          ("ODbL", "Open Database License"), ("UTM", "Universal Transversa de Mercator"),
          ("WAPE", "Erro absoluto percentual ponderado (weighted absolute percentage error)")]


def secoes():
    """Lista de seções primárias: (número, título, blocos). Os blocos já têm a numeração final."""
    r, e, dist = ler("avaliacao"), ler("evolucao"), ler("distribuidora_fora")
    v = {n: ler(f"avaliacao_v{n}") for n in (1, 2, 3, 4)}
    p, a = r["prova"], r["todas"]
    dados = ler("dados")
    soma = {k: sum(x[k] for x in dados.values()) for k in ("domicilios_cnefe", "com_coordenada_propria")}

    def medidas(cols):
        linhas = [("Erro no total", lambda q: pct(q["quadrado_1km"]["erro_total"], True)),
                  ("Erro no total, área rural", lambda q: pct(q["rural"]["erro_total"], True)),
                  ("WAPE em quadrados de 1 km", km),
                  ("WAPE em 1 km, área rural", lambda q: pct(q["rural"]["wape_1km"])),
                  ("WAPE em células de 200 m", lambda q: pct(q["celula_200m"]["wape"]))]
        return pd.DataFrame([{"Medida": n, **{k: f(q) for k, q in cols.items()}} for n, f in linhas])

    def cidades(x):
        return pd.DataFrame([{"Município": k, "Censo 2022": num(q["quadrado_1km"]["real"]), "Estimado": num(q["quadrado_1km"]["previsto"]),
                              "Erro no total": pct(q["quadrado_1km"]["erro_total"], True), "WAPE em 1 km": km(q)}
                             for k, q in sorted(x["cidades"].items())])

    vert = pd.DataFrame([{"Tipo de célula": k, "Só satélite": pct(v[3]["verticalizacao"][k]["erro_total"], True),
                          "Modelo final": pct(q["erro_total"], True),
                          "Modelo final, prova": pct(p["verticalizacao"][k]["erro_total"], True)} for k, q in r["verticalizacao"].items()])
    ganho = pd.DataFrame([{"Modelo": n, "10 municípios do aplicativo": km(r[k]), "6 municípios da prova": km(p[k])} for n, k in (
        ("Só satélite", "so_satelite"), ("Soma simples das ligações", "so_ligacoes"), ("Árvores de decisão", "so_arvores"),
        ("Rede neural", "so_rede"), ("Média dos dois, modelo final", "todas"))])
    testes = pd.DataFrame([
        ("Contornos das construções (Open Buildings v3)", "8,04%", "21,72%", "Não: ganho muito pequeno"),
        ("Ligações de energia de 2021 a 2023 juntas", "8,04%", "21,84%", "Não: ganho muito pequeno"),
        ("XGBoost no lugar do LightGBM", "8,10%", "21,36%", "Não: piorou em 1 km"), ("CatBoost no lugar do LightGBM", "8,66%", "22,06%", "Não: piorou"),
        ("LightGBM e XGBoost em média", "8,02%", "21,52%", "Não: ganho muito pequeno"),
        ("Repartição das ligações pelas construções", "7,75%", "21,79%", "Sim"),
        ("Rede neural sem a repartição", "8,32%", "24,80%", "Não"), ("Rede neural com a repartição", "7,82%", "22,96%", "Sim, na média"),
        ("Média das árvores e da rede neural", "7,56%", "22,07%", "Sim: modelo final")],
        columns=["Alternativa", "WAPE em 1 km", "WAPE em 200 m", "Adotada?"])
    fora = pd.DataFrame([{"Distribuidora": k, "Municípios": str(q["cidades"]), "Erro no total": pct(q["modelo"]["quadrado_1km"]["erro_total"], True),
                          "WAPE em 1 km": km(q["modelo"])} for k, q in dist.items()])
    serie = pd.DataFrame([{"Município": k, "2016": num(q["2016"]), "2020": num(q["2020"]), "Censo 2022": num(q["2022"]), "2025": num(q["2025"]),
                           "Variação 2022-2025": pct(q["2025"] / q["2022"] - 1, True), "Origem da mudança": "Datas" if q["metodo"] == "datas" else "Aproximada"}
                          for k, q in sorted(e["series"].items())])

    def nomes(metodo):
        *inicio, fim = sorted(k for k, q in e["series"].items() if q["metodo"] == metodo)
        return f"{', '.join(inicio)} e {fim}"
    ibge = "elaborado pelo autor (2026), com dados do IBGE ([2024?]a)."
    aneel = "elaborado pelo autor (2026), com dados do IBGE ([2024?]a) e da ANEEL (2025)."

    s = [
        ("Introdução", [
            ("h", "Problema"),
            ("p", "O Censo Demográfico conta os domicílios do país, mas só a cada dez anos ou mais. Entre um Censo e outro, bairros surgem, crescem e se verticalizam. Prefeituras e empresas de saneamento e de energia precisam saber onde estão os domicílios para dimensionar redes, planejar a expansão e encontrar áreas sem atendimento."),
            ("p", "O piloto responde a uma pergunta prática: com dados públicos, é possível estimar quantos domicílios existem em cada parte de uma cidade, com erro conhecido?"),
            ("h", "Objetivos"),
            ("p", "O objetivo geral é estimar o número de domicílios particulares em células de 200 m e medir o erro dessa estimativa com o Censo 2022. Os objetivos específicos são:"),
            ("li", ["reunir, em uma mesma grade, mapas de construções, ligações de energia e dados dos Censos;",
                    "treinar um modelo que funcione em municípios que não participaram do treinamento;",
                    "medir o erro por município, por tipo de área e por tamanho de quadrado;",
                    "estimar a evolução de 2016 a 2025 a partir da contagem de 2022;",
                    "mostrar os resultados em um aplicativo aberto."]),
            ("h", "Abrangência"),
            ("p", "O estudo usa 43 municípios do estado de São Paulo, todos cobertos pela mesma projeção cartográfica (Quadro 1 e Figura 1). Eles foram divididos em três grupos, com papéis diferentes."),
            ("quadro", "Grupos de municípios do estudo", pd.DataFrame([
                ("Aplicativo", "10", "Validação e escolha do modelo; resultados no aplicativo"),
                ("Treinamento", "27", "Só ensinam o modelo; incluem a capital e cidades com muitos prédios"),
                ("Prova", "6", "Medida final; não participaram de nenhuma escolha")], columns=["Grupo", "Municípios", "Papel"]), PROPRIA),
            ("fig", "municipios", "Municípios do estudo, por grupo", "elaborado pelo autor (2026), com a malha do IBGE ([2024?]b)."),
        ]),
        ("Dados e fontes", [
            ("p", "Todas as bases são públicas. O Quadro 2 resume o que cada uma traz e como foi usada."),
            ("quadro", "Bases de dados utilizadas", pd.DataFrame([
                ("Open Buildings 2.5D Temporal (Google Research, [2024?])", "2016 a 2023", "Presença, altura e contagem de construções, estimadas a partir de imagens Sentinel-2", "Entrada do modelo"),
                ("CNEFE do Censo 2022 (IBGE, [2024?]a)", "2022", "Endereços com coordenadas e espécie", "Contagem de referência"),
                ("Agregados por setores do Censo 2010 (IBGE, 2011)", "2010", "Domicílios e apartamentos por setor", "Entrada do modelo"),
                ("CNEFE do Censo 2010 (IBGE, [2012?])", "2010", "Endereços, comércios e obras por setor", "Entrada do modelo e conferência da evolução"),
                ("Malha de setores do Censo 2022 (IBGE, [2024?]b)", "2022", "Limites e situação urbana ou rural", "Recorte dos municípios"),
                ("BDGD (ANEEL, 2025)", "2022 a 2025", "Ligações de baixa tensão, postes e transformadores", "Entrada do modelo e evolução")],
                columns=["Base", "Período", "Conteúdo", "Uso"]), PROPRIA),
            ("h", "Mapas de construções"),
            ("p", "O conjunto Open Buildings 2.5D Temporal traz, para cada ano, a probabilidade de haver construção em cada ponto, a altura estimada e uma contagem fracionada de construções. Os mapas são gerados a partir de imagens Sentinel-2, de 10 m de resolução, por um método descrito por Sirko *et al.* (2023). O piloto lê a versão de 4 m, próxima do detalhe que o mapa realmente oferece."),
            ("h", "Ligações de energia"),
            ("p", "A Base de Dados Geográfica da Distribuidora (BDGD) é o conjunto de dados que cada distribuidora entrega à agência reguladora (ANEEL, 2025). Cada ligação de baixa tensão traz a classe de consumo, a situação, a data de conexão, o consumo mensal e o poste e o transformador a que está vinculada. Foram usadas as bases de sete distribuidoras. A base não identifica o consumidor nem o endereço, e a posição da ligação é a do poste, não a do domicílio."),
            ("h", "Censos Demográficos"),
            ("p", f"A referência do estudo é o número de domicílios particulares do Cadastro Nacional de Endereços para Fins Estatísticos (CNEFE) do Censo 2022 (IBGE, [2024?]a). Nos 43 municípios, são {num(soma['domicilios_cnefe'])} domicílios, dos quais {pct(soma['com_coordenada_propria'] / soma['domicilios_cnefe'])} têm coordenada própria e entraram na grade. A contagem inclui domicílios ocupados, vagos e de uso ocasional. O Censo 2010 entra como informação do passado: diz onde já havia domicílios e apartamentos."),
            ("h", "Licenças de uso"),
            ("p", "Os mapas do Google podem ser usados sob CC BY 4.0 ou ODbL 1.0 e contêm dados Copernicus Sentinel de 2016 a 2023. A BDGD usa a ODbL 1.0, que permite uso comercial com crédito e exige a mesma licença para bases derivadas que se tornem públicas; por isso, as estimativas por célula deste piloto são distribuídas sob a ODbL 1.0. Os arquivos do IBGE são públicos e pedem a citação da fonte. O fundo do mapa no aplicativo é do OpenFreeMap, com dados do OpenStreetMap."),
        ]),
        ("Preparação dos dados", [
            ("p", "A preparação leva todas as bases para a mesma grade: quadrados de 200 m de lado, na projeção UTM 23S. São 575.637 células nos 43 municípios. As etapas são:"),
            ("ol", ["somar, em cada célula, a contagem de construções, a área construída, o volume e a área em sete faixas de altura;",
                    "corrigir a sobreposição entre blocos vizinhos do mapa, para que nenhum ponto seja contado duas vezes;",
                    "contar os domicílios e os apartamentos do Censo 2022 pela coordenada de cada endereço;",
                    "repartir os totais dos setores de 2010 entre as células, na proporção da área construída;",
                    "somar as ligações de energia por célula, com o poste como posição e, sem ele, o transformador;",
                    "descartar as ligações feitas depois de 1º de agosto de 2022, data de referência do Censo;",
                    "calcular o contexto de cada célula, com as somas nos quadrados de 600 m e de 1 km em volta."]),
            ("p", "As medidas de erro usam só as células com mapa completo e inteiras dentro do município, 529.462 no total. Por isso, os totais das tabelas de erro são um pouco menores que os do município inteiro."),
            ("h", "Informações usadas pelo modelo"),
            ("p", "Cada célula é descrita por 88 informações, resumidas no Quadro 3."),
            ("quadro", "Informações de cada célula", pd.DataFrame([
                ("Construções", "26", "Contagem, área construída, volume, altura média e máxima, área por faixa de altura e vizinhança"),
                ("Censo 2010", "18", "Domicílios, apartamentos, endereços não residenciais, obras e densidade da vizinhança"),
                ("Ligações de energia", "44", "Ligações residenciais e rurais, consumo, ligações novas, concentração por poste, ligações repartidas e vizinhança")],
                columns=["Grupo", "Quantidade", "Exemplos"]), PROPRIA),
        ]),
        ("Método", [
            ("p", "A Figura 2 mostra o caminho dos dados até a estimativa. A ideia central é partir de uma conta simples com as ligações de energia e ensinar os modelos a corrigi-la com os mapas e com o Censo 2010."),
            ("fig", "fluxo", "Etapas do método", PROPRIA),
            ("h", "Repartição das ligações pelas construções"),
            ("p", "A ligação está registrada no poste, que pode ficar em uma célula diferente daquela da casa que ele atende. Para corrigir isso, cada ligação é distribuída pelas construções em volta, com peso maior para as mais próximas e de maior volume. A técnica é conhecida como mapeamento dasimétrico (Mennis, 2003). Em cada ponto de 20 m, a quantidade repartida é:"),
            ("eq", r"R = w \cdot G\left(\frac{P}{G(w)}\right)"),
            ("p", "em que *P* é o número de ligações no ponto, *w* é o volume ou a área construída e *G* é uma média gaussiana da vizinhança. A conta mantém o total de ligações, salvo na borda do município. São feitas quatro versões, e usa-se a média delas: duas com peso pelo volume, com alcances de 30 m e de 60 m; uma com peso pela área construída, com alcance de 30 m; e uma sem peso, que considera só a distância, também com alcance de 30 m."),
            ("h", "Ponto de partida"),
            ("p", "A primeira conta de domicílios de cada célula é:"),
            ("eq", r"B = R + L_{rural} + 0{,}3\,L_{desligadas} + 0{,}1\,C + 0{,}3"),
            ("p", "em que *R* são as ligações residenciais repartidas, *L* são as ligações rurais ativas ou as residenciais desligadas, conforme o índice, e *C* é a contagem de construções. As ligações desligadas entram com peso menor porque parte delas é de domicílios vagos."),
            ("h", "Árvores de decisão"),
            ("p", "Dois modelos LightGBM (Ke *et al.*, 2017) aprendem a corrigir o ponto de partida. O primeiro usa a distribuição de Poisson, adequada a contagens, e acerta melhor a soma. O segundo minimiza o erro absoluto e acerta melhor a célula típica. Cada um tem 400 árvores de até 31 folhas, e a previsão é a média dos dois. No treinamento, municípios grandes recebem peso proporcionalmente menor, para que a capital não domine o resultado."),
            ("h", "Rede neural"),
            ("p", "Uma rede neural convolucional lê o mapa de construções, a posição dos postes e as informações de cada célula. Ela enxerga a forma e a disposição das construções, que as somas por célula perdem. A rede resume cada célula do mapa em 64 números, junta esse resumo às demais informações e corrige o mesmo ponto de partida. O treinamento soma os erros absolutos em quadrados de 200 m, 600 m e 1 km e usa janelas de 3,2 km de lado. A rede é treinada três vezes, com sorteios diferentes, e usa-se a média."),
            ("h", "Combinação"),
            ("p", "A estimativa final é a média simples das estimativas das árvores de decisão e da rede neural. Células sem construção no mapa e sem ligação de energia recebem zero."),
            ("h", "Modelo só de satélite"),
            ("p", "Um terceiro modelo LightGBM usa apenas os mapas e o Censo 2010. Ele serve de comparação, mostra o que esperar onde não há dados de energia e apoia a evolução em parte dos municípios."),
            ("h", "Evolução de 2016 a 2025"),
            ("p", "A série parte da contagem de 2022 e soma ou subtrai a mudança estimada. Há duas formas de medir a mudança:"),
            ("li", [f"**pelas datas das ligações**, em {nomes('datas')}: as distribuidoras EDP e Elektro guardam a data da primeira ligação. Cada ligação nova vale {str(round(e['fator'], 2)).replace('.', ',')} domicílio, fator obtido com o crescimento entre os Censos.",
                    f"**aproximada**, em {nomes('aproximado')}: as demais distribuidoras atualizam a data quando o titular muda. Até 2022, a mudança vem do modelo de satélite; depois, da variação do total de ligações com consumo no município."]),
        ]),
        ("Validação", [
            ("h", "Separação por município"),
            ("p", "Células vizinhas são parecidas. Se parte de um município fosse usada no treinamento e parte na avaliação, o erro pareceria menor do que é. Por isso, a separação é feita por município inteiro, como recomendam Roberts *et al.* (2017) para dados com estrutura espacial."),
            ("li", ["**Validação:** cada um dos dez municípios do aplicativo foi estimado por modelos que não viram o Censo 2022 dele. As árvores deixaram um município de fora por vez; a rede neural, dois. Esse resultado orientou as escolhas.",
                    "**Prova:** os outros seis municípios ficaram fora de todas as escolhas. O modelo final foi treinado nos demais 37 e avaliado neles. É a melhor medida do que esperar em um município novo."]),
            ("p", "O modelo gravado para uso futuro é treinado depois, com os 43 municípios. As medidas deste relatório não vêm dele."),
            ("h", "Medidas de erro"),
            ("p", "O **erro no total** compara a soma estimada com a soma do Censo. Erros para mais e para menos se compensam:"),
            ("eq", r"E = \frac{\sum_i \hat{y}_i}{\sum_i y_i} - 1"),
            ("p", "O **erro absoluto percentual ponderado** (WAPE, na sigla em inglês) soma os erros de cada quadrado, sem compensação, e divide pelo total de domicílios. É a medida principal, porque mostra se os domicílios estão no lugar certo:"),
            ("eq", r"WAPE = \frac{\sum_i |y_i - \hat{y}_i|}{\sum_i y_i}"),
            ("p", "em que *y* é a contagem do Censo e *ŷ*, a estimativa. O intervalo de 95% foi calculado com mil reamostragens dos quadrados de 1 km. Ele não cobre a diferença entre um município e outro, que pode ser maior."),
        ]),
        ("Resultados", [
            ("h", "Prova em municípios reservados"),
            ("p", f"A Tabela 1 traz a medida mais importante do estudo. Em quadrados de 1 km, o WAPE foi de {km(p['todas'])}, com intervalo de 95% de {pct(p['ic95_wape_1km'][0])} a {pct(p['ic95_wape_1km'][1])}, em {num(p['todas']['quadrado_1km']['real'])} domicílios. A Tabela 2 mostra cada município."),
            ("tab", "Erro nos seis municípios da prova, em 2022", medidas({"Só satélite": p["so_satelite"], "Soma das ligações": p["so_ligacoes"], "Modelo final": p["todas"]}), aneel),
            ("tab", "Resultado por município da prova, em 2022", cidades(p), aneel),
            ("h", "Validação nos municípios do aplicativo"),
            ("p", f"Nos dez municípios do aplicativo, o WAPE em 1 km foi de {km(a)}, com intervalo de 95% de {pct(r['ic95_wape_1km'][0])} a {pct(r['ic95_wape_1km'][1])} (Tabela 3). A Figura 3 compara a estimativa com o Censo em cada quadrado, a Tabela 4 mostra cada município e a Figura 4 traz São José dos Campos como exemplo."),
            ("tab", "Erro nos dez municípios do aplicativo, em 2022", medidas({"Só satélite": r["so_satelite"], "Soma das ligações": r["so_ligacoes"], "Modelo final": a}), aneel),
            ("fig", "dispersao", "Domicílios estimados e contados pelo Censo 2022, em quadrados de 1 km", aneel),
            ("tab", "Resultado por município do aplicativo, em 2022", cidades(r), aneel),
            ("fig", "mapa", "Domicílios por célula em São José dos Campos, em 2022", aneel),
            ("h", "Contribuição de cada modelo"),
            ("p", "As ligações de energia trazem a maior parte do ganho em relação ao satélite. As árvores e a rede neural erram de formas diferentes, e a média delas erra menos que cada uma (Tabela 5)."),
            ("tab", "WAPE em quadrados de 1 km, por modelo", ganho, aneel),
            ("h", "Casas e prédios"),
            ("p", "A dificuldade cresce com a verticalização. Onde mais de 75% dos domicílios são apartamentos, a estimativa ainda fica bem abaixo do Censo (Tabela 6)."),
            ("tab", "Erro no total por tipo de célula, em 2022", vert, aneel),
            ("h", "Versões do modelo"),
            ("p", "O modelo foi construído em cinco versões, todas avaliadas da mesma forma nos dez municípios do aplicativo (Tabela 7). A quarta versão foi a primeira com as ligações de energia. Da quarta para a final, o WAPE em 1 km piorou em Bragança Paulista, Caçapava e Registro e melhorou nos demais; em células de 200 m, passou de "
                  f"{pct(v[4]['todas']['celula_200m']['wape'])} para {pct(a['celula_200m']['wape'])}."),
            ("tab", "Erro por versão do modelo, nos dez municípios do aplicativo", medidas({**{f"{n}ª": v[n]["todas"] for n in v}, "Final": a}), aneel),
            ("h", "Alternativas testadas"),
            ("p", "A Tabela 8 reúne o que foi testado na última etapa, inclusive o que não ajudou. O ponto de partida tinha WAPE de 8,07% em 1 km e de 21,89% em 200 m. Métodos diferentes chegam quase ao mesmo erro, sinal de que o limite está nos dados. O valor da última linha difere um pouco do resultado final porque, no teste, a rede foi treinada uma vez, e não três."),
            ("tab", "Alternativas testadas na última etapa", testes, aneel),
            ("h", "Distribuidora fora do treinamento"),
            ("p", "O cadastro muda de uma distribuidora para outra. Neste teste, todos os municípios de uma distribuidora saíram do treinamento (Tabela 9). Ele foi feito na quarta versão e não foi repetido na final."),
            ("tab", "Erro com a distribuidora fora do treinamento, quarta versão", fora, aneel),
            ("h", "Evolução de 2016 a 2025"),
            ("p", f"O método das datas foi conferido com os endereços dos Censos de 2010 e 2022 em {len(e['cidades'])} municípios (Figura 5). A diferença média entre a parcela estimada e a real de domicílios novos foi de {str(round(e['erro_medio_pontos'], 1)).replace('.', ',')} pontos percentuais em 12 anos. Piedade e Guarulhos tiveram os maiores desvios. Na Tabela 10, só a coluna do Censo 2022 é contagem; as outras são estimativas."),
            ("fig", "evolucao", "Parcela dos domicílios de 2022 que surgiu depois de 2010, real e estimada", "elaborado pelo autor (2026), com dados do IBGE ([2012?], [2024?]a) e da ANEEL (2025)."),
            ("tab", "Domicílios por ano nos municípios do aplicativo", serie, aneel),
        ]),
        ("Limitações", [
            ("li", [f"**Prédios são subestimados.** Onde mais de 75% dos domicílios são apartamentos, o erro no total é de {pct(r['verticalizacao']['Mais de 75%']['erro_total'], True)} nos municípios do aplicativo e de {pct(p['verticalizacao']['Mais de 75%']['erro_total'], True)} na prova.",
                    "**O erro por célula é alto.** A posição da ligação é a do poste, e as coordenadas do Censo também têm imprecisão. Use somas de 1 km² ou maiores.",
                    f"**O resultado depende dos dados da distribuidora.** Sem a BDGD, resta o modelo só de satélite, com WAPE de {km(p['so_satelite'])} em 1 km na prova.",
                    f"**A área rural é mais difícil.** Nela, o WAPE em 1 km foi de {pct(p['todas']['rural']['wape_1km'])} na prova.",
                    "**O Censo 2010 envelhece.** O modelo o usa para reconhecer áreas antigas de prédios, e bairros novos não aparecem nele.",
                    "**A evolução depois de 2022 não foi conferida.** Não há contagem oficial posterior. Nos municípios com mudança aproximada, a qualidade da imagem também varia entre os anos: a estimativa salta de 2017 para 2018 em todos ao mesmo tempo.",
                    "**Os mapas de construções terminam em 2023.** A mudança de 2024 e 2025 vem só das ligações de energia.",
                    "**Domicílio não é ligação nem família.** A contagem inclui domicílios vagos e de uso ocasional, comuns no litoral.",
                    "**A escolha do modelo usou os dez municípios do aplicativo.** Foram comparadas 42 variações ao longo das cinco versões. Por isso, a prova em municípios reservados é a medida mais confiável.",
                    "**A abrangência é regional.** O estudo cobre só municípios paulistas. Outros estados exigem nova avaliação."]),
        ]),
        ("Como reproduzir", [
            ("p", f"O código está em {CODIGO}. O aplicativo usa estimativas já calculadas e precisa apenas de `requirements.txt`. Para refazer o estudo, use Python 3.12 e `requirements-treino.txt`. A rede neural precisa de placa de vídeo. Os dados ocupam dezenas de gigabytes."),
            ("h", "Abrir o aplicativo"),
            ("cod", "pip install -r requirements.txt\nstreamlit run app.py"),
            ("h", "Etapas do processamento"),
            ("p", "Cada etapa é um programa, executado nesta ordem (Quadro 4)."),
            ("quadro", "Etapas do processamento", pd.DataFrame([
                ("1", "01_obter_dados.py", "Baixa as bases do IBGE e da ANEEL"), ("2", "02_extrair_construcoes.py", "Lê os mapas de construções na nuvem e soma os valores por célula"),
                ("3", "02b_somar_ligacoes.py", "Soma as ligações de energia por célula"), ("4", "02c_repartir_ligacoes.py", "Reparte as ligações pelas construções"),
                ("5", "03_preparar_base.py", "Junta tudo em uma linha por célula"), ("6", "03b_treinar_rede.py", "Treina a rede neural, com validação e prova"),
                ("7", "04_treinar.py", "Treina as árvores, combina os modelos e mede o erro"), ("8", "05_evolucao.py", "Calcula a evolução e grava os dados do aplicativo"),
                ("9", "06_documentar.py", "Gera as figuras, o relatório em PDF e o README")], columns=["Ordem", "Programa", "O que faz"]), PROPRIA),
            ("h", "Testes"),
            ("p", "Os testes conferem a soma por célula, a sobreposição dos mapas, a repartição das ligações, as medidas de erro e a abertura de todas as páginas do aplicativo."),
            ("cod", "python -m pytest tests"),
            ("h", "Incluir um município"),
            ("p", "Acrescente o código do IBGE em `config.py` e em `paginas/painel.py` e refaça as etapas. O município precisa ficar a leste do meridiano 48° O, porque o piloto usa uma única projeção. É preciso ter a BDGD da distribuidora que o atende."),
        ]),
        ("Conclusão", [
            ("p", f"O piloto mostra que dados públicos permitem estimar domicílios em municípios que não participaram do treinamento, com WAPE de {km(p['todas'])} em quadrados de 1 km. As ligações de energia são a informação que mais reduz o erro, e repartir essas ligações pelas construções melhora a posição da estimativa."),
            ("p", "O resultado serve para localizar crescimento, comparar regiões e apoiar o planejamento em escala de bairro. Não substitui o Censo nem serve para contar domicílios em um endereço. O próximo ganho deve vir de dados mais precisos sobre prédios, como cadastros de ligações por endereço."),
        ]),
    ]
    return numerar(s)


def numerar(s):
    """Numera seções secundárias, tabelas, quadros, figuras e equações na ordem do documento."""
    n, saida = {"tab": 0, "quadro": 0, "fig": 0, "eq": 0}, []
    for i, (titulo, blocos) in enumerate(s, 1):
        sub, novos = 0, []
        for b in blocos:
            if b[0] == "h":
                sub += 1
                b = ("h", f"{i}.{sub}", b[1])
            elif b[0] in n:
                n[b[0]] += 1
                b = (b[0], n[b[0]], *b[1:])
            novos.append(b)
        saida.append((i, titulo, novos))
    return saida


ROTULO = {"tab": "Tabela", "quadro": "Quadro", "fig": "Figura"}


def markdown(blocos, nivel=3, imagens="relatorios/figuras/"):
    """Versão em Markdown, usada no README."""
    t = []
    for b in blocos:
        if b[0] == "h":
            t.append(f"{'#' * nivel} {b[1]} {b[2]}")
        elif b[0] == "p":
            t.append(b[1])
        elif b[0] in ("li", "ol"):
            t.append("\n".join(f"{'-' if b[0] == 'li' else f'{i}.'} {x}" for i, x in enumerate(b[1], 1)))
        elif b[0] == "eq":
            t.append(f"$$\n{b[2]} \\qquad ({b[1]})\n$$")
        elif b[0] == "cod":
            t.append(f"```bash\n{b[1]}\n```")
        elif b[0] == "fig":
            t.append(f"**Figura {b[1]} – {b[3]}**\n\n![{b[3]}]({imagens}{b[2]}.png)\n\nFonte: {b[4]}")
        else:
            d = b[3]
            linhas = ["| " + " | ".join(d.columns) + " |", "|" + "---|" * len(d.columns), *("| " + " | ".join(x) + " |" for x in d.to_numpy())]
            t.append(f"**{ROTULO[b[0]]} {b[1]} – {b[2]}**\n\n" + "\n".join(linhas) + f"\n\nFonte: {b[4]}")
    return "\n\n".join(t)

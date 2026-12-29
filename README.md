# Contagem de domicílios por satélite e ligações de energia

Aplicativo: https://contagem-domicilios.streamlit.app

Relatório técnico em PDF: [documentos/relatorio-tecnico.pdf](documentos/relatorio-tecnico.pdf)

## Resumo

Contar domicílios entre dois Censos é necessário para planejar serviços como água, esgoto e energia. Este relatório descreve um piloto que estima quantos domicílios existem em cada quadrado de 200 m, com dados públicos: mapas anuais de construções obtidos de imagens de satélite, ligações de energia elétrica e Censos Demográficos. A estimativa é a média de modelos de árvores de decisão e de uma rede neural convolucional. O treinamento e a avaliação usaram 43 municípios do estado de São Paulo, com o Censo 2022 como referência. Em seis municípios reservados para a prova final, o erro absoluto percentual ponderado foi de 8,4% em quadrados de 1 km (intervalo de 95%: 7,8% a 9,2%), e o erro no total foi de +0,5%. Só com imagens de satélite, o erro em 1 km foi de 18,2%. Nos dez municípios do aplicativo, o erro em 1 km foi de 7,5%. A principal limitação está nas áreas com predomínio de apartamentos, em que a estimativa fica cerca de 16% abaixo do Censo. A evolução de 2016 a 2025 foi estimada a partir da contagem de 2022; o método foi conferido em 22 municípios para o período de 2010 a 2022, mas não há contagem oficial para conferir os anos posteriores.

**Palavras-chave:** domicílios; sensoriamento remoto; ligações de energia elétrica; Censo Demográfico; aprendizado de máquina.

## Sumário

- [1 Introdução](#1-introdução)
- [2 Dados e fontes](#2-dados-e-fontes)
- [3 Preparação dos dados](#3-preparação-dos-dados)
- [4 Método](#4-método)
- [5 Validação](#5-validação)
- [6 Resultados](#6-resultados)
- [7 Limitações](#7-limitações)
- [8 Como reproduzir](#8-como-reproduzir)
- [9 Conclusão](#9-conclusão)
- [Referências](#referências)

## 1 Introdução

### 1.1 Problema

O Censo Demográfico conta os domicílios do país, mas só a cada dez anos ou mais. Entre um Censo e outro, bairros surgem, crescem e se verticalizam. Prefeituras e empresas de saneamento e de energia precisam saber onde estão os domicílios para dimensionar redes, planejar a expansão e encontrar áreas sem atendimento.

O piloto responde a uma pergunta prática: com dados públicos, é possível estimar quantos domicílios existem em cada parte de uma cidade, com erro conhecido?

### 1.2 Objetivos

O objetivo geral é estimar o número de domicílios particulares em células de 200 m e medir o erro dessa estimativa com o Censo 2022. Os objetivos específicos são:

- reunir, em uma mesma grade, mapas de construções, ligações de energia e dados dos Censos;
- treinar um modelo que funcione em municípios que não participaram do treinamento;
- medir o erro por município, por tipo de área e por tamanho de quadrado;
- estimar a evolução de 2016 a 2025 a partir da contagem de 2022;
- mostrar os resultados em um aplicativo aberto.

### 1.3 Abrangência

O estudo usa 43 municípios do estado de São Paulo, todos cobertos pela mesma projeção cartográfica (Quadro 1 e Figura 1). Eles foram divididos em três grupos, com papéis diferentes.

**Quadro 1 – Grupos de municípios do estudo**

| Grupo | Municípios | Papel |
|---|---|---|
| Aplicativo | 10 | Validação e escolha do modelo; resultados no aplicativo |
| Treinamento | 27 | Só ensinam o modelo; incluem a capital e cidades com muitos prédios |
| Prova | 6 | Medida final; não participaram de nenhuma escolha |

Fonte: elaborado pelo autor (2026).

**Figura 1 – Municípios do estudo, por grupo**

![Municípios do estudo, por grupo](relatorios/figuras/municipios.png)

Fonte: elaborado pelo autor (2026), com a malha do IBGE ([2024?]b).

## 2 Dados e fontes

Todas as bases são públicas. O Quadro 2 resume o que cada uma traz e como foi usada.

**Quadro 2 – Bases de dados utilizadas**

| Base | Período | Conteúdo | Uso |
|---|---|---|---|
| Open Buildings 2.5D Temporal (Google Research, [2024?]) | 2016 a 2023 | Presença, altura e contagem de construções, estimadas a partir de imagens Sentinel-2 | Entrada do modelo |
| CNEFE do Censo 2022 (IBGE, [2024?]a) | 2022 | Endereços com coordenadas e espécie | Contagem de referência |
| Agregados por setores do Censo 2010 (IBGE, 2011) | 2010 | Domicílios e apartamentos por setor | Entrada do modelo |
| CNEFE do Censo 2010 (IBGE, [2012?]) | 2010 | Endereços, comércios e obras por setor | Entrada do modelo e conferência da evolução |
| Malha de setores do Censo 2022 (IBGE, [2024?]b) | 2022 | Limites e situação urbana ou rural | Recorte dos municípios |
| BDGD (ANEEL, 2025) | 2022 a 2025 | Ligações de baixa tensão, postes e transformadores | Entrada do modelo e evolução |

Fonte: elaborado pelo autor (2026).

### 2.1 Mapas de construções

O conjunto Open Buildings 2.5D Temporal traz, para cada ano, a probabilidade de haver construção em cada ponto, a altura estimada e uma contagem fracionada de construções. Os mapas são gerados a partir de imagens Sentinel-2, de 10 m de resolução, por um método descrito por Sirko *et al.* (2023). O piloto lê a versão de 4 m, próxima do detalhe que o mapa realmente oferece.

### 2.2 Ligações de energia

A Base de Dados Geográfica da Distribuidora (BDGD) é o conjunto de dados que cada distribuidora entrega à agência reguladora (ANEEL, 2025). Cada ligação de baixa tensão traz a classe de consumo, a situação, a data de conexão, o consumo mensal e o poste e o transformador a que está vinculada. Foram usadas as bases de sete distribuidoras. A base não identifica o consumidor nem o endereço, e a posição da ligação é a do poste, não a do domicílio.

### 2.3 Censos Demográficos

A referência do estudo é o número de domicílios particulares do Cadastro Nacional de Endereços para Fins Estatísticos (CNEFE) do Censo 2022 (IBGE, [2024?]a). Nos 43 municípios, são 10.992.566 domicílios, dos quais 99,3% têm coordenada própria e entraram na grade. A contagem inclui domicílios ocupados, vagos e de uso ocasional. O Censo 2010 entra como informação do passado: diz onde já havia domicílios e apartamentos.

### 2.4 Licenças de uso

Os mapas do Google podem ser usados sob CC BY 4.0 ou ODbL 1.0 e contêm dados Copernicus Sentinel de 2016 a 2023. A BDGD usa a ODbL 1.0, que permite uso comercial com crédito e exige a mesma licença para bases derivadas que se tornem públicas; por isso, as estimativas por célula deste piloto são distribuídas sob a ODbL 1.0. Os arquivos do IBGE são públicos e pedem a citação da fonte. O fundo do mapa no aplicativo é do OpenFreeMap, com dados do OpenStreetMap.

## 3 Preparação dos dados

A preparação leva todas as bases para a mesma grade: quadrados de 200 m de lado, na projeção UTM 23S. São 575.637 células nos 43 municípios. As etapas são:

1. somar, em cada célula, a contagem de construções, a área construída, o volume e a área em sete faixas de altura;
2. corrigir a sobreposição entre blocos vizinhos do mapa, para que nenhum ponto seja contado duas vezes;
3. contar os domicílios e os apartamentos do Censo 2022 pela coordenada de cada endereço;
4. repartir os totais dos setores de 2010 entre as células, na proporção da área construída;
5. somar as ligações de energia por célula, com o poste como posição e, sem ele, o transformador;
6. descartar as ligações feitas depois de 1º de agosto de 2022, data de referência do Censo;
7. calcular o contexto de cada célula, com as somas nos quadrados de 600 m e de 1 km em volta.

As medidas de erro usam só as células com mapa completo e inteiras dentro do município, 529.462 no total. Por isso, os totais das tabelas de erro são um pouco menores que os do município inteiro.

### 3.1 Informações usadas pelo modelo

Cada célula é descrita por 88 informações, resumidas no Quadro 3.

**Quadro 3 – Informações de cada célula**

| Grupo | Quantidade | Exemplos |
|---|---|---|
| Construções | 26 | Contagem, área construída, volume, altura média e máxima, área por faixa de altura e vizinhança |
| Censo 2010 | 18 | Domicílios, apartamentos, endereços não residenciais, obras e densidade da vizinhança |
| Ligações de energia | 44 | Ligações residenciais e rurais, consumo, ligações novas, concentração por poste, ligações repartidas e vizinhança |

Fonte: elaborado pelo autor (2026).

## 4 Método

A Figura 2 mostra o caminho dos dados até a estimativa. A ideia central é partir de uma conta simples com as ligações de energia e ensinar os modelos a corrigi-la com os mapas e com o Censo 2010.

**Figura 2 – Etapas do método**

![Etapas do método](relatorios/figuras/fluxo.png)

Fonte: elaborado pelo autor (2026).

### 4.1 Repartição das ligações pelas construções

A ligação está registrada no poste, que pode ficar em uma célula diferente daquela da casa que ele atende. Para corrigir isso, cada ligação é distribuída pelas construções em volta, com peso maior para as mais próximas e de maior volume. A técnica é conhecida como mapeamento dasimétrico (Mennis, 2003). Em cada ponto de 20 m, a quantidade repartida é:

$$
R = w \cdot G\left(\frac{P}{G(w)}\right) \qquad (1)
$$

em que *P* é o número de ligações no ponto, *w* é o volume ou a área construída e *G* é uma média gaussiana da vizinhança. A conta mantém o total de ligações, salvo na borda do município. São feitas quatro versões, e usa-se a média delas: duas com peso pelo volume, com alcances de 30 m e de 60 m; uma com peso pela área construída, com alcance de 30 m; e uma sem peso, que considera só a distância, também com alcance de 30 m.

### 4.2 Ponto de partida

A primeira conta de domicílios de cada célula é:

$$
B = R + L_{rural} + 0{,}3\,L_{desligadas} + 0{,}1\,C + 0{,}3 \qquad (2)
$$

em que *R* são as ligações residenciais repartidas, *L* são as ligações rurais ativas ou as residenciais desligadas, conforme o índice, e *C* é a contagem de construções. As ligações desligadas entram com peso menor porque parte delas é de domicílios vagos.

### 4.3 Árvores de decisão

Dois modelos LightGBM (Ke *et al.*, 2017) aprendem a corrigir o ponto de partida. O primeiro usa a distribuição de Poisson, adequada a contagens, e acerta melhor a soma. O segundo minimiza o erro absoluto e acerta melhor a célula típica. Cada um tem 400 árvores de até 31 folhas, e a previsão é a média dos dois. No treinamento, municípios grandes recebem peso proporcionalmente menor, para que a capital não domine o resultado.

### 4.4 Rede neural

Uma rede neural convolucional lê o mapa de construções, a posição dos postes e as informações de cada célula. Ela enxerga a forma e a disposição das construções, que as somas por célula perdem. A rede resume cada célula do mapa em 64 números, junta esse resumo às demais informações e corrige o mesmo ponto de partida. O treinamento soma os erros absolutos em quadrados de 200 m, 600 m e 1 km e usa janelas de 3,2 km de lado. A rede é treinada três vezes, com sorteios diferentes, e usa-se a média.

### 4.5 Combinação

A estimativa final é a média simples das estimativas das árvores de decisão e da rede neural. Células sem construção no mapa e sem ligação de energia recebem zero.

### 4.6 Modelo só de satélite

Um terceiro modelo LightGBM usa apenas os mapas e o Censo 2010. Ele serve de comparação, mostra o que esperar onde não há dados de energia e apoia a evolução em parte dos municípios.

### 4.7 Evolução de 2016 a 2025

A série parte da contagem de 2022 e soma ou subtrai a mudança estimada. Há duas formas de medir a mudança:

- **pelas datas das ligações**, em Caraguatatuba, Caçapava, Pindamonhangaba, Registro, São José dos Campos e Taubaté: as distribuidoras EDP e Elektro guardam a data da primeira ligação. Cada ligação nova vale 0,84 domicílio, fator obtido com o crescimento entre os Censos.
- **aproximada**, em Bragança Paulista, Cotia, Franca e Ibiúna: as demais distribuidoras atualizam a data quando o titular muda. Até 2022, a mudança vem do modelo de satélite; depois, da variação do total de ligações com consumo no município.

## 5 Validação

### 5.1 Separação por município

Células vizinhas são parecidas. Se parte de um município fosse usada no treinamento e parte na avaliação, o erro pareceria menor do que é. Por isso, a separação é feita por município inteiro, como recomendam Roberts *et al.* (2017) para dados com estrutura espacial.

- **Validação:** cada um dos dez municípios do aplicativo foi estimado por modelos que não viram o Censo 2022 dele. As árvores deixaram um município de fora por vez; a rede neural, dois. Esse resultado orientou as escolhas.
- **Prova:** os outros seis municípios ficaram fora de todas as escolhas. O modelo final foi treinado nos demais 37 e avaliado neles. É a melhor medida do que esperar em um município novo.

O modelo gravado para uso futuro é treinado depois, com os 43 municípios. As medidas deste relatório não vêm dele.

### 5.2 Medidas de erro

O **erro no total** compara a soma estimada com a soma do Censo. Erros para mais e para menos se compensam:

$$
E = \frac{\sum_i \hat{y}_i}{\sum_i y_i} - 1 \qquad (3)
$$

O **erro absoluto percentual ponderado** (WAPE, na sigla em inglês) soma os erros de cada quadrado, sem compensação, e divide pelo total de domicílios. É a medida principal, porque mostra se os domicílios estão no lugar certo:

$$
WAPE = \frac{\sum_i |y_i - \hat{y}_i|}{\sum_i y_i} \qquad (4)
$$

em que *y* é a contagem do Censo e *ŷ*, a estimativa. O intervalo de 95% foi calculado com mil reamostragens dos quadrados de 1 km. Ele não cobre a diferença entre um município e outro, que pode ser maior.

## 6 Resultados

### 6.1 Prova em municípios reservados

A Tabela 1 traz a medida mais importante do estudo. Em quadrados de 1 km, o WAPE foi de 8,4%, com intervalo de 95% de 7,8% a 9,2%, em 582.155 domicílios. A Tabela 2 mostra cada município.

**Tabela 1 – Erro nos seis municípios da prova, em 2022**

| Medida | Só satélite | Soma das ligações | Modelo final |
|---|---|---|---|
| Erro no total | +4,7% | -1,6% | +0,5% |
| Erro no total, área rural | +11,7% | -16,3% | -0,3% |
| WAPE em quadrados de 1 km | 18,2% | 10,2% | 8,4% |
| WAPE em 1 km, área rural | 38,2% | 35,6% | 27,6% |
| WAPE em células de 200 m | 37,9% | 29,7% | 25,3% |

Fonte: elaborado pelo autor (2026), com dados do IBGE ([2024?]a) e da ANEEL (2025).

**Tabela 2 – Resultado por município da prova, em 2022**

| Município | Censo 2022 | Estimado | Erro no total | WAPE em 1 km |
|---|---|---|---|---|
| Atibaia | 72.773 | 70.941 | -2,5% | 8,3% |
| Jacareí | 99.398 | 100.264 | +0,9% | 7,4% |
| Jundiaí | 180.451 | 184.867 | +2,4% | 8,0% |
| Limeira | 121.505 | 122.504 | +0,8% | 8,8% |
| São Roque | 36.313 | 38.776 | +6,8% | 11,9% |
| Ubatuba | 71.715 | 67.756 | -5,5% | 8,9% |

Fonte: elaborado pelo autor (2026), com dados do IBGE ([2024?]a) e da ANEEL (2025).

### 6.2 Validação nos municípios do aplicativo

Nos dez municípios do aplicativo, o WAPE em 1 km foi de 7,5%, com intervalo de 95% de 7,1% a 8,0% (Tabela 3). A Figura 3 compara a estimativa com o Censo em cada quadrado, a Tabela 4 mostra cada município e a Figura 4 traz São José dos Campos como exemplo.

**Tabela 3 – Erro nos dez municípios do aplicativo, em 2022**

| Medida | Só satélite | Soma das ligações | Modelo final |
|---|---|---|---|
| Erro no total | -1,3% | -1,6% | +0,4% |
| Erro no total, área rural | +2,2% | -10,6% | +1,0% |
| WAPE em quadrados de 1 km | 15,0% | 8,8% | 7,5% |
| WAPE em 1 km, área rural | 35,8% | 33,8% | 27,5% |
| WAPE em células de 200 m | 32,1% | 25,7% | 22,1% |

Fonte: elaborado pelo autor (2026), com dados do IBGE ([2024?]a) e da ANEEL (2025).

**Figura 3 – Domicílios estimados e contados pelo Censo 2022, em quadrados de 1 km**

![Domicílios estimados e contados pelo Censo 2022, em quadrados de 1 km](relatorios/figuras/dispersao.png)

Fonte: elaborado pelo autor (2026), com dados do IBGE ([2024?]a) e da ANEEL (2025).

**Tabela 4 – Resultado por município do aplicativo, em 2022**

| Município | Censo 2022 | Estimado | Erro no total | WAPE em 1 km |
|---|---|---|---|---|
| Bragança Paulista | 76.299 | 75.798 | -0,7% | 9,5% |
| Caraguatatuba | 81.662 | 75.862 | -7,1% | 8,1% |
| Caçapava | 39.881 | 41.698 | +4,6% | 7,6% |
| Cotia | 114.683 | 119.537 | +4,2% | 11,5% |
| Franca | 150.506 | 150.621 | +0,1% | 5,8% |
| Ibiúna | 46.759 | 50.618 | +8,3% | 14,5% |
| Pindamonhangaba | 67.928 | 67.956 | 0,0% | 6,3% |
| Registro | 25.637 | 24.776 | -3,4% | 10,1% |
| São José dos Campos | 280.555 | 283.118 | +0,9% | 5,8% |
| Taubaté | 131.485 | 129.749 | -1,3% | 5,9% |

Fonte: elaborado pelo autor (2026), com dados do IBGE ([2024?]a) e da ANEEL (2025).

**Figura 4 – Domicílios por célula em São José dos Campos, em 2022**

![Domicílios por célula em São José dos Campos, em 2022](relatorios/figuras/mapa.png)

Fonte: elaborado pelo autor (2026), com dados do IBGE ([2024?]a) e da ANEEL (2025).

### 6.3 Contribuição de cada modelo

As ligações de energia trazem a maior parte do ganho em relação ao satélite. As árvores e a rede neural erram de formas diferentes, e a média delas erra menos que cada uma (Tabela 5).

**Tabela 5 – WAPE em quadrados de 1 km, por modelo**

| Modelo | 10 municípios do aplicativo | 6 municípios da prova |
|---|---|---|
| Só satélite | 15,0% | 18,2% |
| Soma simples das ligações | 8,8% | 10,2% |
| Árvores de decisão | 7,8% | 8,8% |
| Rede neural | 7,7% | 8,6% |
| Média dos dois, modelo final | 7,5% | 8,4% |

Fonte: elaborado pelo autor (2026), com dados do IBGE ([2024?]a) e da ANEEL (2025).

### 6.4 Casas e prédios

A dificuldade cresce com a verticalização. Onde mais de 75% dos domicílios são apartamentos, a estimativa ainda fica bem abaixo do Censo (Tabela 6).

**Tabela 6 – Erro no total por tipo de célula, em 2022**

| Tipo de célula | Só satélite | Modelo final | Modelo final, prova |
|---|---|---|---|
| Só casas | +3,5% | +1,9% | +2,3% |
| Até 25% de apartamentos | -1,0% | +1,1% | +2,9% |
| 25% a 75% | -17,4% | -5,2% | -8,1% |
| Mais de 75% | -32,5% | -16,2% | -15,2% |

Fonte: elaborado pelo autor (2026), com dados do IBGE ([2024?]a) e da ANEEL (2025).

### 6.5 Versões do modelo

O modelo foi construído em cinco versões, todas avaliadas da mesma forma nos dez municípios do aplicativo (Tabela 7). A quarta versão foi a primeira com as ligações de energia. Da quarta para a final, o WAPE em 1 km piorou em Bragança Paulista, Caçapava e Registro e melhorou nos demais; em células de 200 m, passou de 21,9% para 22,1%.

**Tabela 7 – Erro por versão do modelo, nos dez municípios do aplicativo**

| Medida | 1ª | 2ª | 3ª | 4ª | Final |
|---|---|---|---|---|---|
| Erro no total | -4,0% | 0,0% | -1,3% | -0,7% | +0,4% |
| Erro no total, área rural | -4,1% | +0,8% | +2,2% | -3,0% | +1,0% |
| WAPE em quadrados de 1 km | 21,9% | 19,0% | 15,0% | 8,1% | 7,5% |
| WAPE em 1 km, área rural | 36,0% | 36,7% | 35,8% | 27,1% | 27,5% |
| WAPE em células de 200 m | 37,4% | 34,6% | 32,1% | 21,9% | 22,1% |

Fonte: elaborado pelo autor (2026), com dados do IBGE ([2024?]a) e da ANEEL (2025).

### 6.6 Alternativas testadas

A Tabela 8 reúne o que foi testado na última etapa, inclusive o que não ajudou. O ponto de partida tinha WAPE de 8,07% em 1 km e de 21,89% em 200 m. Métodos diferentes chegam quase ao mesmo erro, sinal de que o limite está nos dados. O valor da última linha difere um pouco do resultado final porque, no teste, a rede foi treinada uma vez, e não três.

**Tabela 8 – Alternativas testadas na última etapa**

| Alternativa | WAPE em 1 km | WAPE em 200 m | Adotada? |
|---|---|---|---|
| Contornos das construções (Open Buildings v3) | 8,04% | 21,72% | Não: ganho muito pequeno |
| Ligações de energia de 2021 a 2023 juntas | 8,04% | 21,84% | Não: ganho muito pequeno |
| XGBoost no lugar do LightGBM | 8,10% | 21,36% | Não: piorou em 1 km |
| CatBoost no lugar do LightGBM | 8,66% | 22,06% | Não: piorou |
| LightGBM e XGBoost em média | 8,02% | 21,52% | Não: ganho muito pequeno |
| Repartição das ligações pelas construções | 7,75% | 21,79% | Sim |
| Rede neural sem a repartição | 8,32% | 24,80% | Não |
| Rede neural com a repartição | 7,82% | 22,96% | Sim, na média |
| Média das árvores e da rede neural | 7,56% | 22,07% | Sim: modelo final |

Fonte: elaborado pelo autor (2026), com dados do IBGE ([2024?]a) e da ANEEL (2025).

### 6.7 Distribuidora fora do treinamento

O cadastro muda de uma distribuidora para outra. Neste teste, todos os municípios de uma distribuidora saíram do treinamento (Tabela 9). Ele foi feito na quarta versão e não foi repetido na final.

**Tabela 9 – Erro com a distribuidora fora do treinamento, quarta versão**

| Distribuidora | Municípios | Erro no total | WAPE em 1 km |
|---|---|---|---|
| EDP | 11 | -1,0% | 8,1% |
| Elektro | 12 | -3,3% | 11,4% |

Fonte: elaborado pelo autor (2026), com dados do IBGE ([2024?]a) e da ANEEL (2025).

### 6.8 Evolução de 2016 a 2025

O método das datas foi conferido com os endereços dos Censos de 2010 e 2022 em 22 municípios (Figura 5). A diferença média entre a parcela estimada e a real de domicílios novos foi de 2,9 pontos percentuais em 12 anos. Piedade e Guarulhos tiveram os maiores desvios. Na Tabela 10, só a coluna do Censo 2022 é contagem; as outras são estimativas.

**Figura 5 – Parcela dos domicílios de 2022 que surgiu depois de 2010, real e estimada**

![Parcela dos domicílios de 2022 que surgiu depois de 2010, real e estimada](relatorios/figuras/evolucao.png)

Fonte: elaborado pelo autor (2026), com dados do IBGE ([2012?], [2024?]a) e da ANEEL (2025).

**Tabela 10 – Domicílios por ano nos municípios do aplicativo**

| Município | 2016 | 2020 | Censo 2022 | 2025 | Variação 2022-2025 | Origem da mudança |
|---|---|---|---|---|---|---|
| Bragança Paulista | 67.679 | 74.184 | 76.576 | 78.817 | +2,9% | Aproximada |
| Caraguatatuba | 74.127 | 80.535 | 85.234 | 90.053 | +5,7% | Datas |
| Caçapava | 35.511 | 38.519 | 40.000 | 42.033 | +5,1% | Datas |
| Cotia | 99.809 | 109.522 | 118.179 | 124.540 | +5,4% | Aproximada |
| Franca | 134.487 | 146.234 | 150.628 | 156.860 | +4,1% | Aproximada |
| Ibiúna | 36.881 | 42.194 | 47.175 | 51.729 | +9,7% | Aproximada |
| Pindamonhangaba | 59.357 | 65.221 | 68.240 | 72.051 | +5,6% | Datas |
| Registro | 21.861 | 24.566 | 25.705 | 27.246 | +6,0% | Datas |
| São José dos Campos | 255.801 | 273.243 | 281.246 | 290.017 | +3,1% | Datas |
| Taubaté | 118.462 | 129.017 | 132.952 | 138.370 | +4,1% | Datas |

Fonte: elaborado pelo autor (2026), com dados do IBGE ([2024?]a) e da ANEEL (2025).

## 7 Limitações

- **Prédios são subestimados.** Onde mais de 75% dos domicílios são apartamentos, o erro no total é de -16,2% nos municípios do aplicativo e de -15,2% na prova.
- **O erro por célula é alto.** A posição da ligação é a do poste, e as coordenadas do Censo também têm imprecisão. Use somas de 1 km² ou maiores.
- **O resultado depende dos dados da distribuidora.** Sem a BDGD, resta o modelo só de satélite, com WAPE de 18,2% em 1 km na prova.
- **A área rural é mais difícil.** Nela, o WAPE em 1 km foi de 27,6% na prova.
- **O Censo 2010 envelhece.** O modelo o usa para reconhecer áreas antigas de prédios, e bairros novos não aparecem nele.
- **A evolução depois de 2022 não foi conferida.** Não há contagem oficial posterior. Nos municípios com mudança aproximada, a qualidade da imagem também varia entre os anos: a estimativa salta de 2017 para 2018 em todos ao mesmo tempo.
- **Os mapas de construções terminam em 2023.** A mudança de 2024 e 2025 vem só das ligações de energia.
- **Domicílio não é ligação nem família.** A contagem inclui domicílios vagos e de uso ocasional, comuns no litoral.
- **A escolha do modelo usou os dez municípios do aplicativo.** Foram comparadas 42 variações ao longo das cinco versões. Por isso, a prova em municípios reservados é a medida mais confiável.
- **A abrangência é regional.** O estudo cobre só municípios paulistas. Outros estados exigem nova avaliação.

## 8 Como reproduzir

O código está em https://github.com/cesarmacieira/contagem-domicilios. O aplicativo usa estimativas já calculadas e precisa apenas de `requirements.txt`. Para refazer o estudo, use Python 3.12 e `requirements-treino.txt`. A rede neural precisa de placa de vídeo. Os dados ocupam dezenas de gigabytes.

### 8.1 Abrir o aplicativo

```bash
pip install -r requirements.txt
streamlit run app.py
```

### 8.2 Etapas do processamento

Cada etapa é um programa, executado nesta ordem (Quadro 4).

**Quadro 4 – Etapas do processamento**

| Ordem | Programa | O que faz |
|---|---|---|
| 1 | 01_obter_dados.py | Baixa as bases do IBGE e da ANEEL |
| 2 | 02_extrair_construcoes.py | Lê os mapas de construções na nuvem e soma os valores por célula |
| 3 | 02b_somar_ligacoes.py | Soma as ligações de energia por célula |
| 4 | 02c_repartir_ligacoes.py | Reparte as ligações pelas construções |
| 5 | 03_preparar_base.py | Junta tudo em uma linha por célula |
| 6 | 03b_treinar_rede.py | Treina a rede neural, com validação e prova |
| 7 | 04_treinar.py | Treina as árvores, combina os modelos e mede o erro |
| 8 | 05_evolucao.py | Calcula a evolução e grava os dados do aplicativo |
| 9 | 06_documentar.py | Gera as figuras, o relatório em PDF e o README |

Fonte: elaborado pelo autor (2026).

### 8.3 Testes

Os testes conferem a soma por célula, a sobreposição dos mapas, a repartição das ligações, as medidas de erro e a abertura de todas as páginas do aplicativo.

```bash
python -m pytest tests
```

### 8.4 Incluir um município

Acrescente o código do IBGE em `config.py` e em `paginas/painel.py` e refaça as etapas. O município precisa ficar a leste do meridiano 48° O, porque o piloto usa uma única projeção. É preciso ter a BDGD da distribuidora que o atende.

## 9 Conclusão

O piloto mostra que dados públicos permitem estimar domicílios em municípios que não participaram do treinamento, com WAPE de 8,4% em quadrados de 1 km. As ligações de energia são a informação que mais reduz o erro, e repartir essas ligações pelas construções melhora a posição da estimativa.

O resultado serve para localizar crescimento, comparar regiões e apoiar o planejamento em escala de bairro. Não substitui o Censo nem serve para contar domicílios em um endereço. O próximo ganho deve vir de dados mais precisos sobre prédios, como cadastros de ligações por endereço.

## Referências

AGÊNCIA NACIONAL DE ENERGIA ELÉTRICA (Brasil). **Base de Dados Geográfica da Distribuidora – BDGD**. Brasília, DF: ANEEL, 2025. Disponível em: https://dadosabertos.aneel.gov.br/dataset/base-de-dados-geografica-da-distribuidora-bdgd. Acesso em: 28 dez. 2026.

GOOGLE RESEARCH. **Open Buildings 2.5D Temporal Dataset**. [*S. l.*]: Google, [2024?]. Disponível em: https://sites.research.google/gr/open-buildings/temporal. Acesso em: 28 dez. 2026.

INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA. **Cadastro Nacional de Endereços para Fins Estatísticos**: Censo Demográfico 2010. Rio de Janeiro: IBGE, [2012?]. Disponível em: https://ftp.ibge.gov.br/Censos/Censo_Demografico_2010/Cadastro_Nacional_de_Enderecos_Fins_Estatisticos/. Acesso em: 28 dez. 2026.

INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA. **Cadastro Nacional de Endereços para Fins Estatísticos**: Censo Demográfico 2022. Rio de Janeiro: IBGE, [2024?]a. Disponível em: https://www.ibge.gov.br/estatisticas/sociais/populacao/38734-cadastro-nacional-de-enderecos-para-finsestatisticos.html. Acesso em: 28 dez. 2026.

INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA. **Censo Demográfico 2010**: resultados do universo: agregados por setores censitários. Rio de Janeiro: IBGE, 2011. Disponível em: https://ftp.ibge.gov.br/Censos/Censo_Demografico_2010/Resultados_do_Universo/. Acesso em: 28 dez. 2026.

INSTITUTO BRASILEIRO DE GEOGRAFIA E ESTATÍSTICA. **Malha de setores censitários**: Censo Demográfico 2022. Rio de Janeiro: IBGE, [2024?]b. Disponível em: https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/malhas_de_setores_censitarios__divisoes_intramunicipais/censo_2022/. Acesso em: 28 dez. 2026.

KE, Guolin *et al.* LightGBM: a highly efficient gradient boosting decision tree. *In*: ADVANCES IN NEURAL INFORMATION PROCESSING SYSTEMS, 30., 2017, Long Beach. **Proceedings** [...]. [*S. l.*]: Curran Associates, 2017. p. 3146-3154. Disponível em: https://proceedings.neurips.cc/paper/2017/file/6449f44a102fde848669bdd9eb6b76fa-Paper.pdf. Acesso em: 29 dez. 2026.

MENNIS, Jeremy. Generating surface models of population using dasymetric mapping. **The Professional Geographer**, [*s. l.*], v. 55, n. 1, p. 31-42, 2003. DOI: https://doi.org/10.1111/0033-0124.10042.

ROBERTS, David R. *et al.* Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. **Ecography**, [*s. l.*], v. 40, n. 8, p. 913-929, 2017. DOI: https://doi.org/10.1111/ecog.02881.

SIRKO, Wojciech *et al.* High-resolution building and road detection from Sentinel-2. **arXiv**, [*s. l.*], 2023. Disponível em: https://arxiv.org/abs/2310.11622. Acesso em: 29 dez. 2026.

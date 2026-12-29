# Contagem de domicílios por satélite (piloto)

Estima quantos domicílios há em cada quadrado de 200 m, a partir de imagens de satélite e das ligações de energia, e mostra a evolução de 2016 a 2025.
Usa só dados públicos. Cliente-alvo: Sabesp, que lançou um [desafio sobre o tema](https://pitsjc.org.br/sabesp/) em 2026.

## Resultados

### Prova em cidades fora do treino e das escolhas

Seis cidades não entram no treino da avaliação nem na escolha do modelo. São a melhor medida do que esperar em uma cidade nova.

| Medida em 2022 | Só satélite | Só somar as ligações de energia | 4ª versão | Versão atual |
|---|---|---|---|---|
| Erro no total | +4,7% | -1,6% | -1,1% | +0,5% |
| Erro no total, área rural | +11,7% | -16,3% | -3,8% | -0,3% |
| Erro típico em quadrados de 1 km | 18,2% | 10,2% | 9,1% | 8,4% |
| Erro típico em 1 km, área rural | 38,2% | 35,6% | 28,1% | 27,6% |
| Erro típico em células de 200 m | 37,9% | 29,7% | 25,5% | 25,3% |

São 582.155 domicílios. O intervalo de 95% do erro típico em 1 km vai de 7,8% a 9,2%; na 4ª versão, de 8,4% a 9,8%.

| Cidade | Censo 2022 | Estimado | Erro no total, 4ª versão | Erro no total, atual | Erro típico em 1 km, 4ª versão | Erro típico em 1 km, atual |
|---|---|---|---|---|---|---|
| Atibaia | 72.773 | 70.941 | -3,6% | -2,5% | 8,7% | 8,3% |
| Jacareí | 99.398 | 100.264 | -0,6% | +0,9% | 7,9% | 7,4% |
| Jundiaí | 180.451 | 184.867 | +0,9% | +2,4% | 8,5% | 8,0% |
| Limeira | 121.505 | 122.504 | -0,4% | +0,8% | 9,3% | 8,8% |
| São Roque | 36.313 | 38.776 | +5,6% | +6,8% | 12,1% | 11,9% |
| Ubatuba | 71.715 | 67.756 | -9,1% | -5,5% | 10,7% | 8,9% |

### Validação nas 10 cidades do app

Cada cidade foi estimada por modelos que não viram o Censo 2022 dela no treino. Todas as versões usam a mesma validação.

| Medida em 2022 | 1ª versão | 2ª versão | 3ª versão, só satélite | 4ª versão | Versão atual |
|---|---|---|---|---|---|
| Erro no total | -4,0% | 0,0% | -1,3% | -0,7% | +0,4% |
| Erro no total, área rural | -4,1% | +0,8% | +2,2% | -3,0% | +1,0% |
| Erro típico em quadrados de 1 km | 21,9% | 19,0% | 15,0% | 8,1% | 7,5% |
| Erro típico em 1 km, área rural | 36,0% | 36,7% | 35,8% | 27,1% | 27,5% |
| Erro típico em células de 200 m | 37,4% | 34,6% | 32,1% | 21,9% | 22,1% |

São 1.015.395 domicílios. O intervalo de 95% do erro típico em 1 km vai de 7,1% a 8,0%.

| Cidade | Censo 2022 | Estimado | Erro no total, 4ª versão | Erro no total, atual | Erro típico em 1 km, 4ª versão | Erro típico em 1 km, atual |
|---|---|---|---|---|---|---|
| Bragança Paulista | 76.299 | 75.798 | 0,0% | -0,7% | 9,4% | 9,5% |
| Caraguatatuba | 81.662 | 75.862 | -7,8% | -7,1% | 9,0% | 8,1% |
| Caçapava | 39.881 | 41.698 | +1,9% | +4,6% | 6,9% | 7,6% |
| Cotia | 114.683 | 119.537 | +0,6% | +4,2% | 12,5% | 11,5% |
| Franca | 150.506 | 150.621 | 0,0% | +0,1% | 6,8% | 5,8% |
| Ibiúna | 46.759 | 50.618 | +6,3% | +8,3% | 14,7% | 14,5% |
| Pindamonhangaba | 67.928 | 67.956 | -0,8% | 0,0% | 6,5% | 6,3% |
| Registro | 25.637 | 24.776 | -5,0% | -3,4% | 9,4% | 10,1% |
| São José dos Campos | 280.555 | 283.118 | -0,2% | +0,9% | 6,5% | 5,8% |
| Taubaté | 131.485 | 129.749 | -1,7% | -1,3% | 6,2% | 5,9% |

| Tipo de célula, erro no total | 3ª versão | 4ª versão | Versão atual | Atual, 6 cidades da prova |
|---|---|---|---|---|
| Só casas | +3,5% | +1,0% | +1,9% | +2,3% |
| Até 25% de apartamentos | -1,0% | +0,6% | +1,1% | +2,9% |
| 25% a 75% | -17,4% | -7,0% | -5,2% | -8,1% |
| Mais de 75% | -32,5% | -17,1% | -16,2% | -15,2% |

**O que piorou em relação à 4ª versão, no erro típico em 1 km:** Bragança Paulista (9,4% para 9,5%), Caçapava (6,9% para 7,6%), Registro (9,4% para 10,1%).

O erro típico é a soma dos erros absolutos dividida pelo total de domicílios. Detalhes em `relatorios/avaliacao.json`.

### Tudo o que foi testado nesta versão

Erro típico nas 10 cidades do app. O ponto de partida, a 4ª versão refeita no mesmo teste, tinha 8,07% em 1 km e 21,89% em 200 m.

| Alternativa | 1 km | 200 m | Entrou? |
|---|---|---|---|
| Contornos das construções (Open Buildings v3) | 8,04% | 21,72% | Não, ganho dentro do ruído |
| Ligações de energia de 2021 a 2023 juntas | 8,04% | 21,84% | Não, ganho dentro do ruído |
| XGBoost no lugar do LightGBM | 8,10% | 21,36% | Não |
| CatBoost no lugar do LightGBM | 8,66% | 22,06% | Não, piorou |
| LightGBM e XGBoost em média | 8,02% | 21,52% | Não, ganho dentro do ruído |
| Repartir as ligações de cada poste pelas construções em volta | 7,75% | 21,79% | **Sim** |
| Rede neural sem a repartição das ligações | 8,32% | 24,80% | Não |
| Rede neural com a repartição das ligações | 7,82% | 22,96% | **Sim, na média** |
| Média dos modelos de árvores e da rede (teste) | 7,56% | 22,07% | **Versão atual** |

Os métodos diferentes param perto do mesmo erro. O que resta vem dos dados: posição aproximada das ligações, prédios altos e domicílios sem ligação própria.
A versão final treina a rede três vezes e usa a média, por isso o número da validação acima difere um pouco do teste.

### Distribuidora de energia fora do treino, medido na 4ª versão

O cadastro muda de uma distribuidora para outra. Neste teste, todas as cidades de uma distribuidora saem do treino. Ele não foi repetido na versão atual.

| Distribuidora | Cidades | Erro no total | Erro típico em 1 km | Só somar as ligações, 1 km |
|---|---|---|---|---|
| EDP | 11 | -1,0% | 8,1% | 9,8% |
| Elektro | 12 | -3,3% | 11,4% | 13,3% |

## Evolução de 2016 a 2025

A série parte da contagem real do Censo 2022 e soma ou tira a mudança estimada. Só 2022 é contagem; os outros anos são estimativa.

- **Datas das ligações** (Caraguatatuba, Caçapava, Pindamonhangaba, Registro, São José dos Campos, Taubaté): EDP e Elektro guardam a data da primeira ligação de cada unidade. Conferido com os endereços dos Censos de 2010 e 2022 em 22 cidades, o crescimento estimado ficou em média a 2,9 pontos percentuais do real, em 12 anos. O maior desvio foi em Piedade e Guarulhos.
- **Aproximado** (Bragança Paulista, Cotia, Franca, Ibiúna): as outras distribuidoras refazem a data quando troca o titular. Até 2022 a mudança vem do satélite; depois, do total de ligações com consumo na cidade. Não foi conferido.

| Cidade | 2016 | Censo 2022 | 2025 | Método |
|---|---|---|---|---|
| Bragança Paulista | 67.679 | 76.576 | 78.817 | aproximado |
| Caraguatatuba | 74.127 | 85.234 | 90.053 | datas das ligações |
| Caçapava | 35.511 | 40.000 | 42.033 | datas das ligações |
| Cotia | 99.809 | 118.179 | 124.540 | aproximado |
| Franca | 134.487 | 150.628 | 156.860 | aproximado |
| Ibiúna | 36.881 | 47.175 | 51.729 | aproximado |
| Pindamonhangaba | 59.357 | 68.240 | 72.051 | datas das ligações |
| Registro | 21.861 | 25.705 | 27.246 | datas das ligações |
| São José dos Campos | 255.801 | 281.246 | 290.017 | datas das ligações |
| Taubaté | 118.462 | 132.952 | 138.370 | datas das ligações |

## Rodar o app

Na pasta do projeto, com o ambiente compartilhado um nível acima:

```powershell
..\.venv\Scripts\python.exe -m streamlit run app.py
```

Em outra máquina, crie um ambiente Python 3.12 e instale `requirements.txt`. O app usa estimativas já calculadas e não baixa nada além do mapa de fundo.

## Refazer tudo

Ative o ambiente do projeto, `contagem-domicilios\.venv`, que tem `requirements-treino.txt`. Só a rede neural precisa de placa de vídeo.

| Etapa | Comando | O que faz |
|---|---|---|
| 1 | `python 01_obter_dados.py` | Baixa do IBGE os endereços do Censo 2022, a malha de setores e o Censo 2010 por setor e por endereço, e da ANEEL as ligações de energia (8 GB de 2022 e cerca de 6 GB por ano de 2023 a 2025) |
| 2 | `python 02_extrair_construcoes.py` | Lê os mapas do Google direto da nuvem e guarda só as somas por célula. Demora cerca de uma hora e pode ser retomada |
| 2b | `python 02b_somar_ligacoes.py` | Soma as ligações de energia por célula, em cerca de 2 minutos |
| 2c | `python 02c_repartir_ligacoes.py` | Guarda os mapas em 4 m (cerca de 10 GB) e reparte as ligações pelas construções em volta |
| 3 | `python 03_preparar_base.py` | Junta mapas, endereços e ligações na mesma grade |
| 3b | `python 03b_treinar_rede.py` | Treina a rede neural, com a validação e a prova. Pode ser retomada |
| 4 | `python 04_treinar.py` | Valida por cidade, mede e grava `modelos/` e `relatorios/` |
| 5 | `python 05_evolucao.py` | Calcula a evolução até 2025 e grava os dados do app. |
| Testes | `python -m pytest tests` | Soma por célula, sobreposição de mapas, medidas e abertura do app |

Para incluir uma cidade, acrescente o código do IBGE em `config.py` e em `app.py`. Ela precisa ficar a leste do meridiano 48° O,
porque o piloto usa uma única projeção.

## Como funciona

1. O Google publica, por ano, a presença de construções, a altura e a contagem fracionada, estimadas de imagens Sentinel-2.
2. Os valores são somados em células de 200 m, com os quadrados de 600 m e de 1 km em volta como contexto. O Censo 2010 por setor é repartido nas mesmas células pela área construída.
3. Um modelo LightGBM (Poisson) aprende a relação entre construções e domicílios particulares do Censo 2022.
4. Outros dois modelos LightGBM partem das ligações residenciais de cada célula e aprendem a corrigi-las com os mapas e o Censo 2010. Antes, as ligações de cada poste são repartidas pelas construções em volta.
5. Uma rede neural lê os mapas de 4 m, os postes e os mesmos atributos. A média dela com os dois modelos é a estimativa de 2022.
6. A evolução parte do Censo 2022, como descrito acima.

A regra simples, usada como comparação, multiplica as construções contadas pelo Google por um fator fixo.

## Limites

- **Prédios ainda são subestimados, mas menos.** Onde mais de 75% dos domicílios são apartamentos, o erro no total é de -16,2% nas cidades do app e de -15,2% na prova. Na versão só de satélite, era de -32,5% nas cidades do app.
- **Depende das distribuidoras.** Cidade nova exige a BDGD da distribuidora que a atende. Sem ela, vale o modelo só de satélite, com erro típico de 18,2% em 1 km na prova.
- **O Censo 2010 envelhece.** Bairros novos não aparecem nele, e o modelo depende dele para reconhecer áreas de prédios.
- **A evolução depois de 2022 não foi conferida.** Não há Censo depois dele. Nas cidades marcadas como aproximado, a imagem de satélite também muda de qualidade entre os anos: a estimativa salta de 2017 para 2018 em todas ao mesmo tempo.
- **O erro por célula é alto.** Use somas de 1 km² ou mais.
- O Censo inclui domicílios vagos e de uso ocasional, comuns em Caraguatatuba e Ibiúna. O modelo conta domicílios, não ligações ativas nem moradores.
- O tipo de modelo foi escolhido comparando variações nas mesmas dez cidades: quatro na primeira versão e seis na segunda. Na terceira foram onze, na quarta, oito, e na atual, treze, contando os pesos da média. Por isso a prova final usa cidades que ficaram fora de todas essas escolhas, e o erro nela é maior que o da validação.
- Os mapas do Google terminam em 2023. Os anos de 2024 e 2025 vêm só das ligações de energia.

## Dados e licenças

| Base | Uso | Licença |
|---|---|---|
| [Open Buildings 2.5D Temporal](https://sites.research.google/gr/open-buildings/temporal), Google | Atributos do modelo | CC BY 4.0 ou ODbL 1.0, à escolha. Contém dados Copernicus Sentinel 2016-2023 |
| [CNEFE do Censo 2022](https://www.ibge.gov.br/estatisticas/sociais/populacao/38734-cadastro-nacional-de-enderecos-para-finsestatisticos.html), IBGE | Contagem real de domicílios | Arquivos públicos do IBGE; cite a fonte |
| [Censo 2010 por setor](https://ftp.ibge.gov.br/Censos/Censo_Demografico_2010/Resultados_do_Universo/Agregados_por_Setores_Censitarios/), IBGE | Domicílios e apartamentos de 2010 | Arquivos públicos do IBGE; cite a fonte |
| [CNEFE do Censo 2010](https://ftp.ibge.gov.br/Censos/Censo_Demografico_2010/Cadastro_Nacional_de_Enderecos_Fins_Estatisticos/), IBGE | Endereços de 2010 somados por setor | Arquivos públicos do IBGE; cite a fonte |
| [BDGD de 2022 a 2025](https://dadosabertos.aneel.gov.br/dataset/base-de-dados-geografica-da-distribuidora-bdgd), ANEEL | Ligações de energia por poste e transformador | ODbL 1.0: uso comercial permitido, com crédito. Uma base derivada que se torne pública deve manter a mesma licença |
| [Malha de setores do Censo 2022](https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/malhas_de_setores_censitarios__divisoes_intramunicipais/censo_2022/), IBGE | Limites e área urbana ou rural | Arquivos públicos do IBGE; cite a fonte |

As estimativas em `modelos/celulas.parquet` derivam da BDGD e são distribuídas sob a [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).

O mapa de fundo é o [OpenFreeMap](https://openfreemap.org/), com dados do OpenStreetMap. Ele permite uso comercial sem chave e exige os créditos, que já aparecem no mapa. Não há garantia de disponibilidade: para um contrato com nível de serviço, hospede os mapas ou contrate um provedor.
O CNEFE traz endereços. O app publica só somas por célula, mas uma célula rural pode ter um único domicílio.

## Publicar no Streamlit Community Cloud

1. Suba esta pasta para um repositório no GitHub. O `.gitignore` já deixa de fora os dados brutos.
2. Em share.streamlit.io, entre com a conta do GitHub dona do repositório e clique em **Create app**.
3. Escolha o repositório, o ramo `main` e o arquivo `app.py`. Em **Advanced settings**, escolha Python 3.12. O app não usa segredos.
4. O app de um repositório público fica aberto a qualquer pessoa com o link.

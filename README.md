<div align="center">

# Estratificação Municipal de Risco das Condições Crônicas Sensíveis à Atenção Primária no Brasil

**Estrutura espacial, predição e direcionamento do cuidado digital no SUS, com dados públicos dos 5.570 municípios entre 2015 e 2023.**

![Python](https://img.shields.io/badge/Python-3.11_a_3.13-3776AB?logo=python&logoColor=white)
![Dados](https://img.shields.io/badge/Dados-DATASUS%2C_IBGE_e_ANS-2E7D32)
![Licença](https://img.shields.io/badge/Licen%C3%A7a-MIT-green)

</div>

---

## Sumário

- [Visão geral](#visão-geral)
- [Metodologia](#metodologia)
- [Resultados](#resultados)
- [Interpretabilidade](#interpretabilidade)
- [Como executar](#como-executar)
- [Dados](#dados)
- [Artigo](#artigo)
- [Fluxo de contribuição](#fluxo-de-contribuição)
- [Licença](#licença)

---

## Visão geral

Este repositório contém o fluxo completo de dados, análise e modelagem de um estudo sobre a carga municipal de quatro condições crônicas sensíveis à atenção primária no Sistema Único de Saúde (SUS): insuficiência cardíaca (CID-10 I50), diabetes (E10–E14), hipertensão (I10–I13, I15) e DPOC (J44). O painel cobre os 5.570 municípios brasileiros entre 2015 e 2023, com 4.339.630 internações (SIH) e 1.750.573 óbitos (SIM), e reproduz exatamente os totais oficiais do TabNet/DATASUS.

O estudo se concentra em:

- painel municipal validado, com 28 verificações de qualidade dos dados;
- razões observado/esperado padronizadas por idade e suavizadas por Bayes empírico;
- autocorrelação espacial (Moran global e LISA) com controle da taxa de falsas descobertas;
- predição do risco do ano seguinte com persistência, mínimos quadrados ordinários (MQO) e um conjunto de perceptrons multicamadas (MLP) implementado em NumPy, com validação temporal e validação que deixa uma região de fora;
- intervalos de confiança por *bootstrap* de municípios e por blocos espaciais;
- teste retrospectivo de 2023 com sete estratégias de alocação de um programa de monitoramento digital, incluindo cotas estaduais e um desfecho de óbitos como indicador de necessidade.

## Metodologia

![Fluxo metodológico](assets/methodology_flowchart.png)

## Resultados

O MQO melhora a persistência em R², mas não em internações evitadas: o ganho operacional vem de priorizar, e a taxa atual já captura esse ganho.

| Modelo | R² (teste 2022–2023) | R² ponderado | AUC (quartil superior) | D² de Poisson | Internações evitadas, 30% de cobertura |
|---|---|---|---|---|---|
| **Persistência** | 0,634 | 0,718 | 0,918 | 0,795 | 24.898 |
| **MQO** | 0,683 | 0,752 | 0,928 (logístico) | 0,792 | 24.958 |
| **Conjunto de MLPs** | 0,678 | 0,719 | 0,928 | 0,747 | 24.671 |
| **Gradient boosting (LightGBM)** | 0,700 | 0,763 | 0,929 | 0,812 | 24.952 |
| **Uniforme** | – | – | – | – | 14.591 |

- A carga é espacialmente agrupada em todos os anos (Moran médio de 0,295; 82 municípios alto-alto após correção da FDR).
- Com 30% da população coberta, priorizar evita 1,71 vez mais internações que a alocação uniforme (1,65 sem os 166 municípios marcados para auditoria).
- A diferença de R² entre MLP e MQO fica entre −0,016 e 0,009 com reamostragem por municípios, por 150 aglomerados espaciais e pelas 27 UFs.
- O gradient boosting teve as melhores estimativas pontuais, mas a diferença para o MQO (0,016; IC −0,002 a 0,042) não foi estatisticamente detectável, e seu ranking evitou o mesmo número de internações que a persistência.
- Na escala das contagens, o MQO supera a persistência nos municípios com menos de 20 mil habitantes e perde nos com mais de 100 mil.

Figuras em [`results/figures/`](results/figures), tabelas em [`results/tables/`](results/tables) e saídas das reanálises em [`results/analyses/`](results/analyses).

## Interpretabilidade

O modelo de referência é linear, de modo que cada coeficiente padronizado do MQO mostra a contribuição de um preditor. Os de maior peso são:

- a razão de internação suavizada atual (0,983 por desvio padrão);
- a razão do ano anterior (0,168);
- a defasagem espacial, média dos vizinhos (0,050), positiva também com *bootstrap* por blocos espaciais.

A razão atual e a taxa bruta de internação são fortemente correlacionadas (r = 0,948), e seus coeficientes individuais devem ser lidos em conjunto. A cobertura de planos privados tem coeficiente negativo, compatível com a leitura de que parte do sinal das internações públicas reflete acesso ao SUS, e não apenas doença.

## Como executar

```bash
git clone https://github.com/ayslans/sus-chronic-acsc-risk-stratification.git
cd sus-chronic-acsc-risk-stratification
pip install -r requirements.txt
python src/datasus_pipeline/extracao_cronicos.py CE 2015 2023
jupyter lab notebooks
```

- Python 3.11 a 3.13 (o PySUS falha no 3.14 no Windows).
- A rede MLP usa a biblioteca acadêmica *MLP from scratch* (UFSC), que não é distribuída aqui. Coloque-a em `rna_mlp/mlp_neural_network-main/` (origem: https://codigos.ufsc.br/medeiros.jose/rede-neural-mlp).
- Ordem dos notebooks: `02_brasil_cronicos_mlp` (painel e features), depois `00_validacao`. O `01` (Ceará) é independente.
- Reanálises da revisão: `python src/analysis/reanalysis.py . results/analyses/reanalysis.json`; o mesmo vale para `rev45.py` e `rev6.py`.
- Testes: `python -m pytest -q`.

## Dados

Todos os dados são públicos e são baixados pelo próprio fluxo (ver [`data/README.md`](data/README.md)):

- SIH-RD e SIM-DO, microdados do DATASUS: https://datasus.saude.gov.br/transferencia-de-arquivos/
- TabNet, para validação dos totais: https://datasus.saude.gov.br/informacoes-de-saude-tabnet/
- População, estrutura etária e malhas municipais, IBGE: https://sidra.ibge.gov.br/
- Beneficiários de planos de saúde, ANS (PDA-047): https://dados.gov.br/

Os microdados (cerca de 8 GB) não são versionados.

## Artigo

Manuscrito no formato IEEE Access, em revisão, com versões em inglês e em português:

- [`paper/artigo_en.pdf`](paper/artigo_en.pdf) e [`paper/artigo_ptbr.pdf`](paper/artigo_ptbr.pdf);
- fontes LaTeX em [`paper/latex/`](paper/latex);
- revisão por pares simulada e auditoria de referências em [`paper/revisao/`](paper/revisao).

*Municipal Risk Stratification of Chronic Ambulatory Care-Sensitive Conditions in Brazil: Spatial Structure, Prediction and Targeting of Digital Care.*

## Fluxo de contribuição

1. Crie uma branch a partir de `main`.
2. Abra um pull request com o que mudou, por quê e como foi verificado.

O Dependabot propõe atualizações semanais de pacotes e actions. O PR-Agent comenta a revisão nos pull requests quando o secret `OPENAI_KEY` está cadastrado; quem tem acesso ao repositório pode pedir outra com o comentário `/review`.

## Licença

Distribuído sob a [licença MIT](LICENSE).

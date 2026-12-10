# Decisão editorial: revisão por pares simulada (rodada 1)

- **Manuscrito:** *Spatially Structured and Predictable: Municipal Risk Stratification of Chronic Ambulatory Care-Sensitive Conditions in Brazil for Targeting Digital Care* (IEEE Access, versão de 10/12/2026, 18 páginas).
- **Skill:** academic-paper-reviewer, modo `full`, com cards confirmados pelo autor.

## Proveniência do painel

| Assento | Papel | Contexto | Viu relatórios de outros? | Família de modelo |
|---|---|---|---|---|
| EIC | Revisor de adequação à revista | Subagente próprio | Não | Claude (mesma família) |
| R1 | Metodologia | Subagente próprio | Não | Claude (mesma família) |
| R2 | Domínio | Subagente próprio | Não | Claude (mesma família) |
| R3 | Perspectiva | Subagente próprio | Não | Claude (mesma família) |
| DA | Advogado do diabo | Subagente próprio | Não | Claude (mesma família) |

- **Separação de papéis:** sim. **Contextos separados:** sim. **Cegos aos pares:** sim.
- **Modelo, provedor e revisor humano distintos:** não.
- **Aviso de erro correlacionado:** os cinco assentos usam a mesma família de modelo. Concordâncias entre eles não são evidência independente e podem compartilhar os mesmos vieses.
- **Etapas da skill que não rodaram:** os verificadores do contrato de sprint (`check_phase_conformance.py`, `check_panel_synthesis.py`), o artefato tipado de proveniência e os anexos automáticos (checagem de siglas, de referências sugeridas e de afirmações dos revisores). Esses scripts precisam de Python no ambiente do app, e os terminais estavam indisponíveis. A síntese abaixo se baseia apenas nos cinco relatórios.
- **Calibração:** `NOT_CALIBRATED`.

## Decisão

### Revisão maior (Major Revision)

## Questões que bloqueiam o aceite (3)

| Ref. | Questão | Revisores | Âncora | Item do roteiro |
|---|---|---|---|---|
| B1 | O modelo recomendado para uso operacional (MQO) não foi avaliado em classificação, calibração, backtest nem projeção 2024; todas essas análises usam a MLP | EIC W2, R1 W4, DA M3 | texto: §VI-A "we therefore propose it as the reference for operational use" | REV-1 |
| B2 | O ganho de priorizar (1,69 vez a distribuição uniforme; 95% do oráculo) inclui municípios marcados para auditoria, que dominam o topo do ranking (8 de 10; 154 do quartil superior) | EIC W3, R1 W5, R3 W4, DA M2, R2 W4 | texto: §IV-H "64 of the top 100 and 154 of the 1,392" | REV-2 |
| B3 | A comparação realista é com a persistência (prática atual do gestor), não com a distribuição uniforme; no backtest, a persistência evitou um pouco mais internações que a MLP, e as diferenças de AUC e F1 não têm IC | EIC W1, DA M1, DA M4, R1 W6 | tabela: Tab. 12, Persistence 24.898 contra MLP national 24.671 a 30% | REV-3 |

## Resumo dos revisores

| Revisor | Identidade | Recomendação | Confiança |
|---|---|---|---|
| EIC | Editor associado, IEEE Access (informática em saúde) | Major | 4 |
| R1 | Bioestatístico, modelos preditivos com dados em painel e espaciais | Major | 4 |
| R2 | Pesquisador de ICSAP e da Estratégia Saúde da Família | Major | 4 |
| R3 | Pesquisador de saúde digital e equidade algorítmica | Major | 3 |
| DA | Assento adversarial fixo | Sem recomendação; nenhum CRÍTICO, 7 MAIORES | Por item |

## Análise de consenso

**[CONSENSO-4] Os quatro revisores com recomendação concordam:**
1. **Pontos fortes:** validação dos dados (totais idênticos ao TabNet), desenho contra vazamento e relato honesto de que a MLP não supera o MQO (EIC S2–S3, R1 S1–S4, R2 S1, R3 S2; DA, observações).
2. **Municípios marcados para auditoria:** precisam ser tratados no backtest (EIC W3, R1 W5, R2 W4, R3 W4).

**[CONSENSO-3] Três revisores concordam; o quarto não trata do ponto:**
1. **Internação SUS como proxy de necessidade:** o indicador também mede acesso e oferta de leitos, e o oráculo e o desfecho usam o mesmo proxy. Faltam oferta (CNES), cobertura de APS e plano de saúde anual (R1 W1, R2 W2–W3, R3 W1; também DA M6). O EIC não trata do ponto.
2. **MQO fora das análises operacionais:** EIC W2, R1 W4 e DA M3. R2 e R3 não tratam do ponto.

**Apontados por um ou dois revisores (sem consenso, mas fundamentados):**
- **Bootstrap:** ignora a dependência espacial (R1 W2).
- **Avaliação:** feita contra a razão suavizada, não contra as internações observadas (R1 W3).
- **Códigos CID:** não coincidem com a Lista Brasileira (Portaria SAS/MS 221/2008) (R2 W1). R2 declarou que citou de memória a lista de códigos da Portaria; é preciso conferir no texto oficial.
- **RR único:** o mesmo RR para as quatro condições afeta o ranking quando o perfil de condições varia entre municípios (R3 W2, R2 W7).
- **Viabilidade:** a unidade de implantação (paciente elegível, custo, conectividade) não foi considerada (R3 W3).
- **Sem árvores de decisão:** falta um modelo do tipo gradient boosting, e a conclusão de linearidade fica generalizada demais (EIC W4, DA M5).

## Pontos de divergência

**Divergência 1: o que são os municípios marcados para auditoria**
- **EIC, R1, R3 e DA:** tratam esses municípios como possíveis artefatos de registro que inflam o ganho.
- **R2 (W4):** um hospital dominante com internações curtas é típico de hospitais de pequeno porte; pode ser uso real e, nesse caso, esses municípios seriam os alvos mais claros.
- **Tipo:** divergência de existência.
- **Resolução:** nenhuma das duas leituras tem evidência suficiente no manuscrito. O roteiro exige as duas análises: backtest com e sem esses municípios (REV-2) e caracterização dos hospitais pelo CNES e por amostra de AIH. O texto não deve chamá-los de artefatos até essa verificação.

**Divergência 2: o custo da cota por UF**
- **Manuscrito e EIC:** tratam a cota como uma perda de eficiência de 3,6% a 8,2%.
- **DA:** a perda é medida no mesmo proxy enviesado pelo acesso, então a cota pode estar corrigindo um viés de medida.
- **Tipo:** divergência de direção.
- **Resolução:** sem resolução, e a dúvida fica registrada. Recalcular as estratégias com um desfecho menos dependente de acesso, como a razão de óbitos (REV-4), permite testar as duas leituras.

## Fundamentação da decisão

Os quatro revisores com recomendação indicaram revisão maior. O advogado do diabo não apontou nenhum problema crítico e reconheceu que a conclusão central, formulada de forma restrita ("o benefício depende mais da priorização que da complexidade do modelo"), é sustentada pelos dados. Por isso, rejeitar não se justifica.

Aceitar com revisão menor também não se sustenta, por três razões convergentes:
- **Coerência interna:** o modelo recomendado não foi testado no uso proposto (B1).
- **Peso do topo do ranking:** o número principal de alocação inclui municípios cuja natureza ainda é incerta (B2).
- **Comparador:** a comparação com a distribuição uniforme exagera o valor do modelo frente à prática atual (B3).

Todas são corrigíveis com dados que o projeto já tem: o painel e o arquivo de features do Brasil estão disponíveis localmente. A natureza das correções é de nova análise, e não só de texto.

Os demais pontos (proxy de necessidade, bootstrap espacial, avaliação contra contagens, códigos da lista, RR por condição) fortalecem o artigo, mas não bloqueiam o aceite se forem tratados como análise de sensibilidade ou como limitação.

## Roteiro de revisão (ordem da fonte, sem ranking)

| Item | Ação | Origem | Tipo |
|---|---|---|---|
| REV-1 | Incluir o MQO em classificação (AUC, F1, calibração), backtest, valores evitados e projeção 2024 | EIC W2, R1 W4, DA M3 | Nova análise |
| REV-2 | Refazer o backtest e o ganho sobre a distribuição uniforme sem os 166 municípios de auditoria; definir todos os critérios de marcação; caracterizar os hospitais (CNES, amostra de AIH) | EIC W3, R1 W5, R2 W4, R3 W4, DA M2 | Nova análise |
| REV-3 | Usar a persistência como comparador principal; reportar o incremento do MQO e da MLP sobre ela com IC (incluindo AUC e F1, com limiar comparável) | EIC W1, DA M1, DA M4, R1 W6 | Nova análise e texto |
| REV-4 | Testar alvos ou escores menos dependentes de acesso (razão de óbitos, composto); incluir leitos (CNES), cobertura de APS e série anual de planos (ANS) como preditores ou estratos; reportar cobertura por tercil de planos e por porte municipal | R1 W1, R2 W2–W3, R3 W1, R3 W5, DA M6 | Nova análise |
| REV-5 | Usar bootstrap por blocos espaciais (região de saúde ou microrregião) e checar se o empate MQO–MLP e o IC da defasagem espacial se mantêm | R1 W2 | Nova análise |
| REV-6 | Avaliar contra internações observadas (desvio de Poisson com offset E) e estratificar por porte | R1 W3 | Nova análise |
| REV-7 | Conferir os códigos na Portaria 221/2008; tabela de concordância; sensibilidade com a lista exata; cenário de RR por condição e backtest só com IC | R2 W1, R2 W7, R3 W2 | Verificação e nova análise |
| REV-8 | Incluir um modelo de gradient boosting ou rebaixar "close to linear" para "sem evidência de ganho" | EIC W4, DA M5 | Nova análise ou texto |
| REV-9 | Discutir unidade de implantação (pacientes elegíveis, custo, conectividade), governança (manipulação do indicador, retroalimentação) e a decisão de nomear municípios na Tabela 13 | R3 W3, R3 W6 | Texto |
| REV-10 | Correções menores: p ≤ 0,001 e 9.999 permutações no LISA; I de Moran com Bayes empírico (Assunção–Reis); hold-out temporal para early stopping; colinearidade (retirar a taxa bruta ou usar ridge); suposições do Bayes empírico; cobertura do SIM e causas mal definidas; contexto PNAB 2017 e Previne Brasil; conciliar os 417 óbitos e os valores 0,678 e 0,681; "within every region" (Centro-Oeste 0,119); legenda da Fig. 5 (sem FDR); termo "risk"; data da lista (2008); título; extensão (de 12 a 14 páginas, com material suplementar) | R1 W7–W10, R2 W5–W6, EIC W5–W7, DA m1–m5 | Texto e pequenas análises |

## Situação dos itens bloqueantes (10/12/2026)

Reanálise com `src/analysis/reanalysis.py`, a partir de `data/features/brasil/features.parquet`. A reanálise reproduziu os números originais: R² de 0,634, 0,683 e 0,678; backtest idêntico. Resultados em `results/analyses/reanalysis.json`.

- **REV-1 (resolvido):** o MQO entrou no backtest, e uma regressão logística equivalente entrou na classificação. MQO nacional evitou 12.547, 24.958 e 34.186 internações; a logística teve AUC de 0,928, F1 de 0,736 com o próprio limiar (0,34) e calibração pior que a MLP (Brier 0,093 contra 0,087; erro médio por decil 0,048 contra 0,007). A conclusão agora propõe o MQO para ranquear e a MLP quando forem necessárias probabilidades calibradas. A projeção 2024 continua só com a MLP.
- **REV-2 (resolvido):** os municípios marcados respondem por 17% a 19% das internações evitadas com 10% de cobertura (4,9% na distribuição uniforme). Sem eles, a razão sobre a uniforme cai de 2,58 para 2,37 (10%) e de 1,71 para 1,65 (30%), e a ordem das estratégias não muda. A caracterização dos hospitais (CNES, amostra de AIH) segue pendente.
- **REV-3 (resolvido):** a persistência passou a ser o comparador principal. Ganhos sobre ela, com IC95% por bootstrap de municípios:
  - R²: MQO +0,049 (0,033 a 0,067); MLP +0,043 (0,022 a 0,066).
  - AUC: MQO +0,008; logística +0,010; MLP +0,009, todos com IC acima de zero.
  - F1 no ponto de operação pareado: MQO +0,007; MLP +0,013.
  - Backtest com 30% de cobertura: MQO +0,2% (−0,2% a 0,6%); MLP −0,9% (−2,1% a −0,1%).

  O resumo, as contribuições, a discussão e a conclusão foram reescritos: o ganho vem de priorizar, e ranquear pela taxa atual já captura esse ganho.

## Situação de REV-4 e REV-5 (10/12/2026)

Análise com `src/analysis/rev45.py`; resultados em `results/analyses/rev45.json` e nos logs `rev45_part1.log` e `rev45_part2.log`. Os R² de 0,634, 0,683 e 0,678 foram reproduzidos.

- **REV-5 (resolvido):** bootstrap por blocos espaciais, com 27 UFs e 150 aglomerados contíguos (k-means nos centroides, mediana de 35 municípios). Não havia código de região de saúde nem de microrregião nos dados locais. As conclusões não mudam:
  - Diferença de R² entre MLP e MQO: −0,017 a 0,009 (aglomerados) e −0,016 a 0,009 (UF). O empate se mantém.
  - Ganho do MQO sobre a persistência: 0,037 a 0,065 (aglomerados) e 0,038 a 0,066 (UF).
  - Ganho de AUC por UF: 0,005 a 0,010 (MQO) e 0,005 a 0,013 (MLP).
  - Backtest a 30% por UF: MQO contra persistência de −0,3% a 0,6%; MLP de −2,3% a −0,03%.
  - Defasagem espacial: 0,036 a 0,067 (aglomerados) e 0,031 a 0,063 (UF), sempre acima de zero. A cobertura de planos também segue negativa.
  - Texto alterado em métodos, robustez (tabela e texto), interpretabilidade e discussão.
- **REV-4 (resolvido em parte):**
  - A razão de óbitos (SIM) concorda pouco com a de internações. Em 2023, o Spearman foi de 0,13 entre as observadas e de 0,11 entre a internação prevista pelo MQO e o óbito observado. A sobreposição dos quartis superiores foi de 30%, perto dos 25% do acaso. O óbito é menos previsível: R² de 0,03 com a persistência e de 0,27 com o MQO.
  - Backtest a 30% (nova Tabela `tab:need`): o ranking por internações alcança 35,2% dos óbitos. O ranking por óbitos previstos chega a 41,2%, mas evita 24% menos internações. O composto mantém 96% das internações evitadas e alcança 39,3% dos óbitos.
  - Estratos: o ranking por internações cobre 24% da população no tercil mais alto de cobertura de planos, contra 44% nos dois tercis mais baixos. Cobre 16% nos municípios acima de 100 mil habitantes, contra 52% abaixo de 20 mil. A razão de óbitos é parecida entre os estratos. Nos municípios acima de 100 mil habitantes, o MQO não supera a persistência (0,652 contra 0,660).
  - **Pendente por falta de dados locais:** leitos (CNES), cobertura de APS e série anual da ANS. O arquivo da ANS é um retrato único. Essa ausência foi registrada nas limitações; incluir esses dados exige uma nova extração.
- **Efeito no tamanho:** o PDF passou de 19 para 20 páginas. O resumo não mudou.

## Situação de REV-6 (10/12/2026)

Análise com `src/analysis/rev6.py`; resultados em `results/analyses/rev6.json` e `results/analyses/rev6.log`. A contagem prevista é a razão prevista vezes as internações esperadas por idade no ano-alvo (E). O desvio de Poisson foi comparado com um modelo nulo que usa a razão nacional do treino.

- **Resolvido, e o resultado qualifica a conclusão principal.**
  - **Geral:** a fração do desvio de Poisson explicada (D²) foi de 0,795 na persistência, 0,792 no MQO e 0,747 na MLP. O MQO empata com a persistência: diferença no desvio médio de 0,10, IC −0,12 a 0,29.
  - **Municípios abaixo de 20 mil habitantes:** o MQO supera a persistência (desvio médio 0,24 menor, IC 0,14 a 0,34).
  - **Municípios acima de 100 mil habitantes** (44% das internações): a persistência supera o MQO (D² de 0,865 contra 0,832; IC da diferença de 1,7 a 8,0) e a MLP (0,700).
  - **Total de internações:** o MQO prevê 7,6% a menos que o observado e a MLP 8,0% a mais; a persistência erra por 0,2%. A falta do MQO aparece em todos os estratos (7% a 9%), o que sugere extrapolação da tendência e dos anos de pandemia. Isso não afeta o ranking, mas afeta o uso das contagens no orçamento.
- **Texto alterado:**
  - Métricas: definição do desvio e de D².
  - Resultados: novo parágrafo e nova Tabela `tab:count`.
  - Adequação ao domínio, utilidade prática (regra híbrida, sem teste), limitações, conclusão e TRIPOD.
- **Não feito:** ajustar um modelo diretamente nas contagens, com perda de Poisson e offset E. Isso foi registrado como limitação.
- **Tamanho:** o PDF continua com 20 páginas.

## Situação de REV-7 (10/12/2026)

Análise com `src/analysis/rev7.py`; resultados em `results/analyses/rev7.json` e `rev7.log`. As internações de 2022 e 2023 foram recontadas a partir dos arquivos brutos do SIH, com as mesmas regras do painel. A recontagem coincidiu com o painel em 98,7% dos municípios em 2023, e o total diferiu em 0,07%.

- **Portaria SAS/MS 221/2008:** texto lido em bvsms.saude.gov.br. A lista oficial tem 19 grupos; a proposta de Alfradique et al. (2009) tinha 20.
  - O manuscrito dizia que o Brasil adotou a lista em 2009. Agora diz 2008, com a Portaria citada.
  - A Portaria foi incluída nas referências (`portaria221`).
- **Concordância dos códigos (nova Tabela `tab:icd`a):**
  - Diabetes: E10–E14, igual ao grupo 13.
  - DPOC: J44, igual ao subgrupo 8.7. O grupo 8 completo teria 399.840 internações, contra 167.776.
  - Insuficiência cardíaca: a lista oficial inclui J81 (edema agudo de pulmão), com 40.220 internações a mais.
  - Hipertensão: a lista oficial tem só I10 e I11. O estudo incluiu I12, I13 e I15, com 26.893 internações a mais.
  - Diferença líquida: 1,4%.
- **Sensibilidade com a lista exata:**
  - Spearman das taxas municipais de 0,990 em 2023; 95,3% do quartil superior coincidem entre as duas definições.
  - Teste retrospectivo a 30%: MQO/uniforme de 1,70 (IC 1,65 a 1,74); MQO contra persistência de +0,1% (IC −0,2% a 0,7%).
- **RR por condição (`tab:icd`b):**
  - Só insuficiência cardíaca, com ρ = 0,85: MQO/uniforme de 2,17 com 10% e 1,61 com 30% (IC 1,55 a 1,67); MQO contra persistência de −0,2% (IC −1,4% a 0,7%).
  - Insuficiência cardíaca a 0,85 e demais condições a 0,95: 1,66 com 30% (IC 1,61 a 1,71); 0,0% (IC −0,6% a 0,5%).
  - As conclusões principais se mantêm.
- **Texto alterado (inglês e português):** introdução, revisão, condições, cenários de alocação, resultados (dois parágrafos e a tabela) e limitações.
- **Não feito:** refazer todo o painel, com padronização e suavização, usando a lista oficial. A sensibilidade usa contagens brutas e os mesmos escores.

## Situação de REV-8 (10/12/2026)

Análise com `src/analysis/rev8.py`; resultados em `results/analyses/rev8.json` e `rev8.log`. O LightGBM 4.7.0 foi instalado no ambiente `paper_orchestra` com autorização do usuário. Os hiperparâmetros foram fixados a priori: taxa de aprendizado 0,05, 31 folhas, mínimo de 50 linhas por folha, subamostragem de 80% e L2 = 1. O número de árvores saiu da parada antecipada nos mesmos 20% de validação da MLP, e o modelo final é a média de 5 sementes.

- **Regressão:** R² de 0,700, RMSE de 0,586 e R² ponderado de 0,763, as melhores estimativas pontuais. Ganho sobre a persistência de 0,065 (IC 0,035 a 0,105). A diferença para o MQO, de 0,016 (IC −0,002 a 0,042), não foi detectável.
- **Contagens:** D² de 0,812, o maior entre os modelos. Nos municípios acima de 100 mil habitantes, 0,862, contra 0,865 da persistência. O total previsto ficou 0,3% acima do observado.
- **Classificação:** AUC de 0,929 (ΔAUC sobre a persistência de 0,011, IC 0,008 a 0,014), F1 pareado de 0,749 e Brier de 0,089.
- **Teste retrospectivo a 30%:** 24.952 internações evitadas; contra a persistência, +0,05% (IC −0,7% a 0,7%).
- **Validação que deixa uma região de fora:** superou o MQO no Centro-Oeste, Nordeste, Norte e Sudeste, e ficou abaixo no Sul.
- **Importância:** a razão atual responde por 74% do ganho, a taxa bruta por 12% e a razão do ano anterior por 6%.
- **Texto alterado (inglês e português):**
  - A frase "close to linear" foi substituída por "sem evidência de que aprendizes não lineares melhorem a decisão de alocação".
  - Inclusões: nova subseção de método, linhas nas tabelas de hiperparâmetros, regressão, classificação e alocação, e parágrafos nos resultados.
  - Ajustes na discussão, nas limitações e na conclusão.
  - Novas referências, verificadas: Friedman (2001) e Ke et al. (2017).
- **Não feito:** sensibilidade do GBM ao ano de corte, IC próprio do R² do GBM e reescrita do resumo, que segue sem mencionar o GBM por causa do limite de palavras.

## Situação de REV-9 (10/12/2026)

REV-9 pedia só texto. Entrou uma nova subseção na discussão, "Deployment Unit and Governance" (em português, "Unidade de Implantação e Governança"), sem números novos nem referências novas.

- **Unidade de implantação:** o ranking escolhe municípios, mas o programa inscreve pacientes. A elegibilidade seguiria critérios clínicos como os do TIM-HF2 (hospitalização por insuficiência cardíaca no ano anterior). O texto declara que o número de elegíveis, o custo por paciente e a conectividade não foram medidos, e que as internações evitadas indicam onde atuar, sem ser estimativa de custo-efetividade.
- **Governança:**
  - Manipulação do indicador: três salvaguardas (marcações de auditoria, razão de óbitos e médias de vários anos).
  - Retroalimentação: manter os municípios cobertos até a avaliação, registrar a exposição ao programa e avaliar contra municípios não cobertos, por implantação escalonada.
- **Nomes na tabela dos dez maiores:** a escolha de mantê-los foi justificada pela transparência e pela reprodutibilidade, com a situação de auditoria ao lado. O texto recomenda verificar as listas operacionais com os municípios e considerar listas anonimizadas em relatórios públicos. A nota da tabela agora diz que uma razão alta não é julgamento da gestão local.
- **Decisão do autor:** se preferir anonimizar a tabela, basta trocar os nomes por códigos; o texto já prevê essa alternativa.

## Situação de REV-10 (10/12/2026)

Análises com `src/analysis/rev10.py`; resultados em `results/analyses/rev10.json` e `rev10.log`.

| Item | O que foi feito |
|---|---|
| p ≤ 0,001 e 9.999 permutações | Os valores p passaram a "≤ 0,001", o mínimo possível com 999 permutações. Com 9.999 permutações (implementação própria, que reproduziu o I global de 0,363), foram 543 municípios alto-alto com p < 0,05, e 130 alto-alto e 400 baixo-baixo após a FDR, contra 82 e 397. A contagem de 82 foi descrita como conservadora. |
| Moran com Bayes empírico (Assunção–Reis) | I de 0,363 (p ≤ 0,001), igual ao da razão suavizada. Incluído em métodos e resultados. |
| Hold-out temporal na parada antecipada | Com o ano-alvo de 2021 como validação, R² de 0,688 na MLP e 0,697 no GBM (contra 0,678 e 0,700). Na semente 5 da MLP houve overflow numérico no treino; a parada antecipada mantém os melhores pesos. |
| Colinearidade | Sem a taxa bruta, R² de 0,686, VIF da razão atual de 4,7 e todos os VIF abaixo de 9,3. Incluído na interpretabilidade. |
| Suposições do Bayes empírico | Explicitadas na padronização: Poisson, média a priori comum e ausência de estrutura espacial. |
| Cobertura do SIM e causas mal definidas | 5,4% dos óbitos em 2015–2023 com causa R00–R99, de 2,7% no Centro-Oeste a 7,2% no Norte. Incluído nas limitações. |
| PNAB 2017 e Previne Brasil | Portarias 2.436/2017 e 2.979/2019, conferidas em bvsms.saude.gov.br e incluídas nas referências. |
| 417 óbitos | São óbitos com residência codificada só no nível estadual (código XX0000). A explicação entrou na validação. |
| 0,678 e 0,681 | Já explicado na nota da Tabela de robustez (reajuste no fluxo de sensibilidade). |
| "Within every region" | Agora com a ressalva "ainda que fraca no Centro-Oeste" (índice de 0,119). |
| Legenda da Fig. 5 (LISA) | Agora diz "sem correção da FDR". |
| Termo "risk" | Definido no desfecho como a razão de internação municipal, não o risco individual. |
| Data da lista | Corrigida para 2008 no REV-7. |
| Título | Trocado por um título descritivo, sem o "Spatially Structured and Predictable". |
| Extensão (12 a 14 páginas) | Pendente. O artigo em inglês tem 22 páginas; a redução, com material suplementar, é a próxima tarefa. |

## Referências sugeridas pelos revisores

R2 e R3 sugeriram Portaria SAS/MS 221/2008, Purdy et al. (2009), Caminal et al. (2004), Busby et al. (2015), Castro et al. (2019, Lancet), Rajkomar et al. (2018) e TIC Saúde (CETIC.br). Os próprios revisores marcaram todas como "a verificar". A Portaria 221/2008 foi conferida e incluída no REV-7; as demais não foram conferidas nem incluídas.

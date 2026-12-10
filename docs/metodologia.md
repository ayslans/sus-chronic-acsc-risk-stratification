# Metodologia

## Pergunta

A carga de internações e óbitos por condições crônicas não-mentais sensíveis à atenção primária é espacialmente
estruturada e previsível no nível municipal? Quanto uma intervenção digital/agentic evitaria se fosse focalizada, e
a que custo de equidade entre regiões?

## Cadeia de hipóteses

Cada etapa só faz sentido se a anterior se confirmar.

| Etapa | Hipótese | Método |
|---|---|---|
| 1. Medir | há carga relevante e heterogênea | taxas brutas (CE); razão observado/esperado padronizada por idade (Brasil) |
| 2. Localizar | a carga não é espacialmente aleatória | Moran global por ano e por região; LISA (999 permutações, p < 0,05) |
| 3. Prever | o risco em t+1 é previsível com dados de t | MLP from scratch × persistência × MQO; validação temporal e fora da região |
| 4. Valorar | focalizar evita mais que distribuir | backtest 2023 e projeção 2024 sob hipóteses de cobertura e efeito |

## Dados

| Fonte | Uso | Acesso |
|---|---|---|
| SIH-RD (DATASUS) | internações: CID principal, idade, município de residência, óbito, valor, permanência | `pysus.ftp.sih(..., group="RD")`, espelho Parquet |
| SIM-DO (DATASUS) | óbitos por causa básica, idade, município de residência | `pysus.ftp.sim(...)` |
| IBGE SIDRA 6579 / 4709 | população municipal (estimativas + Censo 2022; 2023 interpolado) | API SIDRA |
| IBGE SIDRA 9514 | população por faixa etária e % 60+ (Censo 2022) | API SIDRA |
| IBGE malhas / localidades | polígonos municipais, nomes, UF, região | API servicodados |
| ANS PDA-047 | beneficiários de planos de assistência médica (retrato atual) | dados abertos |

Todas as colunas DATASUS são gravadas como texto para preservar zeros à esquerda (município, CID).

## Decisões metodológicas

- **Ano:** competência da AIH no SIH (evita perder internações de dezembro processadas no ano seguinte) e ano do
  óbito no SIM. O script R original usava o ano de `DT_INTER`.
- **Residência:** no Brasil, todos os arquivos são lidos juntos e cada evento conta para o município de residência,
  inclusive quando ocorreu em outra UF. No CE, residentes internados fora do estado não entram (limitação do recorte).
- **Óbito hospitalar:** `MORTE = '1'`. **Idade:** SIH `COD_IDADE` 4 = anos, 5 = 100+; SIM `IDADE` com 1º dígito
  4 = anos, 5 = 100+; menores de 1 ano = 0.
- **Padronização indireta (Brasil):** esperado = Σ taxa nacional por faixa (00–39, 40–49, …, 80+) e ano × população
  municipal por faixa, com a estrutura etária do Censo 2022 aplicada a todos os anos.
- **Bayes empírico global** por ano sobre a razão O/E, para estabilizar municípios pequenos (~1.200 com < 5 mil hab.).
- **Internação ≠ doença:** o SIH registra só o SUS. A cobertura de planos (ANS) entra como covariável e o óbito
  (SIM, universal) é lido como o desfecho mais limpo.
- **Vizinhança:** Queen sobre a malha do IBGE; municípios-ilha recebem o vizinho mais próximo (kNN, k = 1).

## Modelagem

- **Unidade:** município × ano t → alvo em t+1. Split temporal: alvos ≤ 2021 para treino, 2022–2023 para teste.
- **Features:** taxa ou razão O/E em t e t−1, defasagem espacial, óbito, letalidade, custo médio, permanência,
  perfil etário, composição por condição, cobertura de planos (Brasil), porte, tendência e indicador de pandemia.
  Sem dummies de região, para permitir a validação fora da região.
- **MLP (`rna_mlp/.../src`, só NumPy):** entrada → 32 ELU → 16 ELU → 1 (identidade/MSE para regressão; sigmoide com
  BCE fundida para classificação); inicialização He/Xavier; layout `(n_features, n_amostras)`; `StandardScaler` do
  projeto ajustado só no treino; early stopping externo (blocos de 10 épocas, paciência 10) em 20% do treino;
  ensemble de 5 seeds.
- **Baselines:** persistência (y<sub>t+1</sub> = y<sub>t</sub>) e MQO implementado em NumPy.
- **Métricas:** RMSE, MAE, R² (e R² ponderado pela população); accuracy, precision, recall, especificidade, F1 e
  AUC (Mann-Whitney). Limiar da classificação escolhido por F1 na validação.
- **Validação fora da região (Brasil):** treina em 4 regiões e testa na quinta.

## Cenários de impacto

- Cobertura c ∈ {10, 30, 50}% da população; o último município priorizado entra parcialmente, de modo que toda
  estratégia cubra exatamente c.
- Efeito RR ∈ {0,95; 0,90; 0,80} sobre as internações da população coberta. É **hipótese**, não estimativa: a
  ordem de grandeza vem de meta-análises de telemonitoramento em IC (ex.: Cochrane, Inglis et al., 2015, RR ≈ 0,7
  para internação por IC). **Verificar e citar a referência exata.**
- Estratégias: uniforme, persistência, MLP (ranking nacional), MLP com cota por UF e oráculo (teto ex post).
- Custo evitado = internações evitadas × custo médio da AIH no município.

## Limitações

Taxas brutas no CE; estrutura etária fixa (Censo 2022); Bayes empírico global, não espacial; cobertura de planos
como retrato atual; municípios com O/E > 10 a auditar (possível erro de registro); efeito da intervenção assumido;
IDHM e cobertura de APS ausentes.

# Lista de conferência manual: artigo IEEE Access

Arquivo conferido: `paper/artigo_en.pdf` (fonte em `paper/latex/access.tex`).
O texto foi redigido com auxílio de IA. Nada deve ser submetido antes da revisão humana de cada item abaixo.

## 1. Campos a preencher (marcados no PDF como `[INSERIR DADO: ...]`)

- [ ] Nomes completos, afiliações, e-mails e ORCID dos autores; autor correspondente.
- [ ] Nota de financiamento (`\tfootnote`).
- [ ] Sobrenome do primeiro autor no cabeçalho (`\markboth`).
- [ ] URL do repositório público e tag/commit (Dataset and Code Availability).
- [ ] Agradecimentos institucionais e declaração de uso de IA (sistema, versão e seções), exigida pela IEEE Access.
- [ ] Contribuições CRediT por autor.
- [ ] Declaração de ética: confirmar a dispensa (Resolução CNS 510/2016) ou o número de aprovação.
- [ ] Conflito de interesse.
- [ ] Biografias de todos os autores (obrigatórias na IEEE Access) e fotos, se houver.
- [ ] Palavras-chave no portal (mínimo 3, máximo 10).

## 2. Números a conferir contra as fontes

| Número no artigo | Onde aparece | Fonte para conferir |
|---|---|---|
| 5.570 municípios, 27 UFs, 2015 a 2023 | Resumo, I, III-A | `output/brasil/tables/resumo.json` |
| 4.339.630 internações; R$ 5,34 bi; 1.750.573 óbitos | Resumo, I, Tab. 6 | `resumo.json`; `carga_ano_grupo.csv` |
| Internações e óbitos por condição | Tab. 6 | `docs/resultados.md`; `carga_ano_grupo.csv` |
| 41,1% das internações por IC | IV-B | 1.784.731 / 4.339.630 |
| 14.535 de 4.356.940 registros de longa permanência | Resumo, III-B, Tab. 5 | `validacao/tables/validacao_resumo.json` (A3) |
| 393 mil registros do DF recuperados | III-B | `docs/resultados.md` (conferir se é total do SIH ou só das 4 condições) |
| TabNet: 3.613.761 (SIH) e 1.750.990 (SIM) | IV-A | A5; note que o total de óbitos do painel é 1.750.573 (diferença de 417, provavelmente residentes fora do recorte; confirmar) |
| 28 testes: 24 OK, 4 atenção | IV-A, Tab. 5 | `validacao_resumo.json` |
| 166 municípios a auditar (121 hospital dominante); 1.072 município-anos (346 municípios) com O/E > 5 | IV-A, Tab. 5 | B1, B4 |
| Razões O/E e cobertura de planos por região | IV-B, Fig. 4 | `brasil/tables/resumo.json` |
| Mediana 1,053; P75 1,672; 52,9% > 1; 78 > 5 | IV-B, Fig. 3 | calculado de `ranking_municipios.csv` pelo script de figuras |
| Moran por ano (0,256 a 0,333; média 0,295) | Resumo, IV-B, Tab. 7 | `moran_global_ano.csv` |
| Moran por região e por vizinhança | IV-B, Tab. 7 | `moran_regiao.csv`; D1 |
| LISA 511/916/41/118/3.984; FDR 82/397 | Resumo, IV-B, Fig. 5 | `resumo.json`; D2 |
| 27.850 linhas de treino | III-F, Tab. 2, TRIPOD, V-A | Confirmado em `data/features/brasil/features.parquet` (`src/analysis/ols_coef.py`) |
| Coeficientes padronizados do MQO, IC95% e VIF | IV-E, Tab. 11 | `results/analyses/ols_coef.json`, gerado por `src/analysis/ols_coef.py` (reproduz R² 0,683; bootstrap de 1.000 municípios, semente 42) |
| 11.140 linhas de teste; 2.786 positivos | III-A, Tab. 8 | `metricas_classificacao.csv` (tp+fn) |
| Regressão: RMSE, MAE, R², R² ponderado | Resumo, Tab. 8 | `metricas_regressao.csv` |
| IC95% de R² e da diferença MLP − MQO | Resumo, Tab. 8, Tab. 9 | D4 (1.000 reamostragens de municípios) |
| Sensibilidade (sem pandemia, sem auditar, cortes 2019/2020) | Tab. 9 | D3, E3. O valor 0,681 da MLP "principal" em D3 difere do ensemble 0,678; está explicado em nota |
| Alvo embaralhado 0,009 / −0,016 | Tab. 9 | E1 |
| Validação fora da região | Fig. 6 | `validacao_fora_da_regiao.csv` |
| Classificação (acurácia, precisão, recall, especificidade, F1, AUC) | Tab. 10 | `metricas_classificacao.csv` |
| AUC por percentil (0,928/0,937/0,959) | Tab. 10 | E4. O F1 da MLP em E4 (0,751) difere do principal (0,748) por ser outro ajuste; o artigo usa só as AUCs de E4 |
| Brier 0,087; erro de calibração 0,007 | Resumo, Fig. 7 | E2 |
| Matrizes de confusão | Fig. 8 | `metricas_classificacao.csv` |
| Backtest 2023 e razões 2,58/1,69/1,39; 94,4% a 97,9% do oráculo; custo da cota 8,2/4,0/3,6% | Resumo, Tab. 12, Fig. 9 | `cenarios_backtest_2023.csv`; razões calculadas pelo script |
| IC95% 1,64 a 1,74 da razão a 30% | IV-F | D4 |
| Cobertura por região (Sul 42%, Centro-Oeste 16%, Norte 20%) | IV-F, Fig. 9 | `cobertura_por_regiao_backtest.csv` |
| Valores evitados (R$ mi) e projeção 2024 | Tab. 14 | `cenarios_backtest_2023.csv`; `cenarios_projecao_2024.csv` |
| R$ 940 e R$ 1.620 por internação | IV-G | Calculado: custo evitado / internações evitadas a 10% |
| Mapa 2024 (926 > 1,75 etc.) e top 10 com auditoria (8 de 10; 64 de 100; 154 de 1.392) | IV-H, Fig. 10, Tab. 13 | `previsao_2024_municipios.csv` + B1 |
| Configuração da MLP (32-16 ELU, lr 0,05, lote 128, paciência 10, limiar médio 0,39) | Tab. 2 | `datasus_pipeline/modelagem.py`; notebook 02 |

## 3. Afirmações que dependem de interpretação

Revisadas em 10/12/2026 com o guia de redação científica da skill academic-paper (`academic_writing_style.md`: atenuação para interpretações causais a partir de dados ecológicos; `writing_quality_check.md`: termos vagos e ênfases). Cerca de 25 frases passaram de verbos fortes ("shows", "explains", "drives", "establishes", "is preferable") para formulações proporcionais à evidência ("is consistent with", "suggests", "may", "in the backtest"), e os resultados passaram ao tempo passado. Os fatos numéricos não foram atenuados. Ainda assim, confira:

- [ ] "O Sudeste interna menos pelo SUS em parte por usar planos": é associação, não causalidade.
- [ ] "Municípios priorizados têm menor valor médio por internação": inferido da razão custo/internação; não foi testado diretamente.
- [ ] "A estrutura espacial sugere um modelo de entrega regional": recomendação, não resultado.
- [ ] "Os clusters concentram-se no Sul, interior do Nordeste e partes do Norte e Centro-Oeste": leitura visual dos mapas (Figs. 5 e 10).
- [ ] O RR de 0,95/0,90/0,80 é hipótese. A justificativa no texto usa Inglis et al. (2015): telemonitoramento reduziu internações por IC (RR 0,71) e suporte telefônico (RR 0,85), mas nenhum dos dois reduziu internações por todas as causas (RR 0,95). Conferir se essa leitura está adequada ao seu argumento.
- [ ] O cenário aplica o efeito às quatro condições, embora a evidência seja de IC.
- [ ] A conexão com processamento de sinais em grafos (Moran como forma quadrática) é enquadramento teórico; conferir se a banca/editor do tópico espera isso.

## 4. Referências (60)

Auditadas em 10/12/2026 pela árvore de citações (2021 a 2026): ver `auditoria_referencias.md`. Todas as novas levam `[VERIFICAR QUARTIL JCR]`.

Todas foram conferidas por DOI no Crossref/PubMed ou, sem DOI, na página oficial do evento. Ainda assim, confira cada uma no PDF:

- [ ] Que cada referência sustenta exatamente a frase em que é citada (os resumos usados estão em `~/paper_work/abstracts.json` no WSL).
- [ ] Sem DOI (conferidas na página oficial): Kadra 2021 (NeurIPS), Lakshminarayanan 2017 (NeurIPS), Glorot 2010 (AISTATS), Clevert 2016 (ICLR, arXiv).
- [ ] Rey e Anselin 2007: o Crossref não traz paginação; as páginas 5 a 27 vieram do seu `relatorio/referencias.bib`.
- [ ] Moran 1950: há dois DOIs (JSTOR 10.2307/2332142 e OUP 10.1093/biomet/37.1-2.17); escolha o preferido.
- [ ] Gonçalves et al.: publicado online em 2015 e na edição de 2016 (o artigo usa 2016).
- [ ] Fontes de dados (DATASUS, TabNet, IBGE, ANS, PySUS): confirmar datas de acesso e versão do PySUS.
- [ ] Verificar se alguma referência foi retratada (exigência da IEEE Access).

## 5. Itens de forma da IEEE Access

- [ ] Resumo com 150 a 250 palavras, sem siglas (está com cerca de 250).
- [ ] Siglas definidas no primeiro uso no corpo do texto.
- [ ] Rodar o IEEE Grammar Checker na submissão.
- [ ] Enviar o `.tex` e o PDF com conteúdo idêntico; figuras também em arquivos separados.
- [ ] Nomear as figuras com as 5 primeiras letras do sobrenome do autor, se o editor pedir.
- [ ] Não deixar nenhum marcador `[INSERIR DADO]` (buscar no PDF antes de enviar).

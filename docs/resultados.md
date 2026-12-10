# Resultados (execução de referência, 2026-12-04, após validação)

Números da última execução, já com as correções da validação (sem AIH de longa permanência; residência do DF
normalizada). Tabelas completas em [output/brasil/tables](../output/brasil/tables),
[output/validacao/tables](../output/validacao/tables) e [output/tables](../output/tables) (Ceará); figuras em
`output/**/figures`.

## Validação da amostra ([00_validacao](../notebooks/00_validacao.ipynb))

28 testes: **24 OK, 4 ATENÇÃO**.

| Grupo | Resultado |
|---|---|
| A. Integridade | 3.159/3.159 partições; campos inválidos ≤ 0,3%; nenhum `N_AIH` repetido; residência ignorada ≈ 0; **totais idênticos ao TabNet/DATASUS** em todas as UFs × anos × condições (SIH: DM, IC, HAS; SIM: as quatro) |
| B. Plausibilidade | valor zero 0%; permanência > 60 d 0,2%; CID incompatível com idade 0,5%; nenhuma quebra de série fora da pandemia |
| C. Denominadores | soma municipal = total da UF; estrutura etária 2010→2022 × fixa 2022: Spearman 0,999 |
| D. Robustez | Moran 0,34–0,38 em 4 vizinhanças; 82 de 511 clusters Alto-Alto sobrevivem ao FDR; focalizar/uniforme IC95% 1,64–1,74 |
| E. Modelo | sem vazamento (R² ≈ 0 com alvo embaralhado); calibração com erro médio 0,007 |

**Corrigido:** 14.535 registros de AIH de longa permanência repetiam internações; 393 mil internações do DF
(2015–2017) estavam com código de região administrativa e ficavam sem município.

**Atenção:**
1. 1.072 município-anos com O/E bruta > 5, concentrados nos municípios do item 2.
2. 166 municípios a auditar: 121 com um hospital respondendo por ≥ 80% das internações e permanência < 3 dias
   (ex.: Maranhãozinho/MA, Treze de Maio/SC). Sem eles, o R² do MQO cai de 0,68 para 0,65.
3. A MLP é menos estável que o MQO: sem os anos da pandemia, 0,59 × 0,67; com corte em 2019 fica abaixo da persistência.

## Brasil (27 UFs, 5.570 municípios, 2015–2023)

### Carga

| Condição | Internações SUS | Óbitos (causa básica) |
|---|---:|---:|
| Insuficiência cardíaca | 1.784.731 | 260.283 |
| Diabetes | 1.196.585 | 616.429 |
| DPOC | 725.869 | 352.740 |
| Hipertensão | 632.445 | 521.121 |
| **Total** | **4.339.630** (R$ 5,34 bi) | **1.750.573** |

### Razão observado/esperado por região (padronizada por idade)

| Região | Internação SUS | Óbito | Cobertura de planos |
|---|---:|---:|---:|
| Sul | 1,34 | 1,10 | 26% |
| Norte | 1,19 | 1,06 | 11% |
| Centro-Oeste | 1,03 | 1,03 | 27% |
| Nordeste | 1,03 | 1,06 | 13% |
| Sudeste | 0,84 | 0,92 | 36% |

O Sudeste interna menos pelo SUS em parte por usar planos. O Sul tem excesso nos dois desfechos.

### Estrutura espacial

- Moran global (internação): ≈ 0,30, p = 0,001 em todos os anos; 0,34–0,38 sobre a média do período em 4 vizinhanças.
- Por região (internação / óbito): Nordeste 0,39 / 0,44; Sudeste 0,35 / 0,38; Sul 0,31 / 0,39; Norte 0,31 / 0,26;
  Centro-Oeste 0,12 / 0,10.
- LISA (internação): 511 Alto-Alto e 916 Baixo-Baixo a p < 0,05; **82 e 397 após FDR**.

### Previsão de t+1 (teste 2022–2023)

| Modelo | R² | IC95% (bootstrap) | R² pond. pop. |
|---|---:|---:|---:|
| Persistência | 0,634 | 0,59–0,68 | 0,718 |
| **MQO (NumPy)** | **0,683** | 0,64–0,72 | 0,752 |
| MLP ensemble (5 seeds) | 0,678 | 0,64–0,71 | 0,719 |

- Diferença MLP − MQO: IC95% −0,017 a 0,008 (empate).
- Fora da região (R²; MLP / MQO / persistência): Nordeste 0,762 / 0,746 / 0,678; Norte 0,689 / 0,674 / 0,640;
  Sudeste 0,666 / 0,655 / 0,613; Centro-Oeste 0,606 / 0,606 / 0,525; Sul 0,607 / 0,615 / 0,566.
- Sensibilidade (R² MQO / MLP): sem pandemia 0,67 / 0,59; sem municípios a auditar 0,65 / 0,64; corte 2019 0,71 / 0,67.
- Classificação do quartil superior: MLP F1 0,748, AUC 0,928; persistência F1 0,740, AUC 0,918.

### Focalização (backtest 2023, RR = 0,90, internações evitadas)

| Cobertura | Uniforme | Persistência | MLP nacional | MLP cota por UF | Oráculo |
|---:|---:|---:|---:|---:|---:|
| 10% | 4.864 | 12.632 | 12.570 | 11.536 | 13.312 |
| 30% | 14.591 | 24.898 | 24.671 | 23.674 | 25.855 |
| 50% | 24.319 | 34.116 | 33.834 | 32.602 | 34.841 |

Sem cota, 30% de cobertura nacional dariam 42% de cobertura ao Sul e 16% ao Centro-Oeste.

## Ceará (184 municípios, 2015–2023)

- 140 mil internações (R$ 156 mi) e 61.735 óbitos; IC com a maior taxa; só o DM em alta.
- Moran ≈ 0,28 em todos os anos; cluster Alto-Alto no extremo sul do estado.
- Com 920 observações de treino, a MLP é instável entre seeds; o ensemble supera o MQO na regressão, mas não a
  persistência na classificação. Os números atualizados estão em `output/tables/resumo.json`.

## Leitura

1. A carga é espacialmente estruturada e persistente, mesmo com correção para comparações múltiplas.
2. O risco de t+1 é bem previsível; a relação é quase linear. **O MQO é o modelo de referência**; a MLP empata em
   média e é menos estável nas análises de sensibilidade.
3. O ganho de impacto vem de **priorizar** (1,6–1,7× a alocação uniforme a 30%, IC95%); MLP e persistência ficam
   próximas entre si e do teto. A cota por UF custa 4–8% de eficiência em troca de equidade regional.
4. Antes de publicar: auditar os 166 municípios sinalizados.

O relatório completo, com todas as tabelas e figuras, está em [relatorio/relatorio.pdf](../relatorio/relatorio.pdf)
(fonte LaTeX em `relatorio/`; tabelas regeneradas por `python relatorio/gerar_tabelas.py`).

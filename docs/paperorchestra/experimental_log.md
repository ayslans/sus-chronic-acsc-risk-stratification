# Experimental Log

## Experimental Setup

- Scope: Brazil, 27 states, 5,570 municipalities, years 2015 to 2023. A secondary state-level study covers Ceara (184 municipalities, crude rates).
- Sources: DATASUS SIH-RD (SUS admissions; principal diagnosis, age, municipality of residence, in-hospital death, cost, length of stay) and SIM-DO (deaths by underlying cause); IBGE SIDRA tables 6579 and 4709 (municipal population, 2023 interpolated) and 9514 (Census 2022 age structure); IBGE municipal polygons; ANS PDA-047 (private health plan beneficiaries).
- Conditions (ICD-10): diabetes E10 to E14; heart failure I50; hypertension I10 to I13, I15; COPD J44.
- Year definition: AIH billing period (competencia) for SIH; year of death for SIM. Each event counted at the municipality of residence, including events in another state. Long-stay AIH records that repeat an admission were removed (14,535 of 4,356,940).
- Outcome: age-standardized observed/expected (O/E) admission ratio, indirect standardization with national rates by age band (00-39, 40-49, ..., 80+) and year, Census 2022 age structure applied to all years, global empirical Bayes smoothing per year.
- Spatial: global Moran's I per year and per region; Queen contiguity, k=1 nearest neighbour for islands; LISA with 999 permutations, p < 0.05, and Benjamini-Hochberg FDR.
- Prediction unit: municipality x year t, target at t+1. Training targets up to 2021; test targets 2022 and 2023. Features: O/E or rate at t and t-1, spatial lag, deaths, case fatality, mean cost, length of stay, age profile, condition mix, private plan coverage, population size, trend, pandemic indicator. No region dummies.
- Models: persistence (y_{t+1} = y_t); ordinary least squares in NumPy; MLP from scratch in NumPy, input to 32 ELU to 16 ELU to 1 (identity and MSE for regression; sigmoid with BCE for classification), He/Xavier initialization, StandardScaler fit on training only, early stopping (blocks of 10 epochs, patience 10) on 20 percent of training, ensemble of 5 seeds.
- Classification: top quartile of risk at t+1; threshold chosen by F1 on validation.
- Metrics: RMSE, MAE, R2, population-weighted R2; F1, precision, recall, AUC. 95 percent CI by bootstrap.
- Impact scenarios: 2023 backtest, coverage c in {10, 30, 50} percent of the population (last prioritized municipality partially covered so all strategies cover exactly c); assumed relative risk RR in {0.95, 0.90, 0.80} on admissions of the covered population. The RR is an assumption informed by telemonitoring meta-analyses in heart failure, not an estimate from this data. Averted cost = averted admissions x municipal mean AIH cost.

## Raw Numeric Data

### Data validation (28 checks: 24 OK, 4 warnings)

| Check | Result |
|---|---|
| Partitions present | 3159/3159 |
| Invalid key fields (worst year) | 0.27% |
| SIH vs TabNet, largest difference (state x year x condition) | 0.000%; total 3,613,761 vs 3,613,761 |
| SIM vs TabNet, largest difference | 0.000%; total 1,750,990 vs 1,750,990 |
| Municipalities to audit (dominant hospital or O/E >= 5) | 166 (121 with one hospital >= 80% of admissions) |
| Municipality-years with crude O/E > 5 | 1,072 (346 municipalities) |
| ICD incompatible with age | 0.489% |
| Spearman O/E, fixed vs interpolated age structure (worst year) | 0.999 |
| Moran's I (admissions) across 4 neighbourhood definitions | 0.342 to 0.375 |
| High-High clusters surviving FDR | 82 of 511 |
| R2 with shuffled target (leakage test) | OLS 0.009; MLP (1 seed) -0.016 |
| Brier score / mean calibration error | 0.087 / 0.007 |

### Burden, Brazil 2015 to 2023

| Condition | SUS admissions | Deaths (underlying cause) |
|---|---:|---:|
| Heart failure | 1,784,731 | 260,283 |
| Diabetes | 1,196,585 | 616,429 |
| COPD | 725,869 | 352,740 |
| Hypertension | 632,445 | 521,121 |
| Total | 4,339,630 (BRL 5.34 billion) | 1,750,573 |

### Age-standardized O/E by region

| Region | Admissions O/E | Deaths O/E | Private plan coverage |
|---|---:|---:|---:|
| South | 1.338 | 1.095 | 25.5% |
| North | 1.187 | 1.061 | 11.3% |
| Center-West | 1.026 | 1.032 | 27.1% |
| Northeast | 1.025 | 1.060 | 13.3% |
| Southeast | 0.840 | 0.922 | 36.1% |

### Spatial structure

- Global Moran's I (admissions): mean 0.295, significant (p = 0.001) in all 9 years.
- Moran's I by region (admissions / deaths): Northeast 0.389 / 0.439; Southeast 0.354 / 0.379; South 0.306 / 0.390; North 0.308 / 0.255; Center-West 0.119 / 0.103.
- LISA (admissions, p < 0.05): 511 High-High, 916 Low-Low, 118 Low-High, 41 High-Low, 3,984 not significant. After FDR: 82 High-High, 397 Low-Low.

### Prediction of t+1 O/E (test 2022 to 2023)

| Model | RMSE | MAE | R2 | R2 95% CI | Pop.-weighted R2 |
|---|---:|---:|---:|---:|---:|
| Persistence | 0.646 | 0.374 | 0.634 | 0.59 to 0.68 | 0.718 |
| OLS (NumPy) | 0.601 | 0.351 | 0.683 | 0.64 to 0.72 | 0.752 |
| MLP ensemble (5 seeds) | 0.606 | 0.364 | 0.678 | 0.64 to 0.71 | 0.719 |

- Individual MLP seeds: R2 0.658, 0.670, 0.657, 0.635, 0.649.
- R2 difference MLP minus OLS: 95% CI -0.017 to 0.008.
- Leave-one-region-out R2 (MLP / OLS / persistence): Northeast 0.762 / 0.746 / 0.678; North 0.689 / 0.674 / 0.640; Southeast 0.666 / 0.655 / 0.613; Center-West 0.606 / 0.606 / 0.525; South 0.607 / 0.615 / 0.566.
- Sensitivity (R2 OLS / MLP): without pandemic years 0.67 / 0.59; without municipalities to audit 0.65 / 0.64; training cut-off 2019 0.71 / 0.67. MLP R2 across cut-off years 2019 to 2021: 0.667 to 0.681.

### Top-quartile classification (test)

| Model | F1 | Precision | Recall | AUC |
|---|---:|---:|---:|---:|
| Persistence | 0.740 | 0.740 | 0.740 | 0.918 |
| MLP ensemble (threshold 0.39) | 0.748 | 0.724 | 0.775 | 0.928 |

- MLP AUC at other risk thresholds: P80 0.937, P90 0.959.

### Targeting backtest 2023 (RR = 0.90, averted admissions)

| Coverage | Uniform | Persistence | MLP national | MLP per-state quota | Oracle |
|---:|---:|---:|---:|---:|---:|
| 10% | 4,864 | 12,632 | 12,570 | 11,536 | 13,312 |
| 30% | 14,591 | 24,898 | 24,671 | 23,674 | 25,855 |
| 50% | 24,319 | 34,116 | 33,834 | 32,602 | 34,841 |

- Targeted / uniform ratio at 30% coverage: 95% CI 1.64 to 1.74; stable at 1.69 for RR between 0.95 and 0.80.
- Without quota, 30% national coverage would cover 42% of the South population and 16% of the Center-West.

### Ceara (secondary, 184 municipalities, crude rates)

- 139,571 admissions (BRL 156.2 million) and 61,735 deaths, 2015 to 2023. Mean Moran's I 0.281, significant in 9 of 9 years; 14 High-High and 30 Low-Low LISA municipalities.
- Regression (RMSE / MAE / R2): persistence 8.099 / 6.079 / 0.254; OLS 7.556 / 5.993 / 0.350; MLP ensemble 7.325 / 5.669 / 0.389; MLP single seeds R2 from -0.129 to 0.326.
- Classification (F1 / AUC): persistence 0.609 / 0.806; MLP ensemble (threshold 0.33) 0.548 / 0.821.

## Qualitative Observations

- The burden is spatially structured and persistent, and remains so after FDR correction and across four neighbourhood definitions.
- Next-year risk is highly predictable and the relationship is almost linear. OLS is the reference model; the MLP ties with it on average (CI of the difference includes zero) and is less stable in sensitivity analyses, notably without the pandemic years.
- The MLP generalizes slightly better than OLS when an entire region is held out, except in the South.
- The impact gain comes from prioritizing, not from the model: MLP and persistence rankings are close to each other and to the oracle ceiling. A per-state quota costs a few percent of efficiency (about 8% at 10% coverage, about 4% at 30% and 50%) in exchange for regional equity.
- The Southeast has fewer SUS admissions partly because of higher private plan coverage; the South shows excess in both admissions and deaths.
- With only about 920 training observations (Ceara), the MLP is unstable across seeds.
- Limitations: SIH covers only SUS admissions; fixed Census 2022 age structure; global, not spatial, empirical Bayes; current snapshot of private plan coverage; 166 municipalities still to be audited for possible registry artefacts; intervention effect assumed; no HDI or primary care coverage covariates.

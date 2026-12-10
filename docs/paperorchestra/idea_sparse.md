# Idea

## Problem Statement

Chronic, non-mental ambulatory care-sensitive conditions (heart failure, diabetes, hypertension and COPD) cause a large share of avoidable hospital admissions and deaths in Brazil's public health system (SUS). Digital or agentic interventions, such as remote monitoring, are costly to scale, so health managers must decide where to deploy them first. It is unclear whether the municipal burden of these conditions is spatially structured and predictable one year ahead, and how much a targeted deployment would avert compared with a uniform one, at what cost in regional equity.

## Core Hypothesis

The hypotheses form a chain; each step only matters if the previous one holds.

1. Measure: the burden is large and heterogeneous across the 5,570 Brazilian municipalities after age standardization.
2. Locate: the burden is not spatially random (positive global spatial autocorrelation and local clusters).
3. Predict: municipal risk in year t+1 is predictable from data available in year t.
4. Value: prioritizing high-risk municipalities averts more admissions than distributing the same coverage uniformly, and a per-state quota trades a small loss in efficiency for regional equity.

## Proposed Methodology

- Data: public microdata from DATASUS, SIH-RD (SUS hospital admissions) and SIM-DO (deaths by underlying cause), 2015 to 2023, linked to IBGE population estimates, Census 2022 age structure, municipal boundaries and ANS private health plan coverage. Conditions by ICD-10: diabetes E10 to E14, heart failure I50, hypertension I10 to I13 and I15, COPD J44.
- Measurement: indirect age standardization (observed/expected ratio, national age-specific rates by year) with global empirical Bayes smoothing for small municipalities.
- Spatial analysis: global Moran's I per year and per region, Queen contiguity on IBGE polygons (k=1 nearest neighbour for islands); LISA with 999 permutations and false discovery rate correction.
- Prediction: municipality-year panel, features at t (and t-1) to predict the O/E ratio at t+1. A multilayer perceptron implemented from scratch in NumPy (32 ELU, 16 ELU, linear output; 5-seed ensemble; early stopping) compared with persistence and ordinary least squares baselines. Temporal split (targets up to 2021 for training, 2022 to 2023 for testing) and leave-one-region-out validation. A classification variant flags the top quartile of risk.
- Impact scenarios: backtest on 2023 with coverage of 10, 30 and 50 percent of the population and an assumed relative risk of admission among covered people of 0.95, 0.90 or 0.80. Strategies: uniform, persistence ranking, national MLP ranking, MLP with per-state quota, and an ex post oracle as ceiling.

## Expected Contribution

- A reproducible, fully public-data pipeline for municipal surveillance of chronic ambulatory care-sensitive conditions in Brazil, validated against the official DATASUS TabNet totals.
- Evidence that the burden is spatially structured and that next-year risk is largely linear and predictable, with a simple linear model as a strong reference and a neural network that ties with it.
- A quantified prioritization argument: targeting roughly 1.6 to 1.7 times more averted admissions than uniform allocation at 30 percent coverage, and an explicit efficiency versus regional equity trade-off.

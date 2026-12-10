# Port do baseline DATASUS (R → Python) — design curto

> **Superado em 2026-12-04:** o escopo cresceu para notebook + MLP (prompt do usuário). Implementado em
> `datasus_pipeline/extracao_cronicos.py` (layout `data/raw/<sistema>/uf=/ano=/[mes=]/part.parquet`) e
> `notebooks/01_baseline_cronicos_mlp.ipynb`. Confirmado na prática: `pysus.ftp.sih(..., group="RD")`,
> SIM sem `group` devolve `DOxxAAAA`, `MORTE` em `'0'/'1'`, todas as colunas chegam como texto.

## Intenção
Reproduzir em Python o que `Pesquisa_LL_HealthCare.R` faz hoje: extrair SIH-RD e SIM-DO (CE, 2015–2023),
filtrar condições crônicas não-mentais (E10–E14, I10–I13, I15, I50, J44) e agregar por município × ano × CID3.
Tudo em Python; o R deixa de ser necessário.

## Objetivos / não-objetivos
- **Objetivo:** extração reexecutável e barata, reaproveitável para outras UFs; análise em notebook via DuckDB.
- **Não-objetivo:** modelagem espacial (sf/spdep/INLA estão carregados no R mas não usados); orquestração,
  event bus, microsserviços; rodar outras UFs agora.
- **Anti-objetivo:** perder zeros à esquerda em códigos (município, CID); duplicar dados ao reexecutar.

## Abordagens consideradas
1. Notebook único + pandas — mais curto, mas extração e análise acopladas; reexecução rebaixa tudo.
2. **Notebook + `extract.py` gravando Parquet particionado em `data/`, consultado com DuckDB — escolhida pelo usuário**
   (reexecução barata, reaproveitável para outras UFs).
3. Polars/DuckDB lazy direto no cache do PySUS — depende da organização interna do cache (não confirmada).

## Design
**Ambiente** (decisão minha): `.venv` na raiz criado com `py -3.12` (3.14 falha no `fastparquet` do PySUS);
`requirements.txt` com `pysus`, `duckdb`, `pandas`, `pyarrow`, `jupyterlab`.

**`extract.py`** — uma função e um CLI:
- `extract(sistema, uf, anos, colunas)` com `sistema ∈ {"sih-rd", "sim-do"}`.
- Itera por ano (e mês, no SIH) chamando `pysus.ftp.sih/sim(state=uf, year=…, month=…, as_dataframe=True)`,
  mantém só as colunas pedidas, converte todas para `string` (preserva zeros à esquerda) e grava em:
  - `data/sih-rd/uf=CE/ano=2023/mes=01/part.parquet`
  - `data/sim-do/uf=CE/ano=2023/part.parquet`
- **Idempotência:** se o arquivo da partição existe, pula. Escrita via arquivo temporário + rename,
  para uma falha no meio não deixar partição corrompida.
- CLI: `python extract.py sih-rd CE 2015 2023`.

**`notebooks/baseline.ipynb`:**
1. Célula de parâmetros + chamada a `extract` (SIH e SIM).
2. DuckDB `read_parquet('data/sih-rd/**/*.parquet', hive_partitioning=true)`, `cid3 = left(DIAG_PRINC,3)`,
   filtro pelos CIDs, agregação (internações, óbitos hospitalares `MORTE = '1'`, custo `SUM(VAL_TOT::DOUBLE)`).
3. Idem para SIM com `CAUSABAS`, contagem de óbitos, `CODMUNRES` renomeado para `MUNIC_RES`.
4. Grava `output/agg_sih.parquet` e `output/agg_sim.parquet`.

**Teste:** um teste pequeno do `extract` com a chamada ao PySUS substituída por um DataFrame falso:
caminho da partição, zeros preservados, segunda execução não reescreve.

## Deixado ao implementador (verificar na primeira chamada real)
- Se `pysus.ftp.sih` devolve só RD ou todos os grupos (RD/SP/RJ/ER); se vier tudo, filtrar RD.
- Fonte: padrão do PySUS (`source="catalog"`, espelho Parquet, mais rápido) — decisão minha;
  `source="origin"` (FTP DATASUS) fica como parâmetro opcional.
- Codificação real de `MORTE` e `VAL_TOT` no retorno do PySUS (ajustar o SQL se não for `'1'`/numérico em texto).

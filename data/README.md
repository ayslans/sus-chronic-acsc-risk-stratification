# Dados

Os microdados não são versionados (cerca de 8 GB). O fluxo os baixa e organiza nesta pasta:

| Caminho | Conteúdo |
|---|---|
| `raw/{sih-rd,sim-do}/uf=XX/ano=AAAA/[mes=MM/]part.parquet` | microdados filtrados de todas as UFs, colunas como texto |
| `raw/{ibge,ans}/` | população, faixas etárias, malhas, nomes de municípios e beneficiários de planos |
| `processed/brasil/painel.parquet` | painel município × ano (2015–2023) |
| `features/brasil/features.parquet` | matriz de preditores e alvos (t → t+1) usada pelos modelos |
| `external/tabnet_{sih,sim}_residencia.csv` | totais do TabNet usados na validação (versionados) |
| `pysus_cache/` | cache do PySUS com os arquivos originais completos |

Para gerar tudo: `python src/datasus_pipeline/extracao_cronicos.py <UF> 2015 2023` para cada UF, depois o notebook `notebooks/02_brasil_cronicos_mlp.ipynb`. A variável `ART_LL_ROOT` redireciona `data/` e `output/` para outra pasta.

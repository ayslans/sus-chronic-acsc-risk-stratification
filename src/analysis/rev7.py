"""REV-7: ICD-10 codes versus Portaria SAS/MS 221/2008, sensitivity with the exact list, and condition-specific
relative-risk scenarios (heart failure only) in the 2023 backtest.

Counts are rebuilt from the raw SIH-RD partitions (all admissions, columns as text) for 2022 and 2023, with the same
rules as the panel: billing-period year, municipality of residence, long-stay AIH (IDENT=5) counted once per N_AIH.

Usage: python rev7.py <project_root> <out.json>
"""
import json, sys, time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(sys.argv[1])
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "rna_mlp" / "mlp_neural_network-main")]
from datasus_pipeline import modelagem as mod  # noqa: E402

FEATS = ["eb_int", "eb_int_ant", "lag_esp", "eb_obito", "taxa_int", "letalidade", "custo_medio", "perm_media",
         "pct_60mais", "cobertura_planos", "share_dm", "share_has", "share_ic", "share_dpoc",
         "log_pop", "tendencia", "covid_alvo"]
t0 = time.time()
ci = lambda v: [float(np.percentile(v, 2.5)), float(np.median(v)), float(np.percentile(v, 97.5))]

# ICD-10 three-character categories. Study definition versus Portaria 221/2008 (groups 8, 9, 11 and 13).
STUDY = {"dm": ["E10", "E11", "E12", "E13", "E14"], "ic": ["I50"], "has": ["I10", "I11", "I12", "I13", "I15"], "dpoc": ["J44"]}
EXACT = {"dm": STUDY["dm"], "ic": ["I50", "J81"], "has": ["I10", "I11"], "dpoc": ["J44"]}
GROUP8 = ["J20", "J21", "J40", "J41", "J42", "J43", "J44", "J47"]  # full "Doenças pulmonares" group
EXTRA = ["I12", "I13", "I15", "J81", "J20", "J21", "J40", "J41", "J42", "J43", "J47"]
ALL = sorted({c for v in STUDY.values() for c in v} | set(EXTRA))


def load(ano):
    parts = sorted((ROOT / "data" / "raw" / "sih-rd").glob(f"uf=*/ano={ano}/mes=*/part.parquet"))
    out = []
    for p in parts:
        d = pd.read_parquet(p, columns=["DIAG_PRINC", "MUNIC_RES", "IDENT", "N_AIH"])
        d["cat"] = d.DIAG_PRINC.str[:3]
        out.append(d[d.cat.isin(ALL)])
    d = pd.concat(out, ignore_index=True)
    longa = d.IDENT == "5"
    d = pd.concat([d[~longa], d[longa].drop_duplicates("N_AIH")])
    d["mun"] = d.MUNIC_RES.str[:6]
    print(ano, len(parts), "partitions", len(d), "rows", f"{time.time()-t0:.0f}s", flush=True)
    return d.groupby(["mun", "cat"]).size().unstack(fill_value=0)


counts = {a: load(a) for a in (2022, 2023)}
out = {}

# --- concordance: national counts by category, 2022-2023 ---
tot = (counts[2022].reindex(columns=ALL, fill_value=0).sum() + counts[2023].reindex(columns=ALL, fill_value=0).sum())
out["national_counts_2022_2023"] = {c: int(tot[c]) for c in ALL}
s = lambda cats: int(tot[cats].sum())
out["definitions_2022_2023"] = {k: {"study": s(STUDY[k]), "exact": s(EXACT[k])} for k in STUDY}
out["definitions_2022_2023"]["dpoc"]["group8"] = s(GROUP8)
out["total_2022_2023"] = {"study": s(sum(STUDY.values(), [])), "exact": s(sum(EXACT.values(), [])),
                          "exact_group8": s(EXACT["dm"] + EXACT["ic"] + EXACT["has"] + GROUP8)}
print("DEF", out["definitions_2022_2023"], out["total_2022_2023"], flush=True)

# --- municipal panel for 2022/2023 under both definitions ---
base = pd.read_parquet(ROOT / "data" / "features" / "brasil" / "features.parquet")
base["mun"] = base.mun.astype(str)
painel = pd.read_parquet(ROOT / "data" / "processed" / "brasil" / "painel.parquet")
painel["mun"] = painel.mun.astype(str)


def per_mun(ano, defn):
    c = counts[ano].reindex(columns=ALL, fill_value=0)
    return c[sum(defn.values(), [])].sum(axis=1)


chk = painel[painel.ano == 2023].set_index("mun").internacoes
rep = per_mun(2023, STUDY).reindex(chk.index, fill_value=0)
out["replication_2023"] = {"panel_total": float(chk.sum()), "rebuilt_total": float(rep.sum()),
                           "share_mun_exact_match": float((rep == chk).mean()), "max_abs_diff": float((rep - chk).abs().max())}
print("REP", out["replication_2023"], flush=True)

te = base[base.ano_alvo > 2021].reset_index(drop=True)
tr = base[base.ano_alvo <= 2021].reset_index(drop=True)
ols = mod.mqo(tr, FEATS)(te)
bt = te[te.ano_alvo == 2023].copy().reset_index(drop=True)
bt["score_ols"] = ols[(te.ano_alvo == 2023).to_numpy()] * bt.taxa_esp
for name, defn in (("study", STUDY), ("exact", EXACT)):
    bt[f"o23_{name}"] = bt.mun.map(per_mun(2023, defn)).fillna(0)
    bt[f"o22_{name}"] = bt.mun.map(per_mun(2022, defn)).fillna(0)
bt["o23_ic"] = bt.mun.map(counts[2023].reindex(columns=ALL, fill_value=0)["I50"]).fillna(0)
bt["rate22_exact"] = bt.o22_exact / bt["pop"]

sp = lambda a, b: float(np.corrcoef(pd.Series(a).rank(), pd.Series(b).rank())[0, 1])
top = lambda v: np.asarray(v) >= np.quantile(v, 0.75)
r_s, r_e = bt.o23_study / bt.pop_alvo, bt.o23_exact / bt.pop_alvo
out["municipal_concordance_2023"] = {"spearman_rate": sp(r_s, r_e),
                                     "top25_overlap": float((top(r_s) & top(r_e)).sum() / top(r_s).sum()),
                                     "share_exact_over_study_median": float((bt.o23_exact / bt.o23_study.replace(0, np.nan)).median())}
print("CONC", out["municipal_concordance_2023"], flush=True)

# --- backtest sensitivity: outcome under the exact list; scenarios with condition-specific relative risk ---
STRAT = {"Uniform": None, "Persistence": "taxa_int", "Persistence (exact list)": "rate22_exact", "OLS national": "score_ols"}
fr = {c: {s: mod.fracao(bt, sc, c) for s, sc in STRAT.items()} for c in (0.1, 0.3, 0.5)}
SCEN = {  # averted admissions = sum_m f_m * sum_k (1 - rho_k) O_mk
    "study_rho090": lambda d: 0.10 * d.o23_study,
    "exact_rho090": lambda d: 0.10 * d.o23_exact,
    "hf_only_rho085": lambda d: 0.15 * d.o23_ic,
    "hf085_others095": lambda d: 0.15 * d.o23_ic + 0.05 * (d.o23_study - d.o23_ic),
}
out["backtest"] = {sc: {f"{s}|{c}": float((fr[c][s] * f(bt)).sum()) for c in fr for s in STRAT} for sc, f in SCEN.items()}
for sc, f in SCEN.items():
    o = f(bt)
    out["backtest"][sc] |= {f"Oracle|{c}": float((mod.fracao(bt.assign(_o=o / bt.pop_alvo), "_o", c) * o).sum()) for c in fr}
print("BT", json.dumps(out["backtest"], indent=0), flush=True)

# municipality bootstrap at 30%: OLS versus persistence, and OLS / uniform, for each scenario
rng = np.random.default_rng(7)
B = {sc: {"ols_vs_pers": [], "ols_vs_unif": []} for sc in SCEN}
for _ in range(1000):
    d = bt.iloc[rng.integers(0, len(bt), len(bt))].reset_index(drop=True)
    fo, fp, fu = mod.fracao(d, "score_ols", 0.3), mod.fracao(d, "taxa_int", 0.3), 0.3
    for sc, f in SCEN.items():
        o = f(d)
        a_o, a_p, a_u = float((fo * o).sum()), float((fp * o).sum()), float((fu * o).sum())
        B[sc]["ols_vs_pers"].append(a_o / a_p - 1)
        B[sc]["ols_vs_unif"].append(a_o / a_u)
out["bootstrap_30"] = {sc: {k: ci(v) for k, v in d.items()} for sc, d in B.items()}
print("BOOT", out["bootstrap_30"], flush=True)

json.dump(out, open(sys.argv[2], "w"), indent=1)
print(f"REV7_DONE {time.time()-t0:.0f}s")

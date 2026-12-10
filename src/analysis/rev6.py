"""REV-6: evaluate predictions against observed admission counts (Poisson deviance with offset E), by municipal size.
Predicted count = predicted ratio x age-expected admissions in the target year. Same models/split as reanalysis.py.

Usage: python rev6.py <project_root> <out.json>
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

base = pd.read_parquet(ROOT / "data" / "features" / "brasil" / "features.parquet")
base["mun"] = base.mun.astype(str)
painel = pd.read_parquet(ROOT / "data" / "processed" / "brasil" / "painel.parquet")[["mun", "ano", "esp_int", "obs_int"]]
painel["mun"] = painel.mun.astype(str)
base = base.merge(painel.rename(columns={"ano": "ano_alvo", "esp_int": "E", "obs_int": "O"}), on=["mun", "ano_alvo"], how="left")
assert base[["E", "O"]].notna().all().all()
# O (obs_int) is the count used for the standardised ratio and is the one consistent with E
diff = base.O != base.internacoes_alvo
print("O vs internacoes_alvo: rows differ", int(diff.sum()), "of", len(base), "; sum ratio", float(base.O.sum() / base.internacoes_alvo.sum()), flush=True)
tr, te = base[base.ano_alvo <= 2021].reset_index(drop=True), base[base.ano_alvo > 2021].reset_index(drop=True)

O, E = te.O.to_numpy(float), te.E.to_numpy(float)
pred = {"Persistence": te.eb_int.to_numpy(float), "OLS": mod.mqo(tr, FEATS)(te),
        "MLP": np.mean([mod.ajustar(tr, FEATS, "reg", s)["prever"](te) for s in [1, 2, 3, 4, 5]], axis=0)}
print("models", f"{time.time()-t0:.0f}s", flush=True)
mu = {k: np.clip(v, 0.01, None) * E for k, v in pred.items()}  # ratio -> expected count; floor avoids log(0)
out = {"n_clipped": {k: int((v < 0.01).sum()) for k, v in pred.items()}}
mu["Null"] = E * (tr.O.sum() / tr.E.sum())  # national ratio from training years


def dev(o, m):
    """Poisson deviance, 2*sum(o*log(o/m) - (o-m)), with 0*log0 = 0."""
    t = np.where(o > 0, o * np.log(np.where(o > 0, o, 1) / m), 0.0)
    return float(2 * np.sum(t - (o - m)))


te["size"] = pd.cut(te.pop_alvo, [0, 2e4, 1e5, np.inf], labels=["<20k", "20k-100k", ">100k"]).astype(str)
out["strata"] = {}
for k, rows in [("All", np.arange(len(te)))] + [(s, np.flatnonzero(te["size"] == s)) for s in ("<20k", "20k-100k", ">100k")]:
    o = O[rows]
    d = {m: dev(o, v[rows]) for m, v in mu.items()}
    out["strata"][k] = {"n": int(len(rows)), "admissions": float(o.sum()),
                        "mean_dev": {m: v / len(rows) for m, v in d.items()},
                        "d2": {m: 1 - d[m] / d["Null"] for m in pred},           # deviance explained vs national-ratio null
                        "mae_count": {m: float(np.abs(o - mu[m][rows]).mean()) for m in pred},
                        "sum_pred_over_obs": {m: float(mu[m][rows].sum() / o.sum()) for m in pred}}
print("STRATA", json.dumps(out["strata"], indent=0), flush=True)

# municipality bootstrap of deviance differences (models fixed), overall and by size
rng = np.random.default_rng(42)
idx = te.groupby("mun").indices
muns = np.array(list(idx))
sizes = te.groupby("mun")["size"].first()
B = {f"{s}|{a}-{b}": [] for s in ("All", "<20k", "20k-100k", ">100k") for a, b in (("OLS", "Persistence"), ("MLP", "Persistence"), ("MLP", "OLS"))}
for _ in range(1000):
    draw = rng.choice(muns, len(muns))
    for s in ("All", "<20k", "20k-100k", ">100k"):
        dd = draw if s == "All" else draw[sizes.loc[draw].to_numpy() == s]
        rows = np.concatenate([idx[m] for m in dd])
        o = O[rows]
        dv = {m: dev(o, mu[m][rows]) / len(rows) for m in pred}
        for a, b in (("OLS", "Persistence"), ("MLP", "Persistence"), ("MLP", "OLS")):
            B[f"{s}|{a}-{b}"].append(dv[a] - dv[b])
out["boot_mean_dev_diff"] = {k: ci(v) for k, v in B.items()}
print("BOOT", json.dumps(out["boot_mean_dev_diff"], indent=0), flush=True)
json.dump(out, open(sys.argv[2], "w"), indent=1)
print(f"REV6_DONE {time.time()-t0:.0f}s")

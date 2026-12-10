"""REV-5 (spatial block bootstrap) and REV-4 (need proxy: death outcome, alternative scores, strata).
Reuses datasus_pipeline.modelagem and the same predictors/split as reanalysis.py.

Usage: python rev45.py <project_root> <out.json>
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
SEEDS = [1, 2, 3, 4, 5]
NB = 1000
t0 = time.time()
ci = lambda v: [float(np.percentile(v, 2.5)), float(np.median(v)), float(np.percentile(v, 97.5))]
r2 = lambda yy, p: 1 - ((yy - p) ** 2).sum() / ((yy - yy.mean()) ** 2).sum()

base = pd.read_parquet(ROOT / "data" / "features" / "brasil" / "features.parquet")
base["mun"] = base.mun.astype(str)
painel = pd.read_parquet(ROOT / "data" / "processed" / "brasil" / "painel.parquet")[["mun", "ano", "eb_obito", "obitos", "esp_obito"]]
painel["mun"] = painel.mun.astype(str)
base = base.merge(painel.rename(columns={"ano": "ano_alvo", "eb_obito": "eb_obito_alvo", "obitos": "obitos_alvo",
                                         "esp_obito": "esp_obito_alvo"}), on=["mun", "ano_alvo"], how="left")
assert base.eb_obito_alvo.notna().all(), "death outcome missing for some target years"
tr, te = base[base.ano_alvo <= 2021].reset_index(drop=True), base[base.ano_alvo > 2021].reset_index(drop=True)
y, yb = te.alvo.to_numpy(float), te.alto.to_numpy(int)
out = {"n_train": len(tr), "n_test": len(te)}

# --- spatial blocks: UF (27) and k-means clusters of municipal centroids (150) ---
geo = json.load(open(ROOT / "data" / "raw" / "ibge" / "malha_BR.geojson", encoding="utf-8"))


def centroid(g):
    pts = np.array([p for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]])
                    for ring in poly for p in ring], float)
    return pts.mean(0)  # vertex mean: a coarse centroid is enough to form contiguous blocks


cent = pd.DataFrame([(str(f["properties"]["codarea"])[:6], *centroid(f["geometry"])) for f in geo["features"]],
                    columns=["mun", "x", "y"]).drop_duplicates("mun").set_index("mun")
rng = np.random.default_rng(0)
C = cent[["x", "y"]].to_numpy()
K = 150
ctr = C[rng.choice(len(C), K, replace=False)]
for _ in range(100):
    lab = np.argmin(((C[:, None, :] - ctr[None]) ** 2).sum(-1), 1)
    ctr = np.array([C[lab == k].mean(0) if (lab == k).any() else ctr[k] for k in range(K)])
cent["cluster"] = lab
missing = set(base.mun) - set(cent.index)
assert not missing, f"{len(missing)} municipalities without centroid"
for d in (tr, te):
    d["cluster"] = d.mun.map(cent.cluster)
out["n_clusters_used"] = int(te.cluster.nunique())
out["cluster_size_median"] = float(te[te.ano_alvo == 2023].groupby("cluster").size().median())

# --- models (same as reanalysis.py) ---
pers = te.eb_int.to_numpy(float)
ols = mod.mqo(tr, FEATS)(te)
NEED_ONLY = len(sys.argv) > 3 and sys.argv[3] == "need"  # rerun only REV-4, keep REV-5 results from <out.json>
if NEED_ONLY:
    out = json.load(open(sys.argv[2])) | out
    mlp = None
else:
    mlp = np.mean([mod.ajustar(tr, FEATS, "reg", s)["prever"](te) for s in SEEDS], axis=0)
    p_mlp = np.mean([mod.ajustar(tr, FEATS, "clf", s)["prever"](te) for s in SEEDS], axis=0)
    out["r2"] = {"persistence": r2(y, pers), "ols": r2(y, ols), "mlp": r2(y, mlp)}
    print("R2", out["r2"], f"{time.time()-t0:.0f}s", flush=True)

# --- REV-5a: block bootstrap of the test set (models fixed) ---
mask23 = (te.ano_alvo == 2023).to_numpy()
te["score_ols"] = ols * te.taxa_esp
te["score_mlp"] = mlp * te.taxa_esp if mlp is not None else np.nan
avert = lambda d, s: float((d.internacoes_alvo * mod.fracao(d, s, 0.3) * 0.1).sum())


def boot_test(groups):
    idx = te.groupby(groups).indices
    keys = np.array(list(idx))
    rr = np.random.default_rng(42)
    B = {k: [] for k in ("d_r2_ols", "d_r2_mlp", "d_r2_mlp_ols", "d_auc_ols", "d_auc_mlp", "bt30_ols_vs_pers", "bt30_mlp_vs_pers")}
    for _ in range(NB):
        rows = np.concatenate([idx[k] for k in rr.choice(keys, len(keys))])
        yy, bb = y[rows], yb[rows]
        B["d_r2_ols"].append(r2(yy, ols[rows]) - r2(yy, pers[rows]))
        B["d_r2_mlp"].append(r2(yy, mlp[rows]) - r2(yy, pers[rows]))
        B["d_r2_mlp_ols"].append(r2(yy, mlp[rows]) - r2(yy, ols[rows]))
        a_p = mod.auc(bb, pers[rows])
        B["d_auc_ols"].append(mod.auc(bb, ols[rows]) - a_p)
        B["d_auc_mlp"].append(mod.auc(bb, p_mlp[rows]) - a_p)
        d = te.iloc[rows[mask23[rows]]].reset_index(drop=True)
        ap = avert(d, "taxa_int")
        B["bt30_ols_vs_pers"].append(avert(d, "score_ols") / ap - 1)
        B["bt30_mlp_vs_pers"].append(avert(d, "score_mlp") / ap - 1)
    return {k: ci(v) for k, v in B.items()}


for name, g in () if NEED_ONLY else (("municipality", "mun"), ("cluster150", "cluster"), ("uf", "uf")):
    out.setdefault("block_boot_test", {})
    out["block_boot_test"][name] = boot_test(g)
    print("BOOT", name, out["block_boot_test"][name], f"{time.time()-t0:.0f}s", flush=True)

# --- REV-5b: block bootstrap of OLS coefficients (refit on resampled training set) ---
def ols_beta(d):
    X = d[FEATS].to_numpy(float)
    Xs = (X - X.mean(0)) / X.std(0)
    return np.linalg.lstsq(np.c_[np.ones(len(d)), Xs], d.alvo.to_numpy(float), rcond=None)[0][1:]


out["coef_point"] = dict(zip(FEATS, map(float, ols_beta(tr))))
for name, g in () if NEED_ONLY else (("municipality", "mun"), ("cluster150", "cluster"), ("uf", "uf")):
    out.setdefault("coef_block_ci", {})
    idx = tr.groupby(g).indices
    keys = np.array(list(idx))
    rr = np.random.default_rng(11)
    bs = np.array([ols_beta(tr.iloc[np.concatenate([idx[k] for k in rr.choice(keys, len(keys))])]) for _ in range(NB)])
    out["coef_block_ci"][name] = {f: ci(bs[:, j]) for j, f in enumerate(FEATS)}
    print("COEF", name, {f: out["coef_block_ci"][name][f] for f in ("lag_esp", "eb_int", "eb_obito", "cobertura_planos")}, flush=True)

# --- REV-4a: admission ranking versus the death outcome (2023) ---
bt = te[mask23].copy().reset_index(drop=True)
sp = lambda a, b: float(np.corrcoef(pd.Series(a).rank(), pd.Series(b).rank())[0, 1])  # Spearman without scipy
top = lambda v: v >= np.quantile(v, 0.75)
out["need_agreement_2023"] = {
    "spearman_obs_adm_vs_obs_death": sp(bt.alvo, bt.eb_obito_alvo),
    "spearman_ols_pred_vs_obs_death": sp(ols[mask23], bt.eb_obito_alvo),
    "spearman_cur_death_vs_obs_death": sp(bt.eb_obito, bt.eb_obito_alvo),
    "top25_overlap_ols_pred_vs_obs_death": float((top(ols[mask23]) & top(bt.eb_obito_alvo.to_numpy())).sum() / top(ols[mask23]).sum()),
    "top25_overlap_obs_adm_vs_obs_death": float((top(bt.alvo.to_numpy()) & top(bt.eb_obito_alvo.to_numpy())).sum() / top(bt.alvo.to_numpy()).sum()),
}
# OLS for the death outcome with the same predictors (persistence = current smoothed death ratio)
yd_te = te.eb_obito_alvo.to_numpy(float)
ols_d = mod.mqo(tr, FEATS, "eb_obito_alvo")(te)
out["death_target_r2"] = {"persistence": r2(yd_te, te.eb_obito.to_numpy(float)), "ols": r2(yd_te, ols_d)}
print("NEED", out["need_agreement_2023"], out["death_target_r2"], flush=True)

# --- REV-4b: alternative scores in the 2023 backtest; two outcomes ---
bt["score_death"] = ols_d[mask23] * bt.esp_obito / bt["pop"]           # predicted death rate
bt["score_comp"] = (bt.score_ols.rank(pct=True) + bt.score_death.rank(pct=True)) / 2
bt["oracle_adm"] = bt.internacoes_alvo / bt.pop_alvo
bt["oracle_death"] = bt.obitos_alvo / bt.pop_alvo
STRAT = {"Uniform": None, "Persistence": "taxa_int", "OLS admissions": "score_ols", "OLS deaths": "score_death",
         "Composite": "score_comp", "Oracle admissions": "oracle_adm", "Oracle deaths": "oracle_death"}
out["bt_need"] = {}
for c in (0.1, 0.3, 0.5):
    for s, score in STRAT.items():
        f = mod.fracao(bt, score, c)
        out["bt_need"][f"{s}|{c}"] = {"adm_averted": float((bt.internacoes_alvo * f * 0.1).sum()),
                                      "deaths_in_covered_pct": float(100 * (bt.obitos_alvo * f).sum() / bt.obitos_alvo.sum())}

# --- REV-4c: coverage and performance by plan-coverage tertile and municipal size ---
bt["plan_t"] = pd.qcut(bt.cobertura_planos, 3, labels=["low", "mid", "high"]).astype(str)
bt["size"] = pd.cut(bt.pop_alvo, [0, 2e4, 1e5, np.inf], labels=["<20k", "20k-100k", ">100k"]).astype(str)
te["plan_t"] = pd.qcut(te.cobertura_planos, 3, labels=["low", "mid", "high"]).astype(str)
te["size"] = pd.cut(te.pop_alvo, [0, 2e4, 1e5, np.inf], labels=["<20k", "20k-100k", ">100k"]).astype(str)
fr = {s: mod.fracao(bt, STRAT[s], 0.3) for s in ("OLS admissions", "OLS deaths", "Composite")}
out["strata"] = {}
for col in ("plan_t", "size"):
    rows = {}
    for k, g in bt.groupby(col):
        pop = g.pop_alvo.sum()
        tk = te[te[col] == k]
        yk = tk.alvo.to_numpy(float)
        rows[k] = {"n_mun": int(len(g)), "pop_share_pct": float(100 * pop / bt.pop_alvo.sum()),
                   "plan_cov_median_pct": float(100 * g.cobertura_planos.median()),
                   "adm_ratio_mean": float(g.alvo.mean()), "death_ratio_mean": float(g.eb_obito_alvo.mean()),
                   "r2_pers": r2(yk, tk.eb_int.to_numpy(float)), "r2_ols": r2(yk, ols[tk.index])}
        for s, f in fr.items():
            rows[k][f"covered_pct_{s}"] = float(100 * (g.pop_alvo * f[g.index]).sum() / pop)
        out["strata"][col] = rows
print("STRATA", json.dumps(out["strata"], indent=0), flush=True)
print("BTNEED", json.dumps(out["bt_need"], indent=0), flush=True)

json.dump(out, open(sys.argv[2], "w"), indent=1)
print(f"REV45_DONE {time.time()-t0:.0f}s")

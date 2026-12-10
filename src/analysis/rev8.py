"""REV-8: gradient boosting (LightGBM) under the same protocol as OLS and the MLP ensemble.

Hyperparameters are fixed a priori; the number of trees is set by early stopping on a random 20% of the training
partition (as for the MLP), and the final predictor is the mean of 5 seeds. Test years 2022-2023 are used once.

Usage: python rev8.py <project_root> <out.json>
"""
import json, sys, time
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

ROOT = Path(sys.argv[1])
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "rna_mlp" / "mlp_neural_network-main")]
from datasus_pipeline import modelagem as mod  # noqa: E402
from src.metrics.classification import binary_report  # noqa: E402

FEATS = ["eb_int", "eb_int_ant", "lag_esp", "eb_obito", "taxa_int", "letalidade", "custo_medio", "perm_media",
         "pct_60mais", "cobertura_planos", "share_dm", "share_has", "share_ic", "share_dpoc",
         "log_pop", "tendencia", "covid_alvo"]
SEEDS = [1, 2, 3, 4, 5]
PARAMS = {"learning_rate": 0.05, "num_leaves": 31, "min_child_samples": 50, "feature_fraction": 0.8,
          "bagging_fraction": 0.8, "bagging_freq": 1, "lambda_l2": 1.0, "verbose": -1, "num_threads": 4}
t0 = time.time()
ci = lambda v: [float(np.percentile(v, 2.5)), float(np.median(v)), float(np.percentile(v, 97.5))]
r2 = lambda yy, p: 1 - ((yy - p) ** 2).sum() / ((yy - yy.mean()) ** 2).sum()

base = pd.read_parquet(ROOT / "data" / "features" / "brasil" / "features.parquet")
base["mun"] = base.mun.astype(str)
painel = pd.read_parquet(ROOT / "data" / "processed" / "brasil" / "painel.parquet")[["mun", "ano", "esp_int", "obs_int"]]
painel["mun"] = painel.mun.astype(str)
base = base.merge(painel.rename(columns={"ano": "ano_alvo", "esp_int": "E", "obs_int": "O"}), on=["mun", "ano_alvo"], how="left")


def fit_gbm(tr, target, objective, seed):
    """Early stopping on a random 20% of the training rows; returns booster and validation predictions."""
    rng = np.random.default_rng(seed)
    val = rng.random(len(tr)) < 0.2
    X, y = tr[FEATS].to_numpy(float), tr[target].to_numpy(float)
    p = PARAMS | {"objective": objective, "seed": seed, "bagging_seed": seed, "feature_fraction_seed": seed}
    b = lgb.train(p, lgb.Dataset(X[~val], y[~val]), num_boost_round=3000, valid_sets=[lgb.Dataset(X[val], y[val])],
                  callbacks=[lgb.early_stopping(100, verbose=False)])
    return b, b.predict(X[val], num_iteration=b.best_iteration), y[val]


def ensemble(tr, te, target, objective):
    preds, its, thr = [], [], []
    for s in SEEDS:
        b, pv, yv = fit_gbm(tr, target, objective, s)
        preds.append(b.predict(te[FEATS].to_numpy(float), num_iteration=b.best_iteration))
        its.append(b.best_iteration)
        if objective == "binary":
            grid = np.linspace(0.05, 0.95, 91)
            thr.append(grid[np.argmax([binary_report(yv.astype(int), pv >= t)["f1"] for t in grid])])
    return np.mean(preds, axis=0), its, float(np.mean(thr)) if thr else None


tr, te = base[base.ano_alvo <= 2021].reset_index(drop=True), base[base.ano_alvo > 2021].reset_index(drop=True)
y, yb = te.alvo.to_numpy(float), te.alto.to_numpy(int)
pers, ols = te.eb_int.to_numpy(float), mod.mqo(tr, FEATS)(te)
gbm, its, _ = ensemble(tr, te, "alvo", "regression")
p_gbm, its_c, thr = ensemble(tr, te, "alto", "binary")
out = {"params": PARAMS, "best_iterations_reg": its, "best_iterations_clf": its_c, "threshold": thr}
w = te.pop_alvo.to_numpy(float)
out["reg"] = {k: {"r2": r2(y, p), "rmse": float(np.sqrt(((y - p) ** 2).mean())), "mae": float(np.abs(y - p).mean()),
                  "r2_weighted": mod.r2_pond(y, p, w)} for k, p in (("persistence", pers), ("ols", ols), ("gbm", gbm))}
print("REG", out["reg"], f"{time.time()-t0:.0f}s", flush=True)

# count scale (as in rev6)
O, E = te.O.to_numpy(float), te.E.to_numpy(float)
null = E * (tr.O.sum() / tr.E.sum())


def dev(o, m):
    t = np.where(o > 0, o * np.log(np.where(o > 0, o, 1) / m), 0.0)
    return float(2 * np.sum(t - (o - m)))


big = (te.pop_alvo > 1e5).to_numpy()
out["d2"] = {k: {"all": 1 - dev(O, np.clip(p, .01, None) * E) / dev(O, null),
                 "above_100k": 1 - dev(O[big], np.clip(p[big], .01, None) * E[big]) / dev(O[big], null[big]),
                 "pred_over_obs": float((np.clip(p, .01, None) * E).sum() / O.sum())}
             for k, p in (("persistence", pers), ("ols", ols), ("gbm", gbm))}

# classification
def topq(score):
    s = pd.Series(score, index=te.index)
    return (s >= s.groupby(te.ano_alvo).transform(lambda v: v.quantile(0.75))).to_numpy(int)


f1 = lambda pred: float(binary_report(yb, pred)["f1"])
out["clf"] = {"gbm_auc": float(mod.auc(yb, p_gbm)), "gbm_f1_own": f1((p_gbm >= thr).astype(int)),
              "gbm_n_pos_own": int((p_gbm >= thr).sum()), "gbm_f1_matched": f1(topq(p_gbm)),
              "gbm_brier": float(np.mean((p_gbm - yb) ** 2)), "pers_f1_matched": f1(topq(pers)), "pers_auc": float(mod.auc(yb, pers))}
print("CLF", out["clf"], flush=True)

# backtest 2023
m23 = (te.ano_alvo == 2023).to_numpy()
bt = te[m23].copy().reset_index(drop=True)
bt["score_ols"], bt["score_gbm"] = ols[m23] * bt.taxa_esp, gbm[m23] * bt.taxa_esp
avert = lambda d, s, c: float((d.internacoes_alvo * mod.fracao(d, s, c) * 0.1).sum())
out["backtest"] = {f"{s}|{c}": avert(bt, sc, c) for c in (0.1, 0.3, 0.5)
                   for s, sc in (("Uniform", None), ("Persistence", "taxa_int"), ("OLS national", "score_ols"), ("GBM national", "score_gbm"))}
print("BT", out["backtest"], flush=True)

# municipality bootstrap
rng = np.random.default_rng(42)
idx = te.groupby("mun").indices
muns = np.array(list(idx))
B = {k: [] for k in ("d_r2_gbm_pers", "d_r2_gbm_ols", "d_auc_gbm_pers", "bt30_gbm_vs_pers", "bt30_gbm_vs_ols")}
for _ in range(1000):
    rows = np.concatenate([idx[m] for m in rng.choice(muns, len(muns))])
    yy, bb = y[rows], yb[rows]
    B["d_r2_gbm_pers"].append(r2(yy, gbm[rows]) - r2(yy, pers[rows]))
    B["d_r2_gbm_ols"].append(r2(yy, gbm[rows]) - r2(yy, ols[rows]))
    B["d_auc_gbm_pers"].append(mod.auc(bb, p_gbm[rows]) - mod.auc(bb, pers[rows]))
    d = te.iloc[rows[m23[rows]]].reset_index(drop=True)
    d["score_ols"], d["score_gbm"] = ols[rows[m23[rows]]] * d.taxa_esp, gbm[rows[m23[rows]]] * d.taxa_esp
    a_g = avert(d, "score_gbm", 0.3)
    B["bt30_gbm_vs_pers"].append(a_g / avert(d, "taxa_int", 0.3) - 1)
    B["bt30_gbm_vs_ols"].append(a_g / avert(d, "score_ols", 0.3) - 1)
out["bootstrap_ci"] = {k: ci(v) for k, v in B.items()}
print("BOOT", out["bootstrap_ci"], f"{time.time()-t0:.0f}s", flush=True)

# leave-one-region-out
out["loro"] = {}
for reg in sorted(base.regiao.unique()):
    trr = tr[tr.regiao != reg].reset_index(drop=True)
    ter = te[te.regiao == reg].reset_index(drop=True)
    g, _, _ = ensemble(trr, ter, "alvo", "regression")
    yr = ter.alvo.to_numpy(float)
    out["loro"][reg] = {"persistence": r2(yr, ter.eb_int.to_numpy(float)), "ols": r2(yr, mod.mqo(trr, FEATS)(ter)), "gbm": r2(yr, g)}
print("LORO", out["loro"], flush=True)

# feature importance (gain), mean over seeds, regression
imp = np.zeros(len(FEATS))
for s in SEEDS:
    b, _, _ = fit_gbm(tr, "alvo", "regression", s)
    imp += b.feature_importance("gain")
out["importance_gain_share"] = dict(sorted(zip(FEATS, map(float, imp / imp.sum())), key=lambda kv: -kv[1]))

json.dump(out, open(sys.argv[2], "w"), indent=1)
print(f"REV8_DONE {time.time()-t0:.0f}s")

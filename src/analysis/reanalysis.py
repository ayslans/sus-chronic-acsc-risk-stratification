"""Re-analysis for the three blocking review issues (B1 OLS in operational tasks, B2 audit exclusion,
B3 persistence as comparator with CIs). Reuses the project's own modelling code (datasus_pipeline.modelagem).

Usage: python reanalysis.py <project_root> <out.json>
"""
import json, sys, time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(sys.argv[1])
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "rna_mlp" / "mlp_neural_network-main")]
from datasus_pipeline import modelagem as mod  # noqa: E402
from src.metrics.classification import binary_report  # noqa: E402
from src.utils.split import stratified_split  # noqa: E402

FEATS = ["eb_int", "eb_int_ant", "lag_esp", "eb_obito", "taxa_int", "letalidade", "custo_medio", "perm_media",
         "pct_60mais", "cobertura_planos", "share_dm", "share_has", "share_ic", "share_dpoc",
         "log_pop", "tendencia", "covid_alvo"]
SEEDS = [1, 2, 3, 4, 5]
t0 = time.time()
base = pd.read_parquet(ROOT / "data" / "features" / "brasil" / "features.parquet")
tr, te = base[base.ano_alvo <= 2021].reset_index(drop=True), base[base.ano_alvo > 2021].reset_index(drop=True)
y, yb = te.alvo.to_numpy(float), te.alto.to_numpy(int)
out = {"n_train": len(tr), "n_test": len(te), "backtest_training_target_years": "2017-2021"}

# --- regression: persistence, OLS, MLP ensemble (reproduction check) ---
pers = te.eb_int.to_numpy(float)
ols = mod.mqo(tr, FEATS)(te)
mlp_models = [mod.ajustar(tr, FEATS, "reg", s) for s in SEEDS]
mlp = np.mean([m["prever"](te) for m in mlp_models], axis=0)
r2 = lambda yy, p: 1 - ((yy - p) ** 2).sum() / ((yy - yy.mean()) ** 2).sum()
out["r2"] = {"persistence": r2(y, pers), "ols": r2(y, ols), "mlp": r2(y, mlp)}
print("R2", out["r2"], f"{time.time()-t0:.0f}s", flush=True)

# --- classification: persistence, logistic (OLS counterpart), MLP ensemble ---
def logistic_fit(X, yy, l2=1e-4, it=50):
    Xd = np.c_[np.ones(len(X)), X]
    b = np.zeros(Xd.shape[1])
    for _ in range(it):
        p = 1 / (1 + np.exp(-np.clip(Xd @ b, -30, 30)))
        W = p * (1 - p)
        H = Xd.T @ (Xd * W[:, None]) + l2 * np.eye(len(b))
        step = np.linalg.solve(H, Xd.T @ (yy - p) - l2 * b)
        b += step
        if np.abs(step).max() < 1e-8:
            break
    return b

Xtr_all = tr[FEATS].to_numpy(float)
mu, sd = Xtr_all.mean(0), Xtr_all.std(0)
Z = lambda d: (d[FEATS].to_numpy(float) - mu) / sd
ytr_b = tr.alto.to_numpy(int)
# threshold chosen on a stratified 20% hold-out (same rule as the MLP), final model on the whole training set
xa, xv, ya, yv = stratified_split(Z(tr), ytr_b, 0.2, np.random.default_rng(1))
bv = logistic_fit(xa, ya)
pv = 1 / (1 + np.exp(-(np.c_[np.ones(len(xv)), xv] @ bv)))
grid = np.linspace(0.05, 0.95, 91)
thr_log = float(grid[np.argmax([binary_report(yv, pv >= t)["f1"] for t in grid])])
blog = logistic_fit(Z(tr), ytr_b)
p_log = 1 / (1 + np.exp(-(np.c_[np.ones(len(te)), Z(te)] @ blog)))
clf_models = [mod.ajustar(tr, FEATS, "clf", s) for s in SEEDS]
p_mlp = np.mean([m["prever"](te) for m in clf_models], axis=0)
thr_mlp = float(np.mean([m["limiar"] for m in clf_models]))
print("clf fitted", f"{time.time()-t0:.0f}s", flush=True)


def topq(score, frame):
    """Matched operating point: flag the top 25% of the score within each target year."""
    s = pd.Series(score, index=frame.index)
    return (s >= s.groupby(frame.ano_alvo).transform(lambda v: v.quantile(0.75))).to_numpy(int)


def clf_metrics(pred, score):
    r = binary_report(yb, pred)
    return {k: float(r[k]) for k in ("accuracy", "precision", "recall", "specificity", "f1")} | {
        "auc": float(mod.auc(yb, score)), "n_pos_pred": int(np.sum(pred))}


brier = lambda p: float(np.mean((p - yb) ** 2))
out["clf"] = {
    "persistence": clf_metrics(te.alto_atual.to_numpy(int), pers),
    "logistic_own_threshold": clf_metrics((p_log >= thr_log).astype(int), p_log) | {"threshold": thr_log, "brier": brier(p_log)},
    "mlp_own_threshold": clf_metrics((p_mlp >= thr_mlp).astype(int), p_mlp) | {"threshold": thr_mlp, "brier": brier(p_mlp)},
    "ols_matched": clf_metrics(topq(ols, te), ols),
    "logistic_matched": clf_metrics(topq(p_log, te), p_log),
    "mlp_matched": clf_metrics(topq(p_mlp, te), p_mlp),
    "persistence_matched": clf_metrics(topq(pers, te), pers),
}
dec = pd.qcut(p_log, 10, labels=False, duplicates="drop")
out["logistic_calibration_mae"] = float(pd.DataFrame({"p": p_log, "y": yb, "d": dec}).groupby("d").mean().eval("abs(p - y)").mean())
print("CLF", json.dumps(out["clf"], indent=0)[:2000], flush=True)

# --- municipality bootstrap of differences versus persistence (1,000 resamples) ---
rng = np.random.default_rng(42)
muns = te.mun.unique()
idx = te.groupby("mun").indices
pm, om, mm = topq(pers, te), topq(ols, te), topq(p_mlp, te)
f1 = lambda yy, pp: binary_report(yy, pp)["f1"]
B = {"d_r2_ols": [], "d_r2_mlp": [], "d_r2_mlp_ols": [], "d_auc_ols": [], "d_auc_log": [], "d_auc_mlp": [],
     "d_f1m_ols": [], "d_f1m_mlp": []}
for _ in range(1000):
    rows = np.concatenate([idx[m] for m in rng.choice(muns, len(muns))])
    yy, bb = y[rows], yb[rows]
    B["d_r2_ols"].append(r2(yy, ols[rows]) - r2(yy, pers[rows]))
    B["d_r2_mlp"].append(r2(yy, mlp[rows]) - r2(yy, pers[rows]))
    B["d_r2_mlp_ols"].append(r2(yy, mlp[rows]) - r2(yy, ols[rows]))
    a_p = mod.auc(bb, pers[rows])
    B["d_auc_ols"].append(mod.auc(bb, ols[rows]) - a_p)
    B["d_auc_log"].append(mod.auc(bb, p_log[rows]) - a_p)
    B["d_auc_mlp"].append(mod.auc(bb, p_mlp[rows]) - a_p)
    B["d_f1m_ols"].append(f1(bb, om[rows]) - f1(bb, pm[rows]))
    B["d_f1m_mlp"].append(f1(bb, mm[rows]) - f1(bb, pm[rows]))
out["bootstrap_ci"] = {k: [float(np.percentile(v, 2.5)), float(np.median(v)), float(np.percentile(v, 97.5))] for k, v in B.items()}
print("BOOT", out["bootstrap_ci"], f"{time.time()-t0:.0f}s", flush=True)

# --- 2023 backtest: OLS added; with and without audit municipalities ---
audit = pd.read_csv(ROOT / "output" / "validacao" / "tables" / "B1_auditoria_municipios.csv", dtype={"mun": str})
flag = set(audit.loc[audit.auditar.astype(bool), "mun"])
mask23 = (te.ano_alvo == 2023).to_numpy()
bt = te[mask23].copy()
bt["score_mlp"] = mlp[mask23] * bt.taxa_esp
bt["score_ols"] = ols[mask23] * bt.taxa_esp
bt["score_oracle"] = bt.internacoes_alvo / bt.pop_alvo
bt["flag"] = bt.mun.astype(str).isin(flag)
STRAT = {"Uniform": (None, None), "Persistence": ("taxa_int", None), "OLS national": ("score_ols", None),
         "OLS state quota": ("score_ols", "uf"), "MLP national": ("score_mlp", None),
         "MLP state quota": ("score_mlp", "uf"), "Oracle": ("score_oracle", None)}


def backtest(df):
    res, share_flag, cost = {}, {}, {}
    for c in (0.1, 0.3, 0.5):
        for s, (score, por) in STRAT.items():
            f = mod.fracao(df, score, c, por)
            n = df.internacoes_alvo * f * 0.1
            res[f"{s}|{c}"] = float(n.sum())
            share_flag[f"{s}|{c}"] = float(n[df.flag].sum() / n.sum())
            cost[f"{s}|{c}"] = float((n * df.custo_medio_alvo).sum())
    return res, share_flag, cost

out["backtest_all"], out["backtest_flag_share"], out["backtest_cost_all"] = backtest(bt)
out["backtest_no_audit"], _, out["backtest_cost_no_audit"] = backtest(bt[~bt.flag].copy())
out["n_flag_in_bt"] = int(bt.flag.sum())

# bootstrap CI of (model - persistence)/persistence and model/uniform at 30% coverage
rng = np.random.default_rng(7)
R = {k: [] for k in ("ols_vs_pers", "mlp_vs_pers", "ols_vs_unif", "pers_vs_unif")}
bmun = bt.mun.to_numpy()
for _ in range(1000):
    d = bt.iloc[rng.integers(0, len(bt), len(bt))].reset_index(drop=True)
    a = {s: float((d.internacoes_alvo * mod.fracao(d, STRAT[s][0], 0.3) * 0.1).sum())
         for s in ("Uniform", "Persistence", "OLS national", "MLP national")}
    R["ols_vs_pers"].append(a["OLS national"] / a["Persistence"] - 1)
    R["mlp_vs_pers"].append(a["MLP national"] / a["Persistence"] - 1)
    R["ols_vs_unif"].append(a["OLS national"] / a["Uniform"])
    R["pers_vs_unif"].append(a["Persistence"] / a["Uniform"])
out["backtest_ci_30"] = {k: [float(np.percentile(v, 2.5)), float(np.median(v)), float(np.percentile(v, 97.5))] for k, v in R.items()}

json.dump(out, open(sys.argv[2], "w"), indent=1)
print("BACKTEST", json.dumps({k: v for k, v in out.items() if k.startswith("backtest")}, indent=0), flush=True)
print(f"REANALYSIS_DONE {time.time()-t0:.0f}s")

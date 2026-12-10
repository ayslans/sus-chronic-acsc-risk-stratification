"""Standardised OLS coefficients (train: target years <= 2021) with municipality-cluster bootstrap CIs and VIFs.

Usage: python ols_coef.py <features.parquet> <out.json>
Reproduces modelagem.mqo (features standardised with training mean/std, intercept, lstsq).
"""
import json, sys
import numpy as np
import pandas as pd

FEATS = ["eb_int", "eb_int_ant", "lag_esp", "eb_obito", "taxa_int", "letalidade", "custo_medio", "perm_media",
         "pct_60mais", "cobertura_planos", "share_dm", "share_has", "share_ic", "share_dpoc",
         "log_pop", "tendencia", "covid_alvo"]
df = pd.read_parquet(sys.argv[1])
tr, te = df[df.ano_alvo <= 2021], df[df.ano_alvo > 2021]
X = tr[FEATS].to_numpy(float)
mu, sd = X.mean(0), X.std(0)


def fit(Xr, y):
    return np.linalg.lstsq(np.c_[np.ones(len(Xr)), (Xr - mu) / sd], y, rcond=None)[0]


beta = fit(X, tr.alvo.to_numpy(float))
yhat = np.c_[np.ones(len(te)), (te[FEATS].to_numpy(float) - mu) / sd] @ beta
y = te.alvo.to_numpy(float)
r2 = 1 - ((y - yhat) ** 2).sum() / ((y - y.mean()) ** 2).sum()
print(f"train {len(tr):,} test {len(te):,} test R2 {r2:.4f} (expected 0.683)")
assert abs(r2 - 0.6834) < 0.002, r2

rng = np.random.default_rng(42)
muns = tr.mun.unique()
idx = tr.groupby("mun").indices
boot = []
for _ in range(1000):
    rows = np.concatenate([idx[m] for m in rng.choice(muns, len(muns))])
    boot.append(fit(X[rows], tr.alvo.to_numpy(float)[rows]))
lo, hi = np.percentile(np.array(boot)[:, 1:], [2.5, 97.5], axis=0)

Z = (X - mu) / sd
vif = [1 / (1 - (1 - ((Z[:, j] - np.c_[np.ones(len(Z)), np.delete(Z, j, 1)] @ np.linalg.lstsq(
    np.c_[np.ones(len(Z)), np.delete(Z, j, 1)], Z[:, j], rcond=None)[0]) ** 2).sum() / (Z[:, j] ** 2).sum()))
       for j in range(len(FEATS))]
corr = pd.DataFrame(Z, columns=FEATS).corr()
out = {"n_train": len(tr), "n_test": len(te), "r2_test": r2, "intercept": beta[0],
       "coef": {f: {"b": beta[i + 1], "lo": lo[i], "hi": hi[i], "vif": vif[i]} for i, f in enumerate(FEATS)},
       "corr_eb_int": corr["eb_int"].round(3).to_dict(), "target_sd_train": float(tr.alvo.std())}
json.dump(out, open(sys.argv[2], "w"), indent=1, default=float)
for f, v in out["coef"].items():
    print(f"{f:18s} {v['b']:+.4f} [{v['lo']:+.4f}, {v['hi']:+.4f}] VIF {v['vif']:.1f}")
print("OLS_DONE")

"""REV-10 minor analyses: EB-adjusted Moran (Assuncao-Reis), LISA with 9,999 permutations and FDR, temporal hold-out
for early stopping (MLP and GBM), OLS without the crude rate, SIM ill-defined causes and death-count reconciliation.

Usage: python rev10.py <project_root> <out.json>
"""
import json, sys, time
from collections import defaultdict
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

ROOT = Path(sys.argv[1])
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "rna_mlp" / "mlp_neural_network-main")]
from datasus_pipeline import modelagem as mod  # noqa: E402
from src.utils.scaler import StandardScaler  # noqa: E402

FEATS = ["eb_int", "eb_int_ant", "lag_esp", "eb_obito", "taxa_int", "letalidade", "custo_medio", "perm_media",
         "pct_60mais", "cobertura_planos", "share_dm", "share_has", "share_ic", "share_dpoc",
         "log_pop", "tendencia", "covid_alvo"]
CATS = ["E10", "E11", "E12", "E13", "E14", "I50", "I10", "I11", "I12", "I13", "I15", "J44"]
t0 = time.time()
out = {}
rng = np.random.default_rng(2026)
r2 = lambda yy, p: 1 - ((yy - p) ** 2).sum() / ((yy - yy.mean()) ** 2).sum()

# ---------- 1. spatial: Queen adjacency from the LISA mesh, Moran, EB Moran, LISA ----------
geo = json.load(open(ROOT / "output" / "brasil" / "tables" / "mapa_lisa_brasil.geojson", encoding="utf-8"))
feats = geo["features"]
muns = [f["properties"]["mun"] for f in feats]
x = np.array([f["properties"]["eb_int_periodo"] for f in feats], float)
orig_cls = pd.Series([f["properties"]["lisa_eb_int_periodo"] for f in feats]).value_counts().to_dict()
vert, cent = defaultdict(set), []
for i, f in enumerate(feats):
    g = f["geometry"]
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    pts = [tuple(np.round(p, 6)) for poly in polys for ring in poly for p in ring]
    for p in pts:
        vert[p].add(i)
    cent.append(np.mean(pts, axis=0))
cent = np.array(cent)
nb = [set() for _ in feats]
for s in vert.values():
    for i in s:
        nb[i] |= s - {i}
islands = [i for i in range(len(nb)) if not nb[i]]
for i in islands:  # nearest neighbour (k=1), symmetric
    d = ((cent - cent[i]) ** 2).sum(1)
    d[i] = np.inf
    j = int(np.argmin(d))
    nb[i].add(j), nb[j].add(i)
nb = [np.array(sorted(s)) for s in nb]
n = len(nb)
out["adjacency"] = {"n": n, "islands": len(islands), "mean_neighbours": float(np.mean([len(s) for s in nb]))}


def moran(v, perms=999):
    z = v - v.mean()
    lag = np.array([z[s].mean() for s in nb])
    I = float((z * lag).sum() / (z ** 2).sum())
    sim = []
    for _ in range(perms):
        zp = rng.permutation(z)
        sim.append((zp * np.array([zp[s].mean() for s in nb])).sum() / (zp ** 2).sum())
    sim = np.array(sim)
    return {"I": I, "p": float(((sim >= I).sum() + 1) / (perms + 1)), "perm_mean": float(sim.mean())}


out["moran_eb_ratio"] = moran(x)
painel = pd.read_parquet(ROOT / "data" / "processed" / "brasil" / "painel.parquet")
painel["mun"] = painel.mun.astype(str)
tot = painel.groupby("mun")[["obs_int", "esp_int"]].sum().reindex(muns)
O, E = tot.obs_int.to_numpy(float), tot.esp_int.to_numpy(float)
b = O.sum() / E.sum()
p = O / E
s2 = (E * (p - b) ** 2).sum() / E.sum()
a = s2 - b / E.mean()
v_ar = (a if a > 0 else 0) + b / E
z_ar = (p - b) / np.sqrt(v_ar)
out["moran_assuncao_reis"] = moran(z_ar) | {"a": float(a), "b": float(b)}
print("MORAN", out["moran_eb_ratio"], out["moran_assuncao_reis"], f"{time.time()-t0:.0f}s", flush=True)


def lisa(v, perms):
    z = (v - v.mean()) / v.std()
    lag = np.array([z[s].mean() for s in nb])
    Ii = z * lag
    pv = np.empty(n)
    for i in range(n):
        k = len(nb[i])
        draw = rng.integers(0, n - 1, (perms, k))
        draw += draw >= i  # exclude i itself
        Ip = z[i] * z[draw].mean(1)
        larger = (Ip >= Ii[i]).sum()
        larger = min(larger, perms - larger)
        pv[i] = (larger + 1) / (perms + 1)
    q = np.where(z > 0, np.where(lag > 0, "HH", "HL"), np.where(lag > 0, "LH", "LL"))
    srt = np.sort(pv)
    ok = srt <= 0.05 * np.arange(1, n + 1) / n
    crit = float(srt[ok].max()) if ok.any() else 0.0
    res = {"p<0.05": pd.Series(q[pv < 0.05]).value_counts().to_dict(),
           "fdr": pd.Series(q[pv <= crit]).value_counts().to_dict(), "fdr_critical_p": crit, "min_p": float(pv.min())}
    return res


out["lisa_999"] = lisa(x, 999)
out["lisa_9999"] = lisa(x, 9999)
out["lisa_original_classes"] = orig_cls
print("LISA", out["lisa_999"], out["lisa_9999"], orig_cls, f"{time.time()-t0:.0f}s", flush=True)

# ---------- 2. OLS without the crude admission rate ----------
base = pd.read_parquet(ROOT / "data" / "features" / "brasil" / "features.parquet")
tr, te = base[base.ano_alvo <= 2021].reset_index(drop=True), base[base.ano_alvo > 2021].reset_index(drop=True)
y = te.alvo.to_numpy(float)
F2 = [f for f in FEATS if f != "taxa_int"]


def ols_coef(d, feats):
    X = d[feats].to_numpy(float)
    Xs = (X - X.mean(0)) / X.std(0)
    beta = np.linalg.lstsq(np.c_[np.ones(len(d)), Xs], d.alvo.to_numpy(float), rcond=None)[0][1:]
    vif = np.diag(np.linalg.inv(np.corrcoef(Xs.T)))
    return dict(zip(feats, map(float, beta))), dict(zip(feats, map(float, vif)))


beta2, vif2 = ols_coef(tr, F2)
out["ols_without_crude_rate"] = {"r2_test": r2(y, mod.mqo(tr, F2)(te)), "r2_test_full": r2(y, mod.mqo(tr, FEATS)(te)),
                                 "coef_eb_int": beta2["eb_int"], "vif_eb_int": vif2["eb_int"],
                                 "coef_lag_esp": beta2["lag_esp"], "max_vif": max(vif2.values())}
print("OLS", out["ols_without_crude_rate"], flush=True)

# ---------- 3. temporal hold-out (target year 2021) for early stopping ----------
val = (tr.ano_alvo == 2021).to_numpy()
X, yt = tr[FEATS].to_numpy(float), tr.alvo.to_numpy(float)
preds = []
for seed in [1, 2, 3, 4, 5]:
    np.random.seed(seed)
    sx, sy = StandardScaler().fit(X[~val]), StandardScaler().fit(yt[~val].reshape(-1, 1))
    fy = lambda v: sy.transform(v.reshape(-1, 1)).T
    net = mod.construir(X.shape[1], "reg")
    mod.treinar(net, sx.transform(X[~val]).T, fy(yt[~val]), sx.transform(X[val]).T, fy(yt[val]))
    preds.append(sy.inverse_transform(net.predict(sx.transform(te[FEATS].to_numpy(float)).T).T).ravel())
    print("mlp seed", seed, f"{time.time()-t0:.0f}s", flush=True)
mlp_t = np.mean(preds, axis=0)
PARAMS = {"objective": "regression", "learning_rate": 0.05, "num_leaves": 31, "min_child_samples": 50, "feature_fraction": 0.8,
          "bagging_fraction": 0.8, "bagging_freq": 1, "lambda_l2": 1.0, "verbose": -1, "num_threads": 4}
gb = []
for seed in [1, 2, 3, 4, 5]:
    bst = lgb.train(PARAMS | {"seed": seed}, lgb.Dataset(X[~val], yt[~val]), 3000, valid_sets=[lgb.Dataset(X[val], yt[val])],
                    callbacks=[lgb.early_stopping(100, verbose=False)])
    gb.append(bst.predict(te[FEATS].to_numpy(float), num_iteration=bst.best_iteration))
out["temporal_early_stopping"] = {"mlp_r2": r2(y, mlp_t), "gbm_r2": r2(y, np.mean(gb, axis=0)),
                                  "reference_random_holdout": {"mlp": 0.678, "gbm": 0.700}}
print("TEMPORAL", out["temporal_early_stopping"], flush=True)

# ---------- 4. SIM: ill-defined causes and reconciliation of the death counts ----------
valid = set(base.mun.astype(str))
reg = base.drop_duplicates("mun").set_index(base.drop_duplicates("mun").mun.astype(str)).regiao
rows = []
for f in sorted((ROOT / "data" / "raw" / "sim-do").glob("uf=*/ano=*/part.parquet")):
    d = pd.read_parquet(f, columns=["CODMUNRES", "CAUSABAS", "IDADE"])
    d["ano"] = int(f.parent.name.split("=")[1])
    rows.append(d)
sim = pd.concat(rows, ignore_index=True)
sim = sim[sim.ano.between(2015, 2023)]
sim["mun"] = sim.CODMUNRES.str[:6]
sim["ill"] = sim.CAUSABAS.str[:1] == "R"
sim["reg"] = sim.mun.map(reg)
out["sim_ill_defined"] = {"all_deaths": int(len(sim)), "share_R00_R99": float(sim.ill.mean()),
                          "by_region": sim.groupby("reg").ill.mean().round(4).to_dict(),
                          "by_year": sim.groupby("ano").ill.mean().round(4).to_dict()}
cond = sim[sim.CAUSABAS.str[:3].isin(CATS)]
out["sim_condition_deaths"] = {"total": int(len(cond)), "valid_residence": int(cond.mun.isin(valid).sum()),
                               "invalid_or_missing_residence": int((~cond.mun.isin(valid)).sum()),
                               "missing_age": int(cond.IDADE.isna().sum() + (cond.IDADE.fillna("").str.strip() == "").sum()),
                               "examples_invalid": cond.loc[~cond.mun.isin(valid), "CODMUNRES"].value_counts().head(8).to_dict()}
print("SIM", out["sim_ill_defined"], out["sim_condition_deaths"], flush=True)

json.dump(out, open(sys.argv[2], "w"), indent=1, default=str)
print(f"REV10_DONE {time.time()-t0:.0f}s")

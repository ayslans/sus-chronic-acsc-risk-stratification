"""Figures for the IEEE Access manuscript (English or Brazilian Portuguese), built from the project's output/brasil tables.

Usage: python make_figures.py <tables_dir> <figures_out_dir> [en|pt]
"""
import json, sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import PolyCollection
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter

T, OUT = Path(sys.argv[1]), Path(sys.argv[2])
PTBR = len(sys.argv) > 3 and sys.argv[3] == "pt"
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["STIXGeneral", "Times New Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix", "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8,
    "legend.fontsize": 7, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "axes.spines.top": False, "axes.spines.right": False, "savefig.bbox": "tight",
    "axes.linewidth": 0.6, "lines.linewidth": 1.1, "lines.markersize": 3.5,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "pdf.fonttype": 42,
})
# Okabe-Ito colorblind-safe palette
C = ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9", "#000000"]
MARK = ["o", "s", "^", "D", "v"]

# Portuguese labels; English is the default
PT = {
    "Year": "Ano", "SUS admissions per 10,000": "Internações no SUS por 10.000",
    "(a) Crude admission rate by condition": "(a) Taxa bruta de internação por condição",
    "Age-standardized O/E": "O/E padronizada por idade", "(b) Admission O/E ratio by region": "(b) Razão O/E de internação por região",
    "$R^2$ on held-out region": "$R^2$ na região deixada de fora",
    "Share of national population covered": "Parcela da população nacional coberta",
    "Averted admissions (thousands)": "Internações evitadas (milhares)",
    "(a) 2023 backtest, RR = 0.90": "(a) Teste retrospectivo de 2023, RR = 0,90",
    "(b) Population covered by region at 30% national coverage": "(b) População coberta por região com 30% de cobertura nacional",
    "Expected (O/E = 1)": "Esperado (O/E = 1)", "75th percentile": "Percentil 75",
    "EB-smoothed admission O/E, 2015-2023 (clipped at 5)": "O/E de internação suavizada por BE, 2015–2023 (truncada em 5)",
    "Municipalities": "Municípios", "Admission O/E": "O/E de internação", "Death O/E": "O/E de óbito",
    "Plan coverage (%)": "Cobertura de planos (%)", "Private plan coverage (%)": "Cobertura de planos privados (%)",
    "Perfect calibration": "Calibração perfeita", "MLP ensemble": "Conjunto de MLPs",
    "Mean predicted probability (decile)": "Probabilidade prevista média (decil)", "Observed frequency": "Frequência observada",
    "Low": "Baixo", "High": "Alto", "Predicted": "Previsto", "Observed": "Observado", "Persistence": "Persistência",
    "Predicted 2024 O/E": "O/E prevista para 2024",
}
t = lambda s: PT.get(s, s) if PTBR else s
num = lambda x, d=2: f"{x:.{d}f}".replace(".", ",") if PTBR else f"{x:.{d}f}"
comma_axis = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))


def loc(ax, axes="xy"):
    """Decimal comma on numeric axes of the Portuguese figures."""
    if PTBR:
        for a in axes:
            (ax.xaxis if a == "x" else ax.yaxis).set_major_formatter(comma_axis)


REG = {"Centro-Oeste": "Center-West", "Nordeste": "Northeast", "Norte": "North", "Sudeste": "Southeast", "Sul": "South"}
COND = {"Insuficiência cardíaca": "Heart failure", "Diabetes": "Diabetes", "DPOC": "COPD", "Hipertensão": "Hypertension"}
STRAT = {"Uniforme": "Uniform", "Persistência": "Persistence", "MLP nacional": "MLP (national)",
         "MLP cota por UF": "MLP (state quota)", "Oráculo": "Oracle"}
STRAT_PT = {"Uniforme": "Uniforme", "Persistência": "Persistência", "MLP nacional": "MLP (nacional)",
            "MLP cota por UF": "MLP (cota estadual)", "Oráculo": "Oráculo"}
MODEL = {"Persistência": "Persistence", "MQO (NumPy)": "OLS", "MLP ensemble": "MLP ensemble"}
MODEL_PT = {"Persistência": "Persistência", "MQO (NumPy)": "MQO", "MLP ensemble": "Conjunto de MLPs"}
lab = lambda d, pt=None: {k: ((pt or {}).get(k, k) if PTBR else v) for k, v in d.items()}
REG_L, COND_L, STRAT_L, MODEL_L = lab(REG), lab(COND), lab(STRAT, STRAT_PT), lab(MODEL, MODEL_PT)

# Fig. 1: burden trends
carga = pd.read_csv(T / "carga_ano_grupo.csv")
reg = pd.read_csv(T / "razao_regiao_ano.csv")
fig, ax = plt.subplots(1, 2, figsize=(7.16, 2.6))
for i, (pt, name) in enumerate(COND_L.items()):
    d = carga[carga.grupo == pt]
    ax[0].plot(d.ano, d.taxa_int_10mil, marker=MARK[i], ms=3, color=C[i], label=name)
for i, (pt, name) in enumerate(REG_L.items()):
    d = reg[reg.regiao == pt]
    ax[1].plot(d.ano, d.razao_int, marker=MARK[i], ms=3, color=C[i], label=name)
ax[1].axhline(1, ls="--", lw=0.8, color="grey")
for a in ax:
    a.axvspan(2019.5, 2021.5, color="0.9", zorder=0)
    a.set_xticks(range(2015, 2024))
    a.set_xlabel(t("Year"))
    loc(a, "y")
ax[0].set_ylabel(t("SUS admissions per 10,000"))
ax[0].set_title(t("(a) Crude admission rate by condition"))
ax[1].set_ylabel(t("Age-standardized O/E"))
ax[1].set_title(t("(b) Admission O/E ratio by region"))
for a in ax:
    a.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.22))
fig.savefig(OUT / "fig_burden.pdf")
plt.close(fig)

# Fig. 2: LISA map of admissions (EB-smoothed O/E over 2015-2023)
gj = json.load(open(T / "mapa_lisa_brasil.geojson", encoding="utf-8"))
LISA = {"Alto-Alto": ("High-High", "#D55E00"), "Baixo-Baixo": ("Low-Low", "#0072B2"),
        "Alto-Baixo": ("High-Low", "#E69F00"), "Baixo-Alto": ("Low-High", "#56B4E9"),
        "Não significativo": ("Not significant", "#EEEEEE")}
LISA_PT = {"Alto-Alto": "Alto-alto", "Baixo-Baixo": "Baixo-baixo", "Alto-Baixo": "Alto-baixo",
           "Baixo-Alto": "Baixo-alto", "Não significativo": "Não significativo"}
polys, colors, counts = [], [], {k: 0 for k in LISA}
for f in gj["features"]:
    cls = f["properties"]["lisa_eb_int_periodo"]
    counts[cls] += 1
    g = f["geometry"]
    rings = [p[0] for p in g["coordinates"]] if g["type"] == "MultiPolygon" else [g["coordinates"][0]]
    for r in rings:
        polys.append(np.asarray(r)[:, :2])
        colors.append(LISA[cls][1])
fig, ax = plt.subplots(figsize=(3.5, 3.5))
ax.add_collection(PolyCollection(polys, facecolors=colors, edgecolors="none"))
ax.autoscale_view()
ax.set_aspect("equal")
ax.axis("off")
fmtn = lambda n: f"{n:,}".replace(",", ".") if PTBR else f"{n:,}"
ax.legend(handles=[Patch(color=v[1], label=f"{LISA_PT[k] if PTBR else v[0]} ({fmtn(counts[k])})") for k, v in LISA.items()],
          frameon=False, loc="lower left")
fig.savefig(OUT / "fig_lisa.pdf")
plt.close(fig)

# Fig. 3: leave-one-region-out R2
lo = pd.read_csv(T / "validacao_fora_da_regiao.csv")
fig, ax = plt.subplots(figsize=(3.5, 2.2))
x = np.arange(len(REG))
for i, (pt, name) in enumerate(MODEL_L.items()):
    vals = [lo[(lo.regiao_teste == r) & (lo.modelo == pt)].R2.item() for r in REG]
    ax.bar(x + (i - 1) * 0.26, vals, 0.26, color=C[i], hatch=["", "//", ".."][i], edgecolor="black", lw=0.4, label=name)
ax.set_xticks(x, list(REG_L.values()), rotation=20, ha="right")
ax.set_ylim(0.4, 0.8)
loc(ax, "y")
ax.set_ylabel(t("$R^2$ on held-out region"))
ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.15))
fig.savefig(OUT / "fig_lorr.pdf")
plt.close(fig)

# Fig. 4: targeting backtest and regional coverage
bt = pd.read_csv(T / "cenarios_backtest_2023.csv")
bt = bt[np.isclose(bt.RR, 0.9)]
cov = pd.read_csv(T / "cobertura_por_regiao_backtest.csv")
fig, ax = plt.subplots(1, 2, figsize=(7.16, 2.4), gridspec_kw={"width_ratios": [1.1, 1]})
x = np.arange(3)
for i, (pt, name) in enumerate(STRAT_L.items()):
    vals = [bt[(bt.cobertura == c) & (bt.estrategia == pt)].int_evitadas.item() / 1000 for c in (0.1, 0.3, 0.5)]
    ax[0].bar(x + (i - 2) * 0.16, vals, 0.16, color=C[i], hatch=["", "//", "..", "xx", "\\\\"][i], edgecolor="black", lw=0.4, label=name)
ax[0].set_xticks(x, ["10%", "30%", "50%"])
ax[0].set_xlabel(t("Share of national population covered"))
ax[0].set_ylabel(t("Averted admissions (thousands)"))
ax[0].set_title(t("(a) 2023 backtest, RR = 0.90"))
ax[0].legend(frameon=False, fontsize=6.5)
m = cov[cov.cobertura == 0.3].set_index("estrategia").loc[list(STRAT), list(REG)] * 100
ax[1].imshow(m.values, cmap="Greens", vmin=0, vmax=55)
for (r, c), v in np.ndenumerate(m.values):
    ax[1].text(c, r, f"{v:.0f}%", ha="center", va="center", fontsize=7, color="white" if v > 38 else "black")
ax[1].set_xticks(range(5), list(REG_L.values()), rotation=25, ha="right")
ax[1].set_yticks(range(5), list(STRAT_L.values()))
ax[1].set_title(t("(b) Population covered by region at 30% national coverage"))
for s in ax[1].spines.values():
    s.set_visible(False)
fig.savefig(OUT / "fig_targeting.pdf")
plt.close(fig)

# Fig. 5: distribution of the period O/E ratio across municipalities (target scale)
V = T.parent.parent / "validacao" / "tables"
rk = pd.read_csv(T / "ranking_municipios.csv")
fig, ax = plt.subplots(figsize=(3.5, 2.3))
eb = rk.eb_int_periodo.clip(upper=5)
ax.hist(eb, bins=60, color=C[0], edgecolor="white", lw=0.3)
q75 = rk.eb_int_periodo.quantile(0.75)
ax.axvline(1, color="black", ls="--", lw=0.8, label=t("Expected (O/E = 1)"))
ax.axvline(q75, color=C[3], ls=":", lw=1.2, label=f"{t('75th percentile')} ({num(q75)})")
ax.set_xlabel(t("EB-smoothed admission O/E, 2015-2023 (clipped at 5)"))
ax.set_ylabel(t("Municipalities"))
loc(ax, "x")
ax.legend(frameon=False)
fig.savefig(OUT / "fig_oe_dist.pdf")
plt.close(fig)
print("period O/E: median %.3f, p75 %.3f, share>1 %.3f, n>5 %d" % (
    rk.eb_int_periodo.median(), q75, (rk.eb_int_periodo > 1).mean(), (rk.eb_int_periodo > 5).sum()))

# Fig. 6: regional admission vs death O/E and private plan coverage
rs = reg.groupby("regiao")[["obs_int", "esp_int", "obs_obito", "esp_obito", "benef_planos", "pop"]].sum()
fig, ax = plt.subplots(figsize=(3.5, 2.3))
x = np.arange(len(REG))
ax.bar(x - 0.18, (rs.obs_int / rs.esp_int)[list(REG)], 0.36, color=C[0], edgecolor="black", lw=0.4, label=t("Admission O/E"))
ax.bar(x + 0.18, (rs.obs_obito / rs.esp_obito)[list(REG)], 0.36, color=C[1], hatch="//", edgecolor="black", lw=0.4, label=t("Death O/E"))
ax.axhline(1, ls="--", lw=0.8, color="grey")
ax2 = ax.twinx()
ax2.plot(x, (rs.benef_planos / rs["pop"])[list(REG)] * 100, "kD-", ms=4, lw=1, label=t("Plan coverage (%)"))
ax2.set_ylabel(t("Private plan coverage (%)"))
ax2.set_ylim(0, 45)
ax.set_xticks(x, list(REG_L.values()), rotation=20, ha="right")
ax.set_ylabel(t("Age-standardized O/E"))
ax.set_ylim(0, 1.6)
loc(ax, "y")
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, frameon=False, ncol=3, fontsize=6, loc="upper center", bbox_to_anchor=(0.5, 1.13))
ax2.spines["right"].set_visible(True)
fig.savefig(OUT / "fig_regions.pdf")
plt.close(fig)

# Fig. 7: calibration of the top-quartile classifier (deciles of predicted probability)
cal = pd.read_csv(V / "E2_calibracao.csv")
fig, ax = plt.subplots(figsize=(3.0, 2.6))
ax.plot([0, 1], [0, 1], ls="--", color="grey", lw=0.8, label=t("Perfect calibration"))
ax.plot(cal.prob_media, cal.freq_observada, "o-", color=C[0], ms=4, label=t("MLP ensemble"))
ax.set_xlabel(t("Mean predicted probability (decile)"))
ax.set_ylabel(t("Observed frequency"))
loc(ax)
ax.legend(frameon=False)
fig.savefig(OUT / "fig_calibration.pdf")
plt.close(fig)
print("calibration mean |err|: %.4f" % (cal.prob_media - cal.freq_observada).abs().mean())

# Fig. 8: confusion matrices (test 2022-2023), counts from metricas_classificacao.csv
mc = pd.read_csv(T / "metricas_classificacao.csv").set_index("modelo")
ens = [i for i in mc.index if i.startswith("MLP ensemble")][0]
fig, ax = plt.subplots(1, 2, figsize=(3.5, 1.9))
for a, (name, key) in zip(ax, [(t("Persistence"), "Persistência"), (t("MLP ensemble"), ens)]):
    r = mc.loc[key]
    m = np.array([[r.tn, r.fp], [r.fn, r.tp]], dtype=int)
    a.imshow(m, cmap="Blues", vmin=0, vmax=m.max() * 1.6)
    for (i, j), v in np.ndenumerate(m):
        a.text(j, i, fmtn(v), ha="center", va="center", fontsize=7)
    a.set_xticks([0, 1], [t("Low"), t("High")]); a.set_yticks([0, 1], [t("Low"), t("High")])
    a.set_xlabel(t("Predicted")); a.set_title(name)
    for s in a.spines.values():
        s.set_visible(False)
ax[0].set_ylabel(t("Observed"))
ax[1].set_yticks([])
fig.subplots_adjust(wspace=0.12)
fig.savefig(OUT / "fig_confusion.pdf")
plt.close(fig)
assert int(mc.loc[ens, ["tp", "fn", "fp", "tn"]].sum()) == 11140

# Fig. 10: predicted 2024 ratio map + table of the ten highest predictions with audit flags
pv = pd.read_csv(T / "previsao_2024_municipios.csv", dtype={"mun": str})
au = pd.read_csv(V / "B1_auditoria_municipios.csv", dtype={"mun": str})[["mun", "auditar"]]
pv = pv.merge(au, on="mun", how="left")
pred = dict(zip(pv.mun, pv.eb_prev))
bins, cols = [0, 0.75, 1.0, 1.25, 1.75, np.inf], ["#0072B2", "#56B4E9", "#F0E442", "#E69F00", "#D55E00"]
labels = ["< 0.75", "0.75-1.00", "1.00-1.25", "1.25-1.75", "> 1.75"]
shown = ["< 0,75", "0,75 a 1,00", "1,00 a 1,25", "1,25 a 1,75", "> 1,75"] if PTBR else labels
polys, colors = [], []
for f in gj["features"]:
    v = pred.get(f["properties"]["mun"])
    c = "#DDDDDD" if v is None else cols[np.searchsorted(bins, v, side="right") - 1]
    g = f["geometry"]
    for r in ([p[0] for p in g["coordinates"]] if g["type"] == "MultiPolygon" else [g["coordinates"][0]]):
        polys.append(np.asarray(r)[:, :2]); colors.append(c)
fig, ax = plt.subplots(figsize=(3.5, 3.5))
ax.add_collection(PolyCollection(polys, facecolors=colors, edgecolors="none"))
ax.autoscale_view(); ax.set_aspect("equal"); ax.axis("off")
cnt = pd.cut(pv.eb_prev, bins, labels=labels, right=False).value_counts()
ax.legend(handles=[Patch(color=c, label=f"{s} ({fmtn(cnt[l])})") for c, l, s in zip(cols, labels, shown)],
          title=t("Predicted 2024 O/E"), frameon=False, loc="lower left")
fig.savefig(OUT / "fig_pred2024.pdf")
plt.close(fig)
top = pv.sort_values("eb_prev", ascending=False).head(10)
if not PTBR:
    rows = "\n".join(f"{r.nome} & {r.uf} & {r.eb_int:.2f} & {r.eb_prev:.2f} & {'Yes' if r.auditar else 'No'} \\\\" for r in top.itertuples())
    (OUT.parent / "tab_top10.tex").write_text(rows + "\n", encoding="utf-8")
top100 = pv.sort_values("eb_prev", ascending=False).head(100)
print("pred2024 class counts:", cnt.to_dict(), "n missing:", len(gj["features"]) - len(pv))
print("audit flagged in top10: %d, top100: %d, top 25%%: %d of %d" % (
    top.auditar.sum(), top100.auditar.sum(),
    pv.sort_values("eb_prev", ascending=False).head(len(pv) // 4).auditar.sum(), len(pv) // 4))

# Derived numbers quoted in the text (self-check against experimental_log.md)
p = bt.pivot(index="cobertura", columns="estrategia", values="int_evitadas")
print("targeted/uniform (MLP national):", (p["MLP nacional"] / p["Uniforme"]).round(3).to_dict())
print("quota efficiency loss vs national:", (1 - p["MLP cota por UF"] / p["MLP nacional"]).round(3).to_dict())
print("MLP national / oracle:", (p["MLP nacional"] / p["Oráculo"]).round(3).to_dict())
print("persistence / oracle:", (p["Persistência"] / p["Oráculo"]).round(3).to_dict())
print("LISA counts:", counts)
assert counts["Alto-Alto"] == 511 and counts["Baixo-Baixo"] == 916, counts
print("FIGURES_OK")

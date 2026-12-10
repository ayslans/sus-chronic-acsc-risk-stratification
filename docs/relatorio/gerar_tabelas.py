"""Gera as tabelas LaTeX do relatório a partir das saídas dos notebooks (output/**/tables).

Uso: python relatorio/gerar_tabelas.py   (rode de novo sempre que os notebooks forem reexecutados)
"""

import json
import re
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
CE, BR, VAL = RAIZ / "output" / "tables", RAIZ / "output" / "brasil" / "tables", RAIZ / "output" / "validacao" / "tables"
SAIDA = Path(__file__).resolve().parent / "tabelas"
SAIDA.mkdir(exist_ok=True)


def num(x, d=0, pct=False, sinal=False):
    """Número no padrão brasileiro: 1.234,5; percentual com vírgula; '--' para ausente."""
    if pd.isna(x):
        return "--"
    v = x * 100 if pct else x
    s = f"{v:{'+' if sinal else ''},.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s + (r"\%" if pct else "")


def tex(s):
    """Escapa caracteres especiais do LaTeX, sem escapar de novo o que já vem escapado (ex.: '\\%')."""
    return re.sub(r"(?<!\\)([%&_])", r"\\\1", str(s))   # '$' fica livre para cabeçalhos em modo matemático


def tabela(nome, df, legenda, rotulo, fonte, alinhamento=None, nota=None, tamanho=r"\small"):
    """Escreve uma tabela flutuante (booktabs + \\fonte do abntex2)."""
    alinhamento = alinhamento or "l" + "r" * (df.shape[1] - 1)
    linhas = [" & ".join(tex(c) for c in df.columns) + r" \\ \midrule"]
    linhas += [" & ".join(str(v) for v in r) + r" \\" for r in df.itertuples(index=False)]
    corpo = "\n".join(linhas)
    nota = f"\\nota{{{nota}}}\n" if nota else ""
    (SAIDA / f"{nome}.tex").write_text(
        f"\\begin{{table}}[htbp]\n\\centering\n\\caption{{{legenda}}}\\label{{{rotulo}}}\n{tamanho}\n"
        f"\\begin{{tabular}}{{{alinhamento}}}\n\\toprule\n{corpo}\n\\bottomrule\n\\end{{tabular}}\n"
        f"\\fonte{{{fonte}}}\n{nota}\\end{{table}}\n", encoding="utf-8")


PROPRIA = "Elaboração própria (2026), com dados do DATASUS (SIH, SIM)"
GRUPOS = ["Diabetes", "Hipertensão", "Insuficiência cardíaca", "DPOC"]

# --- Validação -------------------------------------------------------------------------------------------
v = pd.read_csv(VAL / "validacao_resumo.csv")
tabela("validacao_checklist",
       v.assign(teste=v.teste.map(tex), resultado=v.resultado.map(tex),
                status=v.status.map({"OK": r"\textsc{ok}", "ATENÇÃO": r"\textbf{atenção}"}))
        .rename(columns={"grupo": "Grupo", "teste": "Teste", "resultado": "Resultado", "status": "Situação"}),
       "Bateria de validação da amostra e das análises", "tab:checklist",
       f"{PROPRIA}, IBGE e TabNet/DATASUS.", "c p{6.4cm} p{5.2cm} c", tamanho=r"\scriptsize")

a5 = pd.read_csv(VAL / "A5_comparacao_tabnet.csv")
r5 = a5.groupby(["sistema", "grupo"])[["pipeline", "tabnet"]].sum().reset_index()
pior = a5.assign(a=a5.dif_rel.abs()).groupby(["sistema", "grupo"]).a.max().reset_index(drop=True)
r5 = r5.assign(dif=r5.pipeline - r5.tabnet, pior=pior.to_numpy())
tabela("validacao_tabnet",
       pd.DataFrame({"Sistema": r5.sistema.str.upper(), "Condição": r5.grupo, "Pipeline": r5.pipeline.map(num),
                     "TabNet": r5.tabnet.map(num), "Diferença": r5.dif.map(lambda x: num(x, sinal=True)),
                     "Maior dif. UF × ano": r5.pior.map(lambda x: num(x, 3, pct=True))}),
       "Comparação externa com o TabNet/DATASUS, 2015--2023, por UF de residência", "tab:tabnet",
       "Elaboração própria (2026), com dados do DATASUS (SIH, SIM) e do TabNet.", "llrrrr",
       nota="SIH: internações (AIH tipo 1) por ano de processamento. SIM: óbitos por ano do óbito. A DPOC do SIH "
            "não é comparável, pois o TabNet a agrega a J40--J43.")

aud = pd.read_csv(VAL / "B1_auditoria_municipios.csv", dtype={"mun": str})
aud = aud[aud.auditar].head(10)
tabela("validacao_auditoria",
       pd.DataFrame({"Município": aud.nome.map(tex) + "/" + aud.uf, "Pop. média": aud.pop_media.map(num),
                     "O/E internação": aud.eb_int_periodo.map(lambda x: num(x, 2)),
                     "O/E óbito": aud.eb_obito_periodo.map(lambda x: num(x, 2)),
                     "Hosp. principal": aud.share_principal.map(lambda x: num(x, 0, pct=True)),
                     "Perm. (dias)": aud.perm_principal.map(lambda x: num(x, 1))}),
       "Municípios com maior razão O/E de internação entre os sinalizados para auditoria", "tab:auditoria",
       f"{PROPRIA}.", "lrrrrr", tamanho=r"\footnotesize",
       nota="Razões suavizadas por Bayes empírico (2015--2023). Hospital principal: participação do estabelecimento "
            "com mais internações de residentes.")

d1 = pd.read_csv(VAL / "D1_moran_vizinhancas.csv")
tabela("validacao_moran_vizinhancas",
       pd.DataFrame({"Vizinhança": d1.vizinhanca, "I (internação)": d1.I_internacao.map(lambda x: num(x, 3)),
                     "I (óbito)": d1.I_obito.map(lambda x: num(x, 3))}),
       "Índice de Moran global da razão O/E do período, por matriz de vizinhança", "tab:moran-vizinhanca",
       f"{PROPRIA}.", "lrr", nota="Todas as estatísticas com $p = 0{,}001$ (999 permutações).")

sens = pd.read_csv(VAL / "D3_sensibilidade_r2.csv", index_col=0)
corte = pd.read_csv(VAL / "E3_ano_corte.csv", index_col=0)
corte.index = [f"corte em {i}" for i in corte.index]
s = pd.concat([sens, corte[corte.index != "corte em 2021"]])
tabela("validacao_sensibilidade",
       pd.DataFrame({"Cenário": s.index.map(tex), "Persistência": s.persistencia.map(lambda x: num(x, 3)),
                     "MQO": s.mqo.map(lambda x: num(x, 3)), "MLP": s.mlp.map(lambda x: num(x, 3))}),
       "Análises de sensibilidade: $R^2$ de teste da previsão da razão O/E em $t+1$", "tab:sensibilidade",
       f"{PROPRIA}.", "lrrr", nota="MLP: média de 3 sementes. Principal: treino com alvos até 2021, teste 2022--2023.")

ic = pd.read_csv(VAL / "D4_bootstrap_ic95.csv", index_col=0)
rot = {"R2_persistencia": "$R^2$ persistência", "R2_mqo": "$R^2$ MQO", "R2_mlp": "$R^2$ MLP (5 sementes)",
       "dif_mlp_mqo": "Diferença $R^2$ MLP $-$ MQO", "razao_focalizar_vs_uniforme_30pct": "Focalizar ÷ uniforme (30\\%)"}
ic = ic.loc[list(rot)]
tabela("validacao_bootstrap",
       pd.DataFrame({"Estatística": [rot[i] for i in ic.index], "Mediana": ic.mediana.map(lambda x: num(x, 3)),
                     "IC 95\\%": [f"{num(a, 3)} a {num(b, 3)}" for a, b in zip(ic["IC 2,5%"], ic["IC 97,5%"])]}),
       "Intervalos de confiança por bootstrap de municípios (1.000 reamostragens)", "tab:bootstrap",
       f"{PROPRIA}.", "lrr")

e4 = pd.read_csv(VAL / "E4_limiar_risco.csv")
tabela("validacao_limiar",
       pd.DataFrame({"Limiar": e4.percentil.map(lambda p: f"P{int(round(p * 100))}"),
                     "F1 persistência": e4.F1_persistencia.map(lambda x: num(x, 3)), "F1 MLP": e4.F1_mlp.map(lambda x: num(x, 3)),
                     "AUC persistência": e4.AUC_persistencia.map(lambda x: num(x, 3)), "AUC MLP": e4.AUC_mlp.map(lambda x: num(x, 3))}),
       "Sensibilidade da classificação ao limiar de alto risco", "tab:limiar", f"{PROPRIA}.", "lrrrr")

# --- Brasil -----------------------------------------------------------------------------------------------
res = json.loads((BR / "resumo.json").read_text(encoding="utf-8"))
carga = pd.read_csv(BR / "carga_ano_grupo.csv")
t = carga.groupby("grupo")[["internacoes", "obitos_hosp", "custo", "obitos"]].sum().reindex(GRUPOS)
t.loc["Total"] = t.sum()
tabela("br_carga",
       pd.DataFrame({"Condição": t.index, "Internações SUS": t.internacoes.map(num),
                     "Óbitos hospitalares": t.obitos_hosp.map(num), "Custo (R\\$ milhões)": (t.custo / 1e6).map(lambda x: num(x, 1)),
                     "Óbitos (SIM)": t.obitos.map(num)}),
       "Brasil: carga das condições crônicas não-mentais entre residentes, 2015--2023", "tab:br-carga",
       f"{PROPRIA}.", "lrrrr")

taxa = carga.pivot_table(index="ano", columns="grupo", values="taxa_int_10mil")[GRUPOS]
tabela("br_taxas",
       pd.concat([pd.Series(taxa.index.astype(str), name="Ano").reset_index(drop=True),
                  taxa.reset_index(drop=True).map(lambda x: num(x, 2))], axis=1),
       "Brasil: internações SUS por 10 mil habitantes, por condição e ano", "tab:br-taxas", f"{PROPRIA} e IBGE.", "lrrrr")

rr = pd.DataFrame(res["razao_regiao"]).T.sort_values("razao_int", ascending=False)
mr = pd.DataFrame(res["moran_regiao"]).T
tabela("br_regioes",
       pd.DataFrame({"Região": rr.index, "O/E internação": rr.razao_int.map(lambda x: num(x, 2)),
                     "O/E óbito": rr.razao_obito.map(lambda x: num(x, 2)),
                     "Planos de saúde": rr.cobertura_planos.map(lambda x: num(x, 0, pct=True)),
                     "Moran int.": mr.loc[rr.index, "I_internacao"].map(lambda x: num(x, 3)),
                     "Moran óbito": mr.loc[rr.index, "I_obito"].map(lambda x: num(x, 3))}),
       "Brasil: razão observado/esperado padronizada por idade, cobertura de planos e autocorrelação espacial por região",
       "tab:br-regioes", f"{PROPRIA}, IBGE e ANS.", "lrrrrr", tamanho=r"\footnotesize")

mg = pd.read_csv(BR / "moran_global_ano.csv")
tabela("br_moran_ano",
       pd.DataFrame({"Ano": mg.ano.astype(str), "I de Moran": mg.I.map(lambda x: num(x, 3)), "$p$": mg.p_sim.map(lambda x: num(x, 3))}),
       "Brasil: índice de Moran global da razão O/E de internação por ano", "tab:br-moran", f"{PROPRIA}.", "lrr")

reg = pd.read_csv(BR / "metricas_regressao.csv")
tabela("br_regressao",
       pd.DataFrame({"Modelo": reg.modelo, "RMSE": reg.RMSE.map(lambda x: num(x, 3)), "MAE": reg.MAE.map(lambda x: num(x, 3)),
                     "$R^2$": reg.R2.map(lambda x: num(x, 3)), "$R^2$ pond. pop.": reg.R2_pond_pop.map(lambda x: num(x, 3))}),
       "Brasil: previsão da razão O/E de internação em $t+1$ (teste 2022--2023)", "tab:br-regressao", f"{PROPRIA}.", "lrrrr")

lo = pd.read_csv(BR / "validacao_fora_da_regiao.csv").pivot(index="regiao_teste", columns="modelo", values="R2")
tabela("br_fora_regiao",
       pd.DataFrame({"Região de teste": lo.index, "Persistência": lo["Persistência"].map(lambda x: num(x, 3)),
                     "MQO": lo["MQO (NumPy)"].map(lambda x: num(x, 3)), "MLP": lo["MLP ensemble"].map(lambda x: num(x, 3))}),
       "Brasil: $R^2$ de teste com o modelo treinado nas outras quatro regiões", "tab:br-loro", f"{PROPRIA}.", "lrrr")

cl = pd.read_csv(BR / "metricas_classificacao.csv")
tabela("br_classificacao",
       pd.DataFrame({"Modelo": cl.modelo.map(tex), **{k: cl[c].map(lambda x: num(x, 3)) for k, c in
                     [("Acurácia", "accuracy"), ("Precisão", "precision"), ("Sensibilidade", "recall"),
                      ("Especificidade", "specificity"), ("F1", "f1"), ("AUC", "AUC")]}}),
       "Brasil: classificação do quartil superior de risco em $t+1$ (teste 2022--2023)", "tab:br-classificacao",
       f"{PROPRIA}.", "lrrrrrr")

ORDEM = ["Uniforme", "Persistência", "MLP nacional", "MLP cota por UF", "Oráculo"]
cen = pd.read_csv(BR / "cenarios_backtest_2023.csv")
p = cen[cen.RR == 0.9].pivot_table(index="cobertura", columns="estrategia", values="int_evitadas")[ORDEM]
tabela("br_focalizacao",
       pd.concat([pd.Series([num(c, 0, pct=True) for c in p.index], name="Cobertura"),
                  p.reset_index(drop=True).map(num)], axis=1),
       "Brasil: internações evitadas no backtest de 2023 por estratégia de alocação (RR = 0,90)", "tab:br-focalizacao",
       f"{PROPRIA}.", "lrrrrr", nota="Oráculo: prioridade pela taxa efetivamente observada em 2023 (teto ex post).")

cob = pd.read_csv(BR / "cobertura_por_regiao_backtest.csv")
cob = cob[cob.cobertura == 0.3].set_index("estrategia").drop(columns="cobertura").loc[ORDEM]
tabela("br_equidade",
       pd.concat([pd.Series(cob.index, name="Estratégia"), cob.reset_index(drop=True).map(lambda x: num(x, 0, pct=True))], axis=1),
       "Brasil: fração da população coberta em cada região com cobertura nacional de 30\\%", "tab:br-equidade",
       f"{PROPRIA}.", "lrrrrr")

pj = pd.read_csv(BR / "cenarios_projecao_2024.csv")
pj = pj[pj.RR == 0.9].pivot_table(index="cobertura", columns="estrategia", values=["int_evitadas", "custo_evitado"])
est = ["Uniforme", "MLP nacional", "MLP cota por UF"]
# cabeçalhos passam por tex(), que já escapa o %
cols = {f"Int. {c:.0%}": pj["int_evitadas"].loc[c, est].map(num) for c in pj.index}
cols |= {f"R\\$ mi {c:.0%}": (pj["custo_evitado"].loc[c, est] / 1e6).map(lambda x: num(x, 1)) for c in pj.index}
tabela("br_projecao", pd.DataFrame({"Estratégia": est, **{k: v.to_numpy() for k, v in cols.items()}}),
       "Brasil: projeção para 2024 de internações e custos evitados, por cobertura (RR = 0,90)", "tab:br-projecao",
       f"{PROPRIA} e IBGE.", "lrrrrrr", tamanho=r"\footnotesize")

# --- Ceará ------------------------------------------------------------------------------------------------
cc = pd.read_csv(CE / "carga_ano_grupo.csv")
tx = cc.pivot_table(index="ano", columns="grupo", values="taxa_int_10mil")[GRUPOS]
tabela("ce_taxas",
       pd.concat([pd.Series(tx.index.astype(str), name="Ano").reset_index(drop=True),
                  tx.reset_index(drop=True).map(lambda x: num(x, 2))], axis=1),
       "Ceará: internações SUS por 10 mil habitantes, por condição e ano", "tab:ce-taxas", f"{PROPRIA} e IBGE.", "lrrrr")

cr = pd.read_csv(CE / "metricas_regressao.csv")
ck = pd.read_csv(CE / "metricas_classificacao.csv")
tabela("ce_modelos",
       pd.DataFrame({"Modelo": list(cr.modelo) + [tex(m) for m in ck.modelo],
                     "Tarefa": ["regressão"] * len(cr) + ["classificação"] * len(ck),
                     "$R^2$ / F1": list(cr.R2.map(lambda x: num(x, 3))) + list(ck.f1.map(lambda x: num(x, 3))),
                     "RMSE / AUC": list(cr.RMSE.map(lambda x: num(x, 2))) + list(ck.AUC.map(lambda x: num(x, 3)))}),
       "Ceará: desempenho dos modelos no teste 2022--2023", "tab:ce-modelos", f"{PROPRIA}.", "llrr", tamanho=r"\scriptsize")

ce_res = json.loads((CE / "resumo.json").read_text(encoding="utf-8"))
(SAIDA / "numeros.tex").write_text("\n".join([
    f"\\newcommand{{\\BRinternacoes}}{{{num(res['internacoes_total'])}}}",
    f"\\newcommand{{\\BRobitos}}{{{num(res['obitos_total'])}}}",
    f"\\newcommand{{\\BRcusto}}{{{num(res['custo_total_bilhoes'], 2)}}}",
    f"\\newcommand{{\\BRmoran}}{{{num(res['moran_I_medio'], 2)}}}",
    f"\\newcommand{{\\CEinternacoes}}{{{num(ce_res['internacoes_total'])}}}",
    f"\\newcommand{{\\CEobitos}}{{{num(ce_res['obitos_total'])}}}",
    f"\\newcommand{{\\CEcusto}}{{{num(ce_res['custo_total_milhoes'], 1)}}}",
    f"\\newcommand{{\\CEmoran}}{{{num(ce_res['moran_I_medio'], 2)}}}",
    f"\\newcommand{{\\VALok}}{{{(v.status == 'OK').sum()}}}",
    f"\\newcommand{{\\VALtotal}}{{{len(v)}}}",
]) + "\n", encoding="utf-8")
print(f"{len(list(SAIDA.glob('*.tex')))} arquivos em {SAIDA}")

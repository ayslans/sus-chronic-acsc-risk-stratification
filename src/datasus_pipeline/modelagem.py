"""MLP from scratch (rna_mlp/.../src, só NumPy), baselines e métricas compartilhados pelos notebooks 00 e 02.

Requer `src/` e `rna_mlp/mlp_neural_network-main` no sys.path (os notebooks fazem isso na configuração).
Layout da rede: (n_features, n_amostras); o StandardScaler do projeto usa (n_amostras, n_features).
"""

import numpy as np
import pandas as pd
from src.activations.elu import elu, elu_derivative
from src.activations.identity import identity, identity_derivative
from src.activations.sigmoid import sigmoid
from src.core.layer import Layer
from src.core.network import Network
from src.costs.binary_cross_entropy import binary_cross_entropy, binary_cross_entropy_derivative_with_sigmoid
from src.costs.mse import mse as mse_custo, mse_derivative
from src.metrics.classification import binary_report
from src.metrics.regression import mae, r2, rmse
from src.utils.scaler import StandardScaler
from src.utils.split import split, stratified_split


def construir(n_in, tarefa, ocultas=(32, 16), lr=0.05):
    """entrada → 32 ELU → 16 ELU → 1 (identidade/MSE ou sigmoide/BCE fundida); He/Xavier."""
    custo = (mse_custo, mse_derivative) if tarefa == "reg" else (
        binary_cross_entropy, binary_cross_entropy_derivative_with_sigmoid)
    net = Network(*custo, learning_rate=lr)
    dims = [n_in, *ocultas]
    for a, b in zip(dims, dims[1:]):
        net.add_layer(Layer(a, b, elu, elu_derivative, "he_normal"))
    net.add_layer(Layer(dims[-1], 1, identity if tarefa == "reg" else sigmoid, identity_derivative, "xavier_normal"))
    return net


def treinar(net, xtr, ytr, xva, yva, epocas=1000, bloco=10, lote=128, paciencia=10):
    """Early stopping externo: treina em blocos e guarda os pesos de menor perda de validação."""
    hist, melhor, sem_melhora = {"treino": [], "val": []}, (np.inf, None), 0
    for _ in range(epocas // bloco):
        hist["treino"] += net.train(xtr, ytr, epochs=bloco, batch_size=lote, verbose=False)["loss"]
        val = float(net.cost(yva, net.predict(xva)))
        hist["val"].append(val)
        if val < melhor[0] - 1e-6:
            melhor, sem_melhora = (val, [(l.weights.copy(), l.biases.copy()) for l in net.layers]), 0
        elif (sem_melhora := sem_melhora + 1) >= paciencia:
            break
    for layer, (wt, bs) in zip(net.layers, melhor[1]):
        layer.weights, layer.biases = wt, bs
    return hist


def ajustar(df, feats, tarefa, seed, alvo=None):
    """Validação de 20% do treino, scaler ajustado só no treino, early stopping. Devolve preditor e histórico."""
    np.random.seed(seed)
    X = df[feats].to_numpy(float)
    y = df[alvo or ("alvo" if tarefa == "reg" else "alto")].to_numpy(float)
    if tarefa == "reg":
        xtr, xva, ytr, yva = split(X, y, test_size=0.2, seed=seed)
    else:
        xtr, xva, ytr, yva = stratified_split(X, y.astype(int), 0.2, np.random.default_rng(seed))
    sx = StandardScaler().fit(xtr)
    sy = StandardScaler().fit(ytr.reshape(-1, 1)) if tarefa == "reg" else None
    fy = (lambda v: sy.transform(v.reshape(-1, 1)).T) if sy else (lambda v: v.reshape(1, -1).astype(float))
    net = construir(X.shape[1], tarefa)
    hist = treinar(net, sx.transform(xtr).T, fy(ytr), sx.transform(xva).T, fy(yva))

    def prever(dfn):
        out = net.predict(sx.transform(dfn[feats].to_numpy(float)).T)
        return sy.inverse_transform(out.T).ravel() if sy else out.ravel()

    limiar = 0.5
    if tarefa == "clf":   # limiar que maximiza F1 na validação
        pva = net.predict(sx.transform(xva).T).ravel()
        grade = np.linspace(0.05, 0.95, 91)
        limiar = grade[np.argmax([binary_report(yva, pva >= t)["f1"] for t in grade])]
    return {"prever": prever, "hist": hist, "net": net, "limiar": limiar}


def ensemble(df_treino, df_teste, feats, tarefa, seeds, alvo=None):
    """Média das previsões de várias seeds (redes isoladas são instáveis) e limiar médio."""
    ms = [ajustar(df_treino, feats, tarefa, s, alvo) for s in seeds]
    return np.mean([m["prever"](df_teste) for m in ms], axis=0), float(np.mean([m["limiar"] for m in ms])), ms


def mqo(dftr, feats, alvo="alvo"):
    """Regressão linear por mínimos quadrados (NumPy), com features padronizadas."""
    sx = StandardScaler().fit(dftr[feats].to_numpy(float))
    desenho = lambda d: np.c_[np.ones(len(d)), sx.transform(d[feats].to_numpy(float))]
    beta = np.linalg.lstsq(desenho(dftr), dftr[alvo].to_numpy(float), rcond=None)[0]
    return lambda d: desenho(d) @ beta


def r2_pond(y, yhat, peso):
    """R² ponderado pela população."""
    media = np.average(y, weights=peso)
    return float(1 - np.sum(peso * (y - yhat) ** 2) / np.sum(peso * (y - media) ** 2))


def metricas_reg(df, yhat, alvo="alvo", peso="pop_alvo"):
    y = df[alvo].to_numpy(float)
    return {"RMSE": rmse(y, yhat), "MAE": mae(y, yhat), "R2": r2(y, yhat), "R2_pond_pop": r2_pond(y, yhat, df[peso])}


def auc(y, score):
    """AUC pelo estatístico de Mann-Whitney."""
    y = np.asarray(y)
    r = pd.Series(np.asarray(score)).rank().to_numpy()
    n1 = int(y.sum()); n0 = len(y) - n1
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def fracao(df, score, cobertura, por=None):
    """Fração coberta de cada município; cobre exatamente `cobertura` da população (do recorte ou de cada grupo).

    O último município priorizado entra parcialmente; score=None = uniforme.
    """
    if por:
        return pd.concat([fracao(g, score, cobertura) for _, g in df.groupby(por)]).reindex(df.index)
    if score is None:
        return pd.Series(cobertura, index=df.index)
    d = df.sort_values(score, ascending=False)
    peso = d.pop_alvo / d.pop_alvo.sum()
    return ((cobertura - (peso.cumsum() - peso)) / peso).clip(0, 1).reindex(df.index)

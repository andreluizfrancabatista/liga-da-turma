"""Missão 11: random forest. Até onde cada jovem vai chegar, conferido com o potencial verdadeiro."""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split

from app.modulos import mercado
from app.modulos.base import Contexto, Dados, Gabarito, Indefinida

X = ["idade", "altura_cm", "reputacao", "minutos", "gols_90", "assistencias_90", "desarmes_90", "taxa_passe"]
COLUNAS = ["id", "nome", "posicao", *X]
IDADE_MAXIMA = 24
FRACAO_HISTORICO = 0.65


def gerar(ctx: Contexto) -> Dados:
    cadastro, temporadas, verdade = mercado.amostra(ctx, 700, 900)
    t = mercado.por_90(cadastro, temporadas).merge(verdade, on="id")
    t = t[(t["idade"] <= IDADE_MAXIMA) & (t["minutos"] > 0)].copy()
    for c in ("gols_90", "assistencias_90", "desarmes_90", "taxa_passe"):
        t[c] = t[c].round(3)
    t["minutos"] = t["minutos"].astype(int)
    sorteio = ctx.rng.random(len(t)) < FRACAO_HISTORICO
    acompanhados = t[sorteio][[*COLUNAS, "potencial"]].reset_index(drop=True)
    jovens = t[~sorteio]
    return Dados(
        {"acompanhados": acompanhados, "jovens": jovens[COLUNAS].reset_index(drop=True)},
        {"potencial_jovens": jovens["potencial"].to_numpy(float)},
    )


def decisao(dados: Dados) -> list:
    return []


def _a(d: Dados) -> pd.DataFrame:
    return d.tabelas["acompanhados"]


def _floresta(x, y, arvores: int = 100) -> RandomForestRegressor:
    return RandomForestRegressor(n_estimators=arvores, random_state=0).fit(x, y)


def _toda(d: Dados) -> RandomForestRegressor:
    return _floresta(_a(d)[X], _a(d)["potencial"])


def _validacao(d: Dados, semente: int):
    xt, xv, yt, yv = train_test_split(_a(d)[X], _a(d)["potencial"], test_size=0.3, random_state=semente)
    return _floresta(xt, yt), xv, yv


def r2_floresta(d: Dados, rng) -> Gabarito:
    semente = int(rng.integers(1, 100))
    m, xv, yv = _validacao(d, semente)
    return Gabarito(round(float(m.score(xv, yv)), 2), textos={"semente": semente})


def mae_floresta(d: Dados, rng) -> Gabarito:
    semente = int(rng.integers(1, 100))
    m, xv, yv = _validacao(d, semente)
    return Gabarito(round(float(mean_absolute_error(yv, m.predict(xv))), 2), textos={"semente": semente})


def potencial_de_um(d: Dados, rng) -> Gabarito:
    j = d.tabelas["jovens"]
    i = int(rng.integers(len(j)))
    return Gabarito(round(float(_toda(d).predict(j[X].iloc[[i]])[0]), 2), textos={"id": int(j["id"].iloc[i])})


def quantos_promissores(d: Dados, rng) -> Gabarito:
    limite = int(rng.choice([60, 65, 70]))
    p = _toda(d).predict(d.tabelas["jovens"][X])
    if np.any(np.abs(p - limite) < 0.01):
        raise Indefinida
    return Gabarito(int((p >= limite).sum()), textos={"limite": limite})


def _importancias(d: Dados) -> pd.Series:
    return pd.Series(_toda(d).feature_importances_, index=X).sort_values(ascending=False)


def mais_importante_floresta(d: Dados, rng) -> Gabarito:
    imp = _importancias(d)
    if imp.iloc[0] - imp.iloc[1] < 0.01:
        raise Indefinida
    return Gabarito(str(imp.index[0]))


def segundo_mais_importante(d: Dados, rng) -> Gabarito:
    imp = _importancias(d)
    if min(imp.iloc[0] - imp.iloc[1], imp.iloc[1] - imp.iloc[2]) < 0.01:
        raise Indefinida
    return Gabarito(str(imp.index[1]))


def importancia_idade(d: Dados, rng) -> Gabarito:
    coluna = str(rng.choice(["idade", "reputacao", "minutos"]))
    return Gabarito(round(float(_importancias(d)[coluna]), 2), textos={"coluna": coluna})


def importancia_somada(d: Dados, rng) -> Gabarito:
    return Gabarito(
        round(float(_importancias(d)[["gols_90", "assistencias_90", "desarmes_90", "taxa_passe"]].sum()), 2)
    )


def _previsoes(d: Dados, rng, metrica: str) -> Gabarito:
    j = d.tabelas["jovens"]
    referencia = _floresta(_a(d)[X], _a(d)["potencial"], 200).predict(j[X])
    baseline = np.full(len(j), float(_a(d)["potencial"].mean()))
    return mercado.gabarito_previsoes(metrica, j["id"], d.oculto["potencial_jovens"], baseline, referencia, rng)


def prever_potencial_mae(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "mae")


def prever_potencial_rmse(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "rmse")


def prever_potencial_r2(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "r2")


def prever_potencial_medae(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "medae")

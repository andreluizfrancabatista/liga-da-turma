"""Missão 13: comparar modelos (o que o compare_models do PyCaret automatiza) e prever o rendimento dos alvos.

O servidor não roda o PyCaret: confere a comparação feita à mão com o scikit-learn e corrige as previsões.
"""

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import cross_val_score
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor

from app.modulos import mercado
from app.modulos.base import Contexto, Dados, Gabarito, Indefinida

X = ["idade", "altura_cm", "reputacao", "minutos", "gols_90", "assistencias_90", "passes_90", "desarmes_90",
     "taxa_passe"]  # fmt: skip
COLUNAS = ["id", "nome", "posicao", *X]
FRACAO_HISTORICO = 0.7
CODIGOS = {
    "linear": "LinearRegression()",
    "knn": "make_pipeline(StandardScaler(), KNeighborsRegressor(n_neighbors=5))",
    "arvore": "DecisionTreeRegressor(max_depth=5, random_state=0)",
    "floresta": "RandomForestRegressor(n_estimators=100, random_state=0)",
}
APELIDOS = {
    "linear": ["LinearRegression", "regressao linear", "linear regression"],
    "knn": ["KNeighborsRegressor", "k vizinhos", "kneighbors"],
    "arvore": ["DecisionTreeRegressor", "arvore de decisao", "decision tree"],
    "floresta": ["RandomForestRegressor", "random forest", "floresta aleatoria"],
}


def _modelo(nome: str):
    return {
        "linear": lambda: LinearRegression(),
        "knn": lambda: make_pipeline(StandardScaler(), KNeighborsRegressor(n_neighbors=5)),
        "arvore": lambda: DecisionTreeRegressor(max_depth=5, random_state=0),
        "floresta": lambda: RandomForestRegressor(n_estimators=100, random_state=0),
    }[nome]()


def gerar(ctx: Contexto) -> Dados:
    cadastro, temporadas, verdade = mercado.amostra(ctx)
    t = mercado.por_90(cadastro, temporadas).merge(verdade, on="id")
    t = t[t["minutos"] >= mercado.MINUTOS_MINIMOS].copy()
    for c in ("gols_90", "assistencias_90", "passes_90", "desarmes_90", "taxa_passe"):
        t[c] = t[c].round(3)
    t["minutos"] = t["minutos"].astype(int)
    t["rendimento"] = t["nota"].round(1)
    sorteio = ctx.rng.random(len(t)) < FRACAO_HISTORICO
    alvos = t[~sorteio]
    return Dados(
        {
            "avaliados": t[sorteio][[*COLUNAS, "rendimento"]].reset_index(drop=True),
            "alvos": alvos[COLUNAS].reset_index(drop=True),
        },
        {"rendimento_alvos": alvos["nota"].to_numpy(float)},
    )


def decisao(dados: Dados) -> list:
    return []


def _chave(d: Dados) -> tuple:
    a = d.tabelas["avaliados"]
    return (len(a), float(a["rendimento"].sum()), float(a["minutos"].sum()))


_CACHE: dict = {}


def _medias(d: Dados, colunas: tuple, scoring: str) -> dict[str, np.ndarray]:
    """Notas de cada modelo em cada dobra. Guardadas porque as variações repetem a mesma comparação."""
    k = (_chave(d), colunas, scoring)
    if k not in _CACHE:
        a = d.tabelas["avaliados"]
        _CACHE[k] = {
            n: cross_val_score(_modelo(n), a[list(colunas)], a["rendimento"], cv=5, scoring=scoring) for n in CODIGOS
        }
        if len(_CACHE) > 64:
            _CACHE.pop(next(iter(_CACHE)))
    return _CACHE[k]


def _texto(colunas) -> str:
    return "`, `".join(colunas)


def _vencedor(medias: dict, maior: bool = True) -> Gabarito:
    ordem = sorted(medias, key=lambda n: medias[n].mean(), reverse=maior)
    if abs(medias[ordem[0]].mean() - medias[ordem[1]].mean()) < 0.005 * max(1.0, abs(medias[ordem[0]].mean())):
        raise Indefinida
    return Gabarito(ordem[0], aceitos=[ordem[0], *APELIDOS[ordem[0]]])


def melhor_modelo_r2(d: Dados, rng) -> Gabarito:
    g = _vencedor(_medias(d, tuple(X), "r2"))
    g.textos = {"colunas": _texto(X), "scoring": "r2"}
    return g


def melhor_modelo_mae(d: Dados, rng) -> Gabarito:
    g = _vencedor(_medias(d, tuple(X), "neg_mean_absolute_error"))
    g.textos = {"colunas": _texto(X), "scoring": "neg_mean_absolute_error"}
    return g


def pior_modelo(d: Dados, rng) -> Gabarito:
    g = _vencedor(_medias(d, tuple(X), "r2"), maior=False)
    g.textos = {"colunas": _texto(X)}
    return g


def melhor_sem_reputacao(d: Dados, rng) -> Gabarito:
    colunas = [c for c in X if c != "reputacao"]
    g = _vencedor(_medias(d, tuple(colunas), "r2"))
    g.textos = {"colunas": _texto(colunas), "scoring": "r2"}
    return g


def _sobre(nome: str, pedido: str) -> dict:
    return {"modelo": nome, "codigo": CODIGOS[nome], "pedido": pedido}


def r2_do_melhor(d: Dados, rng) -> Gabarito:
    nome = str(rng.choice(list(CODIGOS)))
    return Gabarito(round(float(_medias(d, tuple(X), "r2")[nome].mean()), 2), textos=_sobre(nome, "média"))


def desvio_da_floresta(d: Dados, rng) -> Gabarito:
    nome = str(rng.choice(["arvore", "floresta", "linear"]))
    return Gabarito(
        round(float(_medias(d, tuple(X), "r2")[nome].std()), 2), textos=_sobre(nome, "desvio padrão (`.std()`)")
    )


def mae_do_modelo(d: Dados, rng) -> Gabarito:
    nome = str(rng.choice(list(CODIGOS)))
    mae = -float(_medias(d, tuple(X), "neg_mean_absolute_error")[nome].mean())
    return Gabarito(round(mae, 2), textos=_sobre(nome, ""))


def distancia_melhor_pior(d: Dados, rng) -> Gabarito:
    medias = [v.mean() for v in _medias(d, tuple(X), "r2").values()]
    return Gabarito(round(float(max(medias) - min(medias)), 2))


def _previsoes(d: Dados, rng, metrica: str) -> Gabarito:
    a, alvos = d.tabelas["avaliados"], d.tabelas["alvos"]
    referencia = RandomForestRegressor(n_estimators=200, random_state=0).fit(a[X], a["rendimento"]).predict(alvos[X])
    baseline = np.full(len(alvos), float(a["rendimento"].mean()))
    return mercado.gabarito_previsoes(metrica, alvos["id"], d.oculto["rendimento_alvos"], baseline, referencia, rng)


def prever_rendimento_mae(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "mae")


def prever_rendimento_rmse(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "rmse")


def prever_rendimento_r2(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "r2")


def prever_rendimento_medae(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "medae")

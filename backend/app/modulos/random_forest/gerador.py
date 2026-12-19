"""Random Forest e a escolha do modelo oficial, no problema de lesão do módulo 7."""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from app.modulos.base import Campo, Contexto, Dados, Gabarito, Indefinida
from app.modulos.regressao_logistica import gerador as logistica

ATRIBUTOS = logistica.ATRIBUTOS
TREINAVEIS = {
    "carga": "Controlar a carga da semana",
    "minutos_semana": "Revezar os minutos em campo",
    "sprints": "Reduzir os sprints nos treinos",
    "dias_descanso": "Garantir mais dias de descanso",
}
NOMES_MODELOS = {
    "logistica": "Regressão logística",
    "knn": "KNN",
    "arvore": "Árvore de decisão",
    "floresta": "Random Forest",
}


def gerar(ctx: Contexto) -> Dados:
    dados = logistica.gerar(ctx)
    dados.tabelas.pop("triagem")
    return dados


def floresta(arvores: int = 50) -> RandomForestClassifier:
    return RandomForestClassifier(n_estimators=arvores, min_samples_leaf=5, class_weight="balanced", random_state=0)


def modelos() -> dict:
    return {
        "logistica": make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000)),
        "knn": make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=5)),
        "arvore": DecisionTreeClassifier(max_depth=4, class_weight="balanced", random_state=0),
        "floresta": floresta(),
    }


def _xy(d: Dados):
    h = d.tabelas["historico_lesoes"]
    return h[ATRIBUTOS], h["lesao"]


def _importancias(d: Dados) -> pd.Series:
    if "importancias" not in d.oculto:
        d.oculto["importancias"] = pd.Series(floresta().fit(*_xy(d)).feature_importances_, index=ATRIBUTOS)
    return d.oculto["importancias"]


def _notas(d: Dados, metrica: str = "f1") -> pd.Series:
    chave = f"notas_{metrica}"
    if chave not in d.oculto:
        d.oculto[chave] = pd.Series(
            {nome: cross_val_score(m, *_xy(d), cv=5, scoring=metrica).mean() for nome, m in modelos().items()}
        )
    return d.oculto[chave]


def _folga(serie: pd.Series, quantos: int, minimo: float) -> None:
    ordem = serie.sort_values(ascending=False).to_numpy()
    if any(ordem[i] - ordem[i + 1] < minimo for i in range(quantos)):
        raise Indefinida


# ------------------------------------------------------------ t1: importância
def mais_importante(d: Dados, rng) -> Gabarito:
    imp = _importancias(d)
    _folga(imp, 1, 0.02)
    return Gabarito(imp.idxmax())


def tres_mais_importantes(d: Dados, rng) -> Gabarito:
    imp = _importancias(d)
    _folga(imp, 3, 0.005)
    return Gabarito(list(imp.sort_values(ascending=False).index[:3]))


def menos_importante(d: Dados, rng) -> Gabarito:
    imp = -_importancias(d)
    _folga(imp, 1, 0.01)
    return Gabarito(imp.idxmax())


def carga_e_minutos(d: Dados, rng) -> Gabarito:
    imp = _importancias(d)
    return Gabarito(round(float(imp["carga"] + imp["minutos_semana"]), 5))


# ------------------------------------------------------------ t2: comparar modelos
def melhor_modelo(d: Dados, rng) -> Gabarito:
    notas = _notas(d)
    _folga(notas, 1, 0.01)
    return Gabarito(notas.idxmax())


def ordem_dos_modelos(d: Dados, rng) -> Gabarito:
    notas = _notas(d)
    _folga(notas, 3, 0.01)
    return Gabarito(list(notas.sort_values(ascending=False).index))


def f1_da_floresta(d: Dados, rng) -> Gabarito:
    return Gabarito(round(float(_notas(d)["floresta"]), 5))


def floresta_contra_arvore(d: Dados, rng) -> Gabarito:
    notas = _notas(d)
    return Gabarito(round(float(notas["floresta"] - notas["arvore"]), 5))


# ------------------------------------------------------------ t3: previsões
def prever_lesao_floresta_f1(d: Dados, rng) -> Gabarito:
    return logistica.previsoes_de_lesao(d, rng, "f1")


def prever_lesao_floresta_balanceada(d: Dados, rng) -> Gabarito:
    return logistica.previsoes_de_lesao(d, rng, "acuracia_balanceada")


def prever_lesao_floresta_auc(d: Dados, rng) -> Gabarito:
    return logistica.previsoes_de_lesao(d, rng, "auc")


def prever_lesao_floresta_precisao_media(d: Dados, rng) -> Gabarito:
    return logistica.previsoes_de_lesao(d, rng, "precisao_media")


# ------------------------------------------------------------ decisão
def decisao(d: Dados) -> list[Campo]:
    """O modelo oficial vale o F1 médio em validação cruzada; o foco do treino, a importância na floresta."""
    notas = _notas(d)
    modelo = Campo(
        "modelo", list(NOMES_MODELOS.items()), {k: float(v) for k, v in notas.items()}, neutro=float(notas.mean())
    )
    imp = _importancias(d)
    foco_valores = {k: float(imp[k]) for k in TREINAVEIS}
    foco = Campo("foco", list(TREINAVEIS.items()), foco_valores, neutro=float(np.mean(list(foco_valores.values()))))
    return [modelo, foco]

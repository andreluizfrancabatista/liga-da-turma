"""Árvore de decisão no problema de lesão do módulo 7."""

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score, cross_validate
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from app.modulos.base import Campo, Contexto, Dados, Gabarito, Indefinida
from app.modulos.regressao_logistica import gerador as logistica

ATRIBUTOS = logistica.ATRIBUTOS
RAMIFICAVEIS = ["carga", "dor_relatada", "dias_descanso", "minutos_semana", "lesoes_anteriores", "idade"]
ROTULOS = {
    "carga": "Se a carga da semana passar do limite, poupe",
    "dor_relatada": "Se o jogador relatar dor acima do limite, poupe",
    "dias_descanso": "Se houver poucos dias de descanso, poupe",
    "minutos_semana": "Se jogou minutos demais na semana, poupe",
    "lesoes_anteriores": "Se já se lesionou antes, poupe",
    "idade": "Se tiver idade acima do limite, poupe",
}


def gerar(ctx: Contexto) -> Dados:
    dados = logistica.gerar(ctx)
    dados.tabelas.pop("triagem")
    return dados


def _xy(d: Dados):
    h = d.tabelas["historico_lesoes"]
    return h[ATRIBUTOS], h["lesao"]


def arvore(profundidade: int | None) -> DecisionTreeClassifier:
    return DecisionTreeClassifier(max_depth=profundidade, class_weight="balanced", random_state=0)


def _ajustada(d: Dados, profundidade: int | None) -> DecisionTreeClassifier:
    return arvore(profundidade).fit(*_xy(d))


def _raiz(d: Dados) -> tuple[str, float]:
    t = _ajustada(d, 1).tree_
    return ATRIBUTOS[t.feature[0]], float(t.threshold[0])


def _cv(modelo, d: Dados, metrica: str = "f1") -> float:
    return float(cross_val_score(modelo, *_xy(d), cv=5, scoring=metrica).mean())


# ------------------------------------------------------------ t1: regras
def atributo_da_raiz(d: Dados, rng) -> Gabarito:
    return Gabarito(_raiz(d)[0])


def limiar_da_raiz(d: Dados, rng) -> Gabarito:
    atributo, limiar = _raiz(d)
    return Gabarito(round(limiar, 5), textos={"atributo": atributo})


def folhas_de_lesao(d: Dados, rng) -> Gabarito:
    t = _ajustada(d, 2).tree_
    folhas = t.children_left == -1
    return Gabarito(int((t.value[folhas, 0, 1] > t.value[folhas, 0, 0]).sum()))


def mais_importante(d: Dados, rng) -> Gabarito:
    imp = _ajustada(d, 3).feature_importances_
    ordem = np.sort(imp)[::-1]
    if ordem[0] - ordem[1] < 0.02:
        raise Indefinida
    return Gabarito(ATRIBUTOS[int(np.argmax(imp))])


# ------------------------------------------------------------ t2: profundidade e comparação
def melhor_profundidade(d: Dados, rng) -> Gabarito:
    notas = {p: _cv(arvore(p), d) for p in range(1, 9)}
    ordem = sorted(notas.values(), reverse=True)
    if ordem[0] - ordem[1] < 0.005:
        raise Indefinida
    return Gabarito(max(notas, key=notas.get))


def sobreajuste(d: Dados, rng) -> Gabarito:
    r = cross_validate(arvore(None), *_xy(d), cv=5, scoring="balanced_accuracy", return_train_score=True)
    diferenca = float(r["train_score"].mean() - r["test_score"].mean())
    return Gabarito(
        round(diferenca, 5), erros_comuns=[(round(-diferenca, 5), "O sinal está trocado: treino menos validação.")]
    )


def arvore_contra_logistica(d: Dados, rng) -> Gabarito:
    logist = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000))
    return Gabarito(round(_cv(arvore(4), d) - _cv(logist, d), 5))


def folhas_sem_limite(d: Dados, rng) -> Gabarito:
    return Gabarito(int(_ajustada(d, None).get_n_leaves()))


# ------------------------------------------------------------ t3: previsões
def prever_lesao_arvore_f1(d: Dados, rng) -> Gabarito:
    return logistica.previsoes_de_lesao(d, rng, "f1")


def prever_lesao_arvore_balanceada(d: Dados, rng) -> Gabarito:
    return logistica.previsoes_de_lesao(d, rng, "acuracia_balanceada")


def prever_lesao_arvore_auc(d: Dados, rng) -> Gabarito:
    return logistica.previsoes_de_lesao(d, rng, "auc")


def prever_lesao_arvore_precisao_media(d: Dados, rng) -> Gabarito:
    return logistica.previsoes_de_lesao(d, rng, "precisao_media")


# ------------------------------------------------------------ decisão
def decisao(d: Dados) -> list[Campo]:
    """Quem poupar e qual regra entregar ao técnico: vale a importância do atributo numa árvore de profundidade 3."""
    imp = dict(zip(ATRIBUTOS, _ajustada(d, 3).feature_importances_, strict=True))
    valores = {a: float(imp[a]) for a in RAMIFICAVEIS}
    regra = Campo("regra", list(ROTULOS.items()), valores, neutro=float(np.mean(list(valores.values()))), peso=0.4)
    return [logistica.poupar(d), regra]

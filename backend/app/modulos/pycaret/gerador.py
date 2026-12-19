"""Duelo: modelos feitos à mão contra o AutoML do PyCaret, no problema de lesão e na nota das atuações.

O servidor não roda o PyCaret: corrige as previsões enviadas, com a mesma régua dos módulos 6 e 7.
"""

from app.modulos.base import Campo, Contexto, Dados
from app.modulos.regressao_linear import gerador as linear
from app.modulos.regressao_logistica import gerador as logistica


def gerar(ctx: Contexto) -> Dados:
    lesao = logistica.gerar(ctx)
    nota = linear.gerar(ctx)
    tabelas = {n: lesao.tabelas[n] for n in ("historico_lesoes", "teste_lesoes", "semana")}
    tabelas |= {n: nota.tabelas[n] for n in ("treino_atuacoes", "teste_atuacoes")}
    return Dados(tabelas, lesao.oculto | nota.oculto)


def _manual(metrica):
    return lambda d, rng: logistica.previsoes_de_lesao(d, rng, metrica)


def _nota(metrica):
    return lambda d, rng: linear._previsoes(d, rng, metrica)


manual_f1 = pycaret_f1 = _manual("f1")
manual_balanceada = pycaret_balanceada = _manual("acuracia_balanceada")
manual_auc = pycaret_auc = _manual("auc")
manual_precisao_media = pycaret_precisao_media = _manual("precisao_media")
nota_mae, nota_rmse, nota_r2, nota_medae = (_nota(m) for m in ("mae", "rmse", "r2", "medae"))


def decisao(d: Dados) -> list[Campo]:
    return [logistica.poupar(d)]

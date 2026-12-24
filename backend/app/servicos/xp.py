"""Regras de XP (a nota do semestre, de 0 a 100). Nada aqui depende da posição na tabela nem do dinheiro.

O XP é sempre um número inteiro: o de cada tarefa (o máximo e o obtido, arredondado) e o do relatório.
Cada ponto da nota do relatório (0 a 3) vale 1 XP; na missão 1, o relatório vale 1 XP (nota 2 ou 3).
"""

import math
from collections import defaultdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modelos import Liga, Pacote, Relatorio, Rodada, Tarefa

# Cientista de dados é a aprovação (60); cientista-chefe, o 1º lugar (90)
NIVEIS = (("estagiario", 0), ("analista-junior", 20), ("analista", 40), ("cientista", 60), ("cientista-chefe", 90))


def obtido(xp_maximo: float, fracao: float) -> int:
    """XP ganho numa tarefa: a fração do máximo, arredondada (meio para cima)."""
    return math.floor(xp_maximo * fracao + 0.5)


# O mesmo arredondamento, dentro de uma consulta (somas por aluno, por missão)
OBTIDO_SQL = func.floor(Tarefa.xp_maximo * Tarefa.melhor_fracao + 0.5)


def do_relatorio(nota: int | None, missao: int) -> int:
    if nota is None:
        return 0
    return (1 if nota >= 2 else 0) if missao == 1 else min(nota, 3)


def nivel(xp: float) -> tuple[tuple[str, int], tuple[str, int] | None]:
    """(nível atual, próximo nível)"""
    posicao = max(i for i, (_, minimo) in enumerate(NIVEIS) if xp >= minimo)
    return NIVEIS[posicao], NIVEIS[posicao + 1] if posicao + 1 < len(NIVEIS) else None


def lancamentos(db: Session, liga: Liga) -> dict[int, dict]:
    """Por aluno: total, por missão, por módulo e situação dos relatórios."""
    resumo = defaultdict(
        lambda: {"por_rodada": defaultdict(int), "por_modulo": defaultdict(int), "corrigidos": 0, "pendentes": 0}
    )
    consulta = (
        select(Pacote.aluno_id, Rodada.numero, Tarefa.modulo, func.sum(OBTIDO_SQL))
        .join(Pacote, Tarefa.pacote_id == Pacote.id)
        .join(Rodada, Pacote.rodada_id == Rodada.id)
        .where(Rodada.liga_id == liga.id)
        .group_by(Pacote.aluno_id, Rodada.numero, Tarefa.modulo)
    )
    for aluno_id, numero, modulo, xp in db.execute(consulta):
        resumo[aluno_id]["por_rodada"][numero] += int(xp)
        resumo[aluno_id]["por_modulo"][modulo] += int(xp)
    consulta = (
        select(Relatorio.aluno_id, Relatorio.nota, Rodada.numero, Rodada.modulo)
        .join(Rodada, Relatorio.rodada_id == Rodada.id)
        .where(Rodada.liga_id == liga.id)
    )
    for aluno_id, nota, numero, modulo in db.execute(consulta):
        resumo[aluno_id]["pendentes" if nota is None else "corrigidos"] += 1
        do_aluno = do_relatorio(nota, numero)
        resumo[aluno_id]["por_rodada"][numero] += do_aluno
        resumo[aluno_id]["por_modulo"][modulo] += do_aluno
    for r in resumo.values():
        r["por_rodada"] = dict(sorted(r["por_rodada"].items()))
        r["por_modulo"] = dict(r["por_modulo"])
        r["total"] = sum(r["por_rodada"].values())
    return resumo


VAZIO = {"por_rodada": {}, "por_modulo": {}, "corrigidos": 0, "pendentes": 0, "total": 0}

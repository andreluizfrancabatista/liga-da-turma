"""Regras de XP (a nota). Nada aqui depende da classificação na liga nem da velocidade."""

from collections import defaultdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modelos import Aluno, Clube, Liga, Pacote, Relatorio, Rodada, Tarefa

PARTE_TAREFAS = 0.7
PARTE_POR_PONTO_RELATORIO = 0.1  # nota de 0 a 3: no máximo 30% do valor do módulo
XP_AQUECIMENTO = 10.0
NIVEIS = (("estagiario", 0), ("analista-junior", 100), ("analista", 300), ("cientista", 600), ("cientista-chefe", 1000))
# No modo carreira o XP vai de 0 a 100: cientista de dados é a aprovação (60), cientista-chefe o 1º lugar (90)
NIVEIS_CARREIRA = (
    ("estagiario", 0),
    ("analista-junior", 20),
    ("analista", 40),
    ("cientista", 60),
    ("cientista-chefe", 90),
)


def niveis(liga: Liga) -> tuple[tuple[str, int], ...]:
    return NIVEIS_CARREIRA if (liga.configuracoes or {}).get("modo") == "carreira" else NIVEIS


def por_tarefa(valor_modulo: int, total_tarefas: int) -> float:
    return round(valor_modulo * PARTE_TAREFAS / total_tarefas, 1)


def do_relatorio(valor_modulo: int, nota: int | None) -> float:
    return round(valor_modulo * PARTE_POR_PONTO_RELATORIO * (nota or 0), 1)


def nivel(xp: float, tabela=NIVEIS) -> tuple[tuple[str, int], tuple[str, int] | None]:
    """(nível atual, próximo nível)"""
    posicao = max(i for i, (_, minimo) in enumerate(tabela) if xp >= minimo)
    return tabela[posicao], tabela[posicao + 1] if posicao + 1 < len(tabela) else None


def nota_sugerida(xp: float, referencia: int | None) -> float | None:
    return None if not referencia else round(min(10.0, 10 * xp / referencia), 1)


def lancamentos(db: Session, liga: Liga) -> dict[int, dict]:
    """Por aluno: total, por rodada, por módulo e situação dos relatórios.

    O aquecimento conta no módulo revisado; em "por rodada", na rodada em que apareceu.
    """
    resumo = defaultdict(
        lambda: {"por_rodada": defaultdict(float), "por_modulo": defaultdict(float), "corrigidos": 0, "pendentes": 0}
    )
    consulta = (
        select(Pacote.aluno_id, Rodada.numero, Tarefa.modulo, func.sum(Tarefa.xp_maximo * Tarefa.melhor_fracao))
        .join(Pacote, Tarefa.pacote_id == Pacote.id)
        .join(Rodada, Pacote.rodada_id == Rodada.id)
        .where(Rodada.liga_id == liga.id)
        .group_by(Pacote.aluno_id, Rodada.numero, Tarefa.modulo)
    )
    for aluno_id, numero, modulo, xp in db.execute(consulta):
        resumo[aluno_id]["por_rodada"][numero] += xp
        resumo[aluno_id]["por_modulo"][modulo] += xp
    consulta = (
        select(Relatorio.aluno_id, Relatorio.nota, Rodada.numero, Rodada.modulo, Rodada.valor_xp)
        .join(Rodada, Relatorio.rodada_id == Rodada.id)
        .join(Aluno, Relatorio.aluno_id == Aluno.id)
        .join(Clube, Aluno.clube_id == Clube.id)
        .where(Rodada.liga_id == liga.id)
    )
    for aluno_id, nota, numero, modulo, valor in db.execute(consulta):
        resumo[aluno_id]["pendentes" if nota is None else "corrigidos"] += 1
        resumo[aluno_id]["por_rodada"][numero] += do_relatorio(valor, nota)
        resumo[aluno_id]["por_modulo"][modulo] += do_relatorio(valor, nota)
    for r in resumo.values():
        r["por_rodada"] = {k: round(v, 1) for k, v in sorted(r["por_rodada"].items())}
        r["por_modulo"] = {k: round(v, 1) for k, v in r["por_modulo"].items()}
        r["total"] = round(sum(r["por_rodada"].values()), 1)
    return resumo


VAZIO = {"por_rodada": {}, "por_modulo": {}, "corrigidos": 0, "pendentes": 0, "total": 0.0}

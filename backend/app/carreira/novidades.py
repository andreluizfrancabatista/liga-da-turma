"""Marcas de novidade nas abas do aluno, no modo carreira.

- Carreira: uma rodada aconteceu (o professor corrigiu o relatório).
- Missões: o professor liberou uma missão.
- Gestão: o banco (o professor) respondeu a um pedido de empréstimo.
Cada aba tem um contador; a marca aparece quando ele passa do que o aluno já viu, e some quando ele abre a aba.
"""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.carreira import missoes
from app.erros import ErroApi
from app.modelos import Aluno, EmprestimoCarreira, MissaoCarreira, Universo

ABAS = ("carreira", "missoes", "gestao")


def contadores(db: Session, aluno: Aluno) -> dict[str, int]:
    universo_id = db.scalar(select(Universo.id).where(Universo.aluno_id == aluno.id))
    jogadas = respondidos = 0
    if universo_id is not None:
        jogadas = db.scalar(
            select(func.count(MissaoCarreira.id)).where(
                MissaoCarreira.universo_id == universo_id, MissaoCarreira.jogada_em.is_not(None)
            )
        )
        respondidos = db.scalar(
            select(func.count(EmprestimoCarreira.id)).where(
                EmprestimoCarreira.universo_id == universo_id, EmprestimoCarreira.status != "pendente"
            )
        )
    return {"carreira": jogadas, "missoes": len(missoes.liberadas(db, aluno.clube.liga_id)), "gestao": respondidos}


def ver(db: Session, aluno: Aluno) -> dict:
    atuais = contadores(db, aluno)
    vistos = aluno.vistos or {}
    return {"contadores": atuais, "novas": {aba: atuais[aba] > vistos.get(aba, 0) for aba in ABAS}}


def marcar_visto(db: Session, aluno: Aluno, aba: str) -> dict:
    if aba not in ABAS:
        raise ErroApi("nao_encontrado")
    aluno.vistos = {**(aluno.vistos or {}), aba: contadores(db, aluno)[aba]}
    return ver(db, aluno)

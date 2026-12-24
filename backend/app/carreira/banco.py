"""O banco do modo carreira é o professor: o aluno pede um empréstimo com uma justificativa, e o professor aprova
(com o valor pedido ou outro) ou recusa. O dinheiro entra no caixa e no extrato. Não há cobrança de volta, e o
dinheiro nunca vira XP.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.carreira import economia
from app.erros import ErroApi
from app.modelos import EmprestimoCarreira, Universo
from app.seguranca import agora


def pedir(db: Session, universo: Universo, valor: int, justificativa: str) -> EmprestimoCarreira:
    pendente = db.scalar(
        select(EmprestimoCarreira.id).where(
            EmprestimoCarreira.universo_id == universo.id, EmprestimoCarreira.status == "pendente"
        )
    )
    if pendente:
        raise ErroApi("emprestimo_pendente")
    pedido = EmprestimoCarreira(universo_id=universo.id, valor_pedido=valor, justificativa=justificativa.strip())
    db.add(pedido)
    db.flush()
    return pedido


def responder(db: Session, pedido: EmprestimoCarreira, aprovar: bool, valor: int | None, resposta: str | None) -> None:
    if pedido.status != "pendente":
        raise ErroApi("emprestimo_respondido")
    pedido.resposta = (resposta or "").strip() or None
    pedido.respondido_em = agora()
    if not aprovar:
        pedido.status = "recusado"
        return
    pedido.status = "aprovado"
    pedido.valor_concedido = valor if valor is not None else pedido.valor_pedido
    universo = db.get(Universo, pedido.universo_id)
    economia.lancar(db, universo, "emprestimo", pedido.valor_concedido, "Empréstimo do banco")


def saida(p: EmprestimoCarreira) -> dict:
    return {
        "id": p.id,
        "valor_pedido": p.valor_pedido,
        "justificativa": p.justificativa,
        "status": p.status,
        "valor_concedido": p.valor_concedido,
        "resposta": p.resposta,
        "criado_em": p.criado_em.isoformat(),
        "respondido_em": p.respondido_em.isoformat() if p.respondido_em else None,
    }


def do_universo(db: Session, universo: Universo, limite: int = 20) -> list[dict]:
    consulta = (
        select(EmprestimoCarreira)
        .where(EmprestimoCarreira.universo_id == universo.id)
        .order_by(EmprestimoCarreira.id.desc())
        .limit(limite)
    )
    return [saida(p) for p in db.scalars(consulta)]


def da_liga(db: Session, liga_id: int, limite: int = 100) -> list[dict]:
    """Pendentes primeiro (os mais antigos no topo), depois os respondidos mais recentes."""
    consulta = (
        select(EmprestimoCarreira, Universo)
        .join(Universo, Universo.id == EmprestimoCarreira.universo_id)
        .where(Universo.liga_id == liga_id)
        .order_by(EmprestimoCarreira.id.desc())
        .limit(limite)
    )
    linhas = [
        saida(p) | {"aluno_id": u.aluno_id, "aluno": u.aluno.nome, "clube": u.aluno.clube.nome, "caixa": u.caixa}
        for p, u in db.execute(consulta)
    ]
    pendentes = sorted((x for x in linhas if x["status"] == "pendente"), key=lambda x: x["id"])
    return pendentes + [x for x in linhas if x["status"] != "pendente"]

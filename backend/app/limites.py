"""Limite de taxa no PostgreSQL (vale para todos os processos da API e sobrevive a reinícios).

Uma turma inteira costuma sair pelo mesmo IP do laboratório. Por isso os limites por IP são
folgados e a proteção forte do PIN e da senha é por conta.
"""

import math
import random
from datetime import timedelta

from sqlalchemy import case, delete, func
from sqlalchemy.dialects.postgresql import insert

from app.banco import nova_sessao
from app.erros import ErroApi
from app.modelos import LimiteTaxa
from app.seguranca import agora, assinar


def consumir(nome: str, alvo: object, maximo: int, segundos: int) -> None:
    """Conta uma tentativa e recusa se passou do máximo. Usa transação própria: erros da rota não a desfazem."""
    chave = assinar("limite", nome, alvo)
    momento = agora()
    vencido = LimiteTaxa.expira_em <= momento
    fim = momento + timedelta(seconds=segundos)
    comando = insert(LimiteTaxa).values(chave=chave, contagem=1, expira_em=fim)
    comando = comando.on_conflict_do_update(
        index_elements=[LimiteTaxa.chave],
        set_={
            "contagem": case((vencido, 1), else_=LimiteTaxa.contagem + 1),
            "expira_em": case((vencido, fim), else_=LimiteTaxa.expira_em),
        },
    ).returning(LimiteTaxa.contagem, func.extract("epoch", LimiteTaxa.expira_em))
    with nova_sessao() as db:
        contagem, expira = db.execute(comando).one()
        if random.random() < 0.01:
            db.execute(delete(LimiteTaxa).where(LimiteTaxa.expira_em < momento))
        db.commit()
    if contagem > maximo:
        espera = max(1, math.ceil(float(expira) - momento.timestamp()))
        raise ErroApi("muitas_tentativas", segundos=espera, minutos=math.ceil(espera / 60))


def liberar(nome: str, alvo: object) -> None:
    """Zera o contador (login correto ou PIN redefinido pelo professor)."""
    with nova_sessao() as db:
        db.execute(delete(LimiteTaxa).where(LimiteTaxa.chave == assinar("limite", nome, alvo)))
        db.commit()

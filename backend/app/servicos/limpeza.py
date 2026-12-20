"""Retenção: apaga o que não precisa mais ficar guardado. Roda sozinha a cada 6 horas (veja app/main.py)."""

import logging
from datetime import timedelta

from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session

from app.config import obter_config
from app.modelos import Liga, LimiteTaxa, Sessao, StatusLiga
from app.seguranca import agora

registro = logging.getLogger("liga")
# Número fixo e arbitrário: garante que só um processo da API faça a limpeza de cada vez
TRAVA = 7716001


def prazo_de_exclusao(liga: Liga):
    """Quando uma liga arquivada vai ser excluída; None se ela não está arquivada."""
    if liga.status is not StatusLiga.ARQUIVADA or liga.arquivada_em is None:
        return None
    return liga.arquivada_em + timedelta(days=obter_config().retencao_arquivadas_dias)


def limpar(db: Session) -> dict[str, int]:
    """Exclui ligas arquivadas há mais tempo que o prazo (com clubes, alunos, entregas, relatórios e imagens),
    sessões vencidas e contadores de limite de taxa vencidos."""
    if not db.execute(text("SELECT pg_try_advisory_xact_lock(:t)"), {"t": TRAVA}).scalar():
        return {}
    limite = agora() - timedelta(days=obter_config().retencao_arquivadas_dias)
    vencidas = list(db.scalars(select(Liga).where(Liga.status == StatusLiga.ARQUIVADA, Liga.arquivada_em < limite)))
    for liga in vencidas:
        db.delete(liga)
    sessoes = db.execute(delete(Sessao).where(Sessao.expira_em < agora())).rowcount
    limites = db.execute(delete(LimiteTaxa).where(LimiteTaxa.expira_em < func.now())).rowcount
    db.commit()
    resultado = {"ligas": len(vencidas), "sessoes": sessoes, "limites": limites}
    if vencidas:
        registro.warning("limpeza: %d liga(s) arquivada(s) excluída(s) pelo prazo de retenção", len(vencidas))
    return resultado

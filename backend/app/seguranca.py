"""Senhas, PINs, sessões do navegador e tokens do Colab."""

import hashlib
import hmac
import secrets
import threading
from datetime import UTC, datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import obter_config
from app.modelos import Aluno, Sessao

# Argon2id com 19 MiB por hash (parâmetros mínimos da OWASP). O semáforo evita que uma turma
# inteira entrando ao mesmo tempo ocupe a memória da VPS.
_hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)
_vagas = threading.BoundedSemaphore(4)
_HASH_FALSO = _hasher.hash(secrets.token_hex(16))


def agora() -> datetime:
    return datetime.now(UTC)


def gerar_hash(segredo: str) -> str:
    with _vagas:
        return _hasher.hash(segredo)


def conferir_hash(hash_guardado: str | None, segredo: str) -> bool:
    """Sem hash (conta inexistente) faz o mesmo trabalho, para o tempo de resposta não revelar quem existe."""
    with _vagas:
        try:
            return _hasher.verify(hash_guardado or _HASH_FALSO, segredo) and hash_guardado is not None
        except (VerificationError, InvalidHashError):
            return False


def assinar(*partes: object) -> str:
    texto = "\x1f".join(str(p) for p in partes)
    return hmac.new(obter_config().chave_secreta.encode(), texto.encode(), hashlib.sha256).hexdigest()


# ------------------------------------------------------------ sessões
def _hash_sessao(valor: str) -> str:
    return hashlib.sha256(valor.encode()).hexdigest()


def criar_sessao(db: Session, *, professor_id: int | None = None, aluno_id: int | None = None) -> str:
    db.execute(delete(Sessao).where(Sessao.expira_em < agora()))
    valor = secrets.token_urlsafe(32)
    db.add(
        Sessao(
            hash=_hash_sessao(valor),
            professor_id=professor_id,
            aluno_id=aluno_id,
            expira_em=agora() + timedelta(hours=obter_config().horas_sessao),
        )
    )
    return valor


def buscar_sessao(db: Session, valor: str | None) -> Sessao | None:
    if not valor:
        return None
    return db.scalar(select(Sessao).where(Sessao.hash == _hash_sessao(valor), Sessao.expira_em > agora()))


def encerrar_sessao(db: Session, valor: str | None) -> None:
    if valor:
        db.execute(delete(Sessao).where(Sessao.hash == _hash_sessao(valor)))


# ------------------------------------------------------------ token do Colab
def token_colab(aluno: Aluno) -> str:
    return f"liga_{aluno.id}_{assinar('colab', aluno.id, aluno.versao_token)[:32]}"


def aluno_do_token(db: Session, token: str) -> Aluno | None:
    partes = token.strip().split("_")
    if len(partes) != 3 or partes[0] != "liga" or not (partes[1].isascii() and partes[1].isdigit()):
        return None
    if len(partes[1]) > 9:
        return None
    aluno = db.get(Aluno, int(partes[1]))
    if aluno is None or not hmac.compare_digest(token_colab(aluno).encode(), token.strip().encode()):
        return None
    return aluno

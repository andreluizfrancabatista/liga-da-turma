from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import obter_config


@lru_cache
def obter_engine():
    return create_engine(obter_config().database_url, pool_pre_ping=True, pool_size=10, max_overflow=10)


def nova_sessao() -> Session:
    return sessionmaker(bind=obter_engine(), expire_on_commit=False)()


def sessao_banco() -> Iterator[Session]:
    """Dependência do FastAPI. As rotas fazem commit explicitamente; sem commit, tudo é desfeito."""
    with nova_sessao() as db:
        yield db

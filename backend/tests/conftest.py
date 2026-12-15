"""Testes contra um PostgreSQL de verdade, num banco próprio (<banco>_teste) criado na hora."""

import os
from pathlib import Path

import pytest
from sqlalchemy import create_engine, make_url, text

RAIZ = Path(__file__).resolve().parent.parent

_url = make_url(os.environ["DATABASE_URL"])
if not _url.database.endswith("_teste"):
    _url = _url.set(database=_url.database + "_teste")
os.environ["DATABASE_URL"] = _url.render_as_string(hide_password=False)
os.environ["CHAVE_SECRETA"] = "chave-usada-somente-nos-testes-automatizados"
os.environ["COOKIE_SEGURO"] = "false"
os.environ["AMBIENTE"] = "teste"

from alembic import command  # noqa: E402
from alembic.config import Config as ConfigAlembic  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.banco import nova_sessao, obter_engine  # noqa: E402
from app.main import app  # noqa: E402
from app.modelos import Base, Professor  # noqa: E402
from app.seguranca import gerar_hash  # noqa: E402

API = "/liga-da-turma/api/v1"
SENHA = "senha-de-teste-123"


@pytest.fixture(scope="session", autouse=True)
def banco():
    admin = create_engine(_url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as c:
        c.execute(text(f'DROP DATABASE IF EXISTS "{_url.database}"'))
        c.execute(text(f'CREATE DATABASE "{_url.database}"'))
    command.upgrade(ConfigAlembic(str(RAIZ / "alembic.ini")), "head")
    yield
    obter_engine().dispose()


@pytest.fixture(autouse=True)
def limpar(banco):
    yield
    tabelas = ", ".join(t.name for t in Base.metadata.sorted_tables)
    with obter_engine().begin() as c:
        c.execute(text(f"TRUNCATE {tabelas} RESTART IDENTITY CASCADE"))


@pytest.fixture
def db():
    with nova_sessao() as sessao:
        yield sessao


def navegador() -> TestClient:
    """Um navegador separado, com os próprios cookies e o cabeçalho que a interface envia."""
    return TestClient(app, base_url=f"http://teste{API}/", headers={"X-Liga": "1"}, raise_server_exceptions=True)


def novo_professor(email: str) -> TestClient:
    with nova_sessao() as db:
        db.add(Professor(email=email, nome="Prof. Teste", senha_hash=gerar_hash(SENHA)))
        db.commit()
    cliente = navegador()
    assert cliente.post("professor/login", json={"email": email, "senha": SENHA}).status_code == 200
    return cliente


@pytest.fixture
def prof():
    return novo_professor("prof@exemplo.com")


@pytest.fixture
def liga(prof):
    return prof.post("ligas", json={"nome": "Ciência de Dados 2027/1 - Turma A"}).json()


def entrar(codigo: str, clube: str = "Trovão Azul", nome: str = "Ana Souza", pin: str = "274915"):
    cliente = navegador()
    dados = {"codigo": codigo, "nome_clube": clube, "nome_aluno": nome, "pin": pin}
    return cliente, cliente.post("entrar", json=dados)

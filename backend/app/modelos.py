"""Modelo de dados da etapa 1. As tabelas de rodadas, partidas e entregas entram nas etapas seguintes."""

import enum
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, MetaData, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )
    type_annotation_map = {datetime: DateTime(timezone=True)}


class StatusLiga(enum.StrEnum):
    PREPARACAO = "preparacao"
    ATIVA = "ativa"
    ENCERRADA = "encerrada"
    ARQUIVADA = "arquivada"


def _coluna_status() -> Enum:
    # Guardado como texto com CHECK: acrescentar um status é uma migração simples.
    return Enum(
        StatusLiga,
        native_enum=False,
        create_constraint=True,
        length=20,
        name="status",
        values_callable=lambda e: [i.value for i in e],
    )


class Professor(Base):
    __tablename__ = "professor"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    nome: Mapped[str] = mapped_column(String(120))
    senha_hash: Mapped[str] = mapped_column(String(255))
    ativo: Mapped[bool] = mapped_column(default=True)
    criado_em: Mapped[datetime] = mapped_column(server_default=func.now())


class Liga(Base):
    __tablename__ = "liga"

    id: Mapped[int] = mapped_column(primary_key=True)
    professor_id: Mapped[int] = mapped_column(ForeignKey("professor.id", ondelete="RESTRICT"), index=True)
    nome: Mapped[str] = mapped_column(String(120))
    codigo: Mapped[str] = mapped_column(String(12), unique=True)
    # Entra no HMAC das sementes dos geradores. Nunca sai do servidor: o código dos
    # geradores é público e, com o segredo, seria possível recalcular os gabaritos.
    segredo: Mapped[str] = mapped_column(String(64))
    status: Mapped[StatusLiga] = mapped_column(_coluna_status(), default=StatusLiga.PREPARACAO)
    status_antes_de_arquivar: Mapped[str | None] = mapped_column(String(20))
    configuracoes: Mapped[dict] = mapped_column(JSONB, default=dict)
    criada_em: Mapped[datetime] = mapped_column(server_default=func.now())
    ativada_em: Mapped[datetime | None]
    encerrada_em: Mapped[datetime | None]
    arquivada_em: Mapped[datetime | None]

    clubes: Mapped[list["Clube"]] = relationship(
        back_populates="liga", cascade="all, delete-orphan", passive_deletes=True, order_by="Clube.id"
    )


class Clube(Base):
    """Todo clube existe desde a criação da liga. Sem aluno vinculado, é um clube bot."""

    __tablename__ = "clube"
    __table_args__ = (UniqueConstraint("liga_id", "nome_chave"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    liga_id: Mapped[int] = mapped_column(ForeignKey("liga.id", ondelete="CASCADE"))
    nome: Mapped[str] = mapped_column(String(40))
    nome_chave: Mapped[str] = mapped_column(String(60))
    cor_primaria: Mapped[str] = mapped_column(String(7))
    cor_secundaria: Mapped[str] = mapped_column(String(7))

    liga: Mapped[Liga] = relationship(back_populates="clubes")
    aluno: Mapped["Aluno | None"] = relationship(
        back_populates="clube", cascade="all, delete-orphan", passive_deletes=True
    )


class Aluno(Base):
    __tablename__ = "aluno"

    id: Mapped[int] = mapped_column(primary_key=True)
    clube_id: Mapped[int] = mapped_column(ForeignKey("clube.id", ondelete="CASCADE"), unique=True)
    nome: Mapped[str] = mapped_column(String(120))
    pin_hash: Mapped[str] = mapped_column(String(255))
    # O token do Colab é derivado de (aluno, versão) com a chave secreta. Aumentar a versão o revoga.
    versao_token: Mapped[int] = mapped_column(default=1)
    entrou_em: Mapped[datetime] = mapped_column(server_default=func.now())
    ultimo_acesso_em: Mapped[datetime | None]

    clube: Mapped[Clube] = relationship(back_populates="aluno")


class Sessao(Base):
    """Login no navegador. O cookie leva um valor aleatório; aqui fica só o hash dele."""

    __tablename__ = "sessao"
    __table_args__ = (CheckConstraint("(professor_id IS NULL) <> (aluno_id IS NULL)", name="um_dono"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    hash: Mapped[str] = mapped_column(String(64), unique=True)
    professor_id: Mapped[int | None] = mapped_column(ForeignKey("professor.id", ondelete="CASCADE"), index=True)
    aluno_id: Mapped[int | None] = mapped_column(ForeignKey("aluno.id", ondelete="CASCADE"), index=True)
    expira_em: Mapped[datetime] = mapped_column(index=True)


class LimiteTaxa(Base):
    """Contador por janela de tempo. A chave é um HMAC: o IP e o e-mail não ficam legíveis aqui."""

    __tablename__ = "limite_taxa"

    chave: Mapped[str] = mapped_column(String(64), primary_key=True)
    expira_em: Mapped[datetime] = mapped_column(index=True)
    contagem: Mapped[int]

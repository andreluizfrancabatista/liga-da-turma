"""Modelo de dados."""

import enum
from datetime import datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    MetaData,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.dados import escudos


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
    type_annotation_map = {datetime: DateTime(timezone=True), str: Text()}


class StatusLiga(enum.StrEnum):
    PREPARACAO = "preparacao"
    ATIVA = "ativa"
    ENCERRADA = "encerrada"
    ARQUIVADA = "arquivada"


class StatusRodada(enum.StrEnum):
    ABERTA = "aberta"
    FECHADA = "fechada"  # prazo encerrado: entregas atrasadas ainda contam, pagando metade


def _coluna_status(tipo: type[enum.StrEnum]) -> Enum:
    # Guardado como texto com CHECK: acrescentar um status é uma migração simples.
    return Enum(
        tipo,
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
    status: Mapped[StatusLiga] = mapped_column(_coluna_status(StatusLiga), default=StatusLiga.PREPARACAO)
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
    # Forma, padrão e símbolo do escudo (veja app/dados/escudos.py). As cores são as do clube.
    escudo: Mapped[dict] = mapped_column(JSONB, default=lambda: escudos.sortear())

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
    # Até onde o aluno já viu cada aba (as marcas de novidade comparam com isto)
    vistos: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")

    clube: Mapped[Clube] = relationship(back_populates="aluno")


class Jogador(Base):
    """Elenco fictício do clube do aluno, gerado quando ele escolhe o estado."""

    __tablename__ = "jogador"
    __table_args__ = (UniqueConstraint("clube_id", "numero"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    clube_id: Mapped[int] = mapped_column(ForeignKey("clube.id", ondelete="CASCADE"))
    numero: Mapped[int]
    nome: Mapped[str] = mapped_column(String(80))
    posicao: Mapped[str] = mapped_column(String(3))
    idade: Mapped[int]
    altura_cm: Mapped[int]
    peso_kg: Mapped[int]
    pe: Mapped[str] = mapped_column(String(10))
    atributos: Mapped[dict] = mapped_column(JSONB)
    propensao_oculta: Mapped[float]
    carga: Mapped[float] = mapped_column(default=0.0)
    fora_por: Mapped[int] = mapped_column(default=0)
    # De onde veio (base do mercado, academia ou elenco inicial), valor e salário por rodada
    base_id: Mapped[int | None]
    origem: Mapped[str | None] = mapped_column(String(10))
    potencial: Mapped[int | None]
    valor: Mapped[int | None] = mapped_column(BigInteger)
    salario: Mapped[int | None] = mapped_column(BigInteger)


class Rodada(Base):
    """Uma missão liberada pelo professor (a mesma para a turma toda). Fechada quando o prazo encerra."""

    __tablename__ = "rodada"
    __table_args__ = (UniqueConstraint("liga_id", "numero"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    liga_id: Mapped[int] = mapped_column(ForeignKey("liga.id", ondelete="CASCADE"))
    numero: Mapped[int]
    modulo: Mapped[str] = mapped_column(String(40))
    valor_xp: Mapped[int] = mapped_column(default=0)  # o XP da missão
    status: Mapped[StatusRodada] = mapped_column(_coluna_status(StatusRodada), default=StatusRodada.ABERTA)
    aberta_em: Mapped[datetime] = mapped_column(server_default=func.now())
    fechada_em: Mapped[datetime | None]


class Pacote(Base):
    """Dados e tarefas de um aluno numa rodada. É criado no primeiro acesso e não muda mais.

    Tudo o que o aluno produz pertence a ele, e não ao clube: some junto quando ele é removido, e quem
    assumir o clube depois começa do zero.
    """

    __tablename__ = "pacote"
    __table_args__ = (UniqueConstraint("rodada_id", "aluno_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    rodada_id: Mapped[int] = mapped_column(ForeignKey("rodada.id", ondelete="CASCADE"))
    aluno_id: Mapped[int] = mapped_column(ForeignKey("aluno.id", ondelete="CASCADE"), index=True)
    criado_em: Mapped[datetime] = mapped_column(server_default=func.now())

    rodada: Mapped[Rodada] = relationship()
    tarefas: Mapped[list["Tarefa"]] = relationship(order_by="Tarefa.ordem", passive_deletes=True)


class TabelaPacote(Base):
    """Um CSV do pacote, comprimido com gzip. É entregue ao Colab sem passar por nenhuma conversão."""

    __tablename__ = "tabela_pacote"

    pacote_id: Mapped[int] = mapped_column(ForeignKey("pacote.id", ondelete="CASCADE"), primary_key=True)
    nome: Mapped[str] = mapped_column(String(60), primary_key=True)
    descricao: Mapped[dict] = mapped_column(JSON)  # JSON, e não JSONB, para manter a ordem das colunas
    csv_gz: Mapped[bytes] = mapped_column(deferred=True)


class Tarefa(Base):
    __tablename__ = "tarefa"
    __table_args__ = (UniqueConstraint("pacote_id", "codigo"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    pacote_id: Mapped[int] = mapped_column(ForeignKey("pacote.id", ondelete="CASCADE"))
    ordem: Mapped[int]
    codigo: Mapped[str] = mapped_column(String(10))  # "sc", "t1", "t2"...
    modulo: Mapped[str] = mapped_column(String(40))
    variacao: Mapped[str] = mapped_column(String(60))
    tipo: Mapped[str] = mapped_column(String(20))
    titulo: Mapped[str] = mapped_column(String(120))
    enunciado: Mapped[str]
    dicas: Mapped[list] = mapped_column(JSONB)
    correcao: Mapped[dict] = mapped_column(JSONB)
    gabarito: Mapped[dict] = mapped_column(JSONB, deferred=True)
    xp_maximo: Mapped[float]
    melhor_fracao: Mapped[float] = mapped_column(default=0.0)
    tentativas: Mapped[int] = mapped_column(default=0)
    dicas_vistas: Mapped[int] = mapped_column(default=0)
    concluida_em: Mapped[datetime | None]


class Entrega(Base):
    __tablename__ = "entrega"

    id: Mapped[int] = mapped_column(primary_key=True)
    tarefa_id: Mapped[int] = mapped_column(ForeignKey("tarefa.id", ondelete="CASCADE"), index=True)
    resposta: Mapped[dict | list | str | float | None] = mapped_column(JSONB)
    fracao: Mapped[float]
    mensagem: Mapped[str]
    enviada_em: Mapped[datetime] = mapped_column(server_default=func.now())


class Relatorio(Base):
    __tablename__ = "relatorio"
    __table_args__ = (
        UniqueConstraint("rodada_id", "aluno_id"),
        CheckConstraint("nota BETWEEN 0 AND 3", name="nota"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    rodada_id: Mapped[int] = mapped_column(ForeignKey("rodada.id", ondelete="CASCADE"))
    aluno_id: Mapped[int] = mapped_column(ForeignKey("aluno.id", ondelete="CASCADE"), index=True)
    texto: Mapped[str]
    # Imagem já convertida para WebP pelo servidor. Fica no banco: entra no backup e some junto com o relatório.
    imagem: Mapped[bytes | None] = mapped_column(deferred=True)
    tem_imagem: Mapped[bool] = mapped_column(default=False)
    nota: Mapped[int | None]
    comentario: Mapped[str] = mapped_column(default="")
    enviado_em: Mapped[datetime] = mapped_column(server_default=func.now())
    corrigido_em: Mapped[datetime | None]

    rodada: Mapped[Rodada] = relationship()
    aluno: Mapped[Aluno] = relationship()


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


# ------------------------------------------------------------ carreira
class Universo(Base):
    """O estadual de um aluno: o clube dele e 21 clubes do jogo, com calendário próprio."""

    __tablename__ = "universo"
    __table_args__ = (UniqueConstraint("liga_id", "estado"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    liga_id: Mapped[int] = mapped_column(ForeignKey("liga.id", ondelete="CASCADE"), index=True)
    aluno_id: Mapped[int] = mapped_column(ForeignKey("aluno.id", ondelete="CASCADE"), unique=True)
    estado: Mapped[str] = mapped_column(String(2))
    divisao: Mapped[str] = mapped_column(String(1), default="C")
    caixa: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
    departamentos: Mapped[dict] = mapped_column(JSONB, default=dict, server_default=text("'{}'::jsonb"))
    festa: Mapped[dict | None] = mapped_column(JSONB)  # missão 15: cor do uniforme comemorativo e lema
    criado_em: Mapped[datetime] = mapped_column(server_default=func.now())

    aluno: Mapped["Aluno"] = relationship()
    clubes: Mapped[list["ClubeCarreira"]] = relationship(
        order_by="ClubeCarreira.id", cascade="all, delete-orphan", passive_deletes=True
    )
    fases: Mapped[list["FaseCarreira"]] = relationship(
        order_by="FaseCarreira.numero", cascade="all, delete-orphan", passive_deletes=True
    )


class ClubeCarreira(Base):
    """Clube do jogo num universo. O elenco é gerado da semente sempre que preciso: não fica no banco."""

    __tablename__ = "clube_carreira"

    id: Mapped[int] = mapped_column(primary_key=True)
    universo_id: Mapped[int] = mapped_column(ForeignKey("universo.id", ondelete="CASCADE"), index=True)
    divisao: Mapped[str] = mapped_column(String(1))
    nome: Mapped[str] = mapped_column(String(40))
    cor_primaria: Mapped[str] = mapped_column(String(7))
    cor_secundaria: Mapped[str] = mapped_column(String(7))
    escudo: Mapped[dict] = mapped_column(JSONB)
    forca: Mapped[float]
    estilo: Mapped[str] = mapped_column(String(20))
    faixa_fragil: Mapped[int]
    semente: Mapped[str] = mapped_column(String(64))


class FaseCarreira(Base):
    """Cinco rodadas numa divisão. Índice 0 da tabela = o clube do aluno; 1 a 7 = `clubes` (ids)."""

    __tablename__ = "fase_carreira"
    __table_args__ = (UniqueConstraint("universo_id", "numero"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    universo_id: Mapped[int] = mapped_column(ForeignKey("universo.id", ondelete="CASCADE"))
    numero: Mapped[int]
    divisao: Mapped[str] = mapped_column(String(1))
    clubes: Mapped[list] = mapped_column(JSONB)
    tabela: Mapped[dict] = mapped_column(JSONB)
    rodadas_jogadas: Mapped[int] = mapped_column(default=0)
    posicao_final: Mapped[int | None]
    subiu: Mapped[bool | None]

    jogos: Mapped[list["JogoCarreira"]] = relationship(
        order_by="JogoCarreira.id", cascade="all, delete-orphan", passive_deletes=True
    )


class JogoCarreira(Base):
    __tablename__ = "jogo_carreira"

    id: Mapped[int] = mapped_column(primary_key=True)
    fase_id: Mapped[int] = mapped_column(ForeignKey("fase_carreira.id", ondelete="CASCADE"), index=True)
    rodada: Mapped[int]  # 0 a 4
    jornada: Mapped[int]  # 1 a 14
    mandante: Mapped[int]  # índice na tabela da fase
    visitante: Mapped[int]
    gols_mandante: Mapped[int]
    gols_visitante: Mapped[int]
    semente: Mapped[str] = mapped_column(String(64))
    versao_motor: Mapped[int]
    # Só nos jogos do aluno: o que o telão mostra
    estatisticas: Mapped[dict | None] = mapped_column(JSONB, deferred=True)
    eventos: Mapped[list | None] = mapped_column(JSONB, deferred=True)


class MissaoCarreira(Base):
    """Uma missão entregue (todas as tarefas enviadas). Cada uma dispara uma rodada, na ordem de entrega."""

    __tablename__ = "missao_carreira"
    __table_args__ = (
        UniqueConstraint("universo_id", "rodada_id"),
        UniqueConstraint("universo_id", "ordem", name="uq_missao_carreira_universo_id_ordem"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    universo_id: Mapped[int] = mapped_column(ForeignKey("universo.id", ondelete="CASCADE"))
    rodada_id: Mapped[int] = mapped_column(ForeignKey("rodada.id", ondelete="CASCADE"))
    ordem: Mapped[int]  # 1 = a primeira entregue
    atrasada: Mapped[bool] = mapped_column(default=False, server_default=text("false"))  # paga metade
    entregue_em: Mapped[datetime] = mapped_column(server_default=func.now())
    jogada_em: Mapped[datetime | None]


class LancamentoCarreira(Base):
    """Extrato do caixa do clube. `missao_id` liga os pagamentos de uma missão (para acertar a qualidade)."""

    __tablename__ = "lancamento_carreira"

    id: Mapped[int] = mapped_column(primary_key=True)
    universo_id: Mapped[int] = mapped_column(ForeignKey("universo.id", ondelete="CASCADE"), index=True)
    missao_id: Mapped[int | None] = mapped_column(ForeignKey("missao_carreira.id", ondelete="CASCADE"))
    tipo: Mapped[str] = mapped_column(String(20))
    valor: Mapped[int] = mapped_column(BigInteger)
    descricao: Mapped[str] = mapped_column(String(120))
    criado_em: Mapped[datetime] = mapped_column(server_default=func.now())


class EmprestimoCarreira(Base):
    """Pedido de empréstimo ao banco (o professor). Ele aprova com o valor pedido ou outro, ou recusa."""

    __tablename__ = "emprestimo_carreira"

    id: Mapped[int] = mapped_column(primary_key=True)
    universo_id: Mapped[int] = mapped_column(ForeignKey("universo.id", ondelete="CASCADE"), index=True)
    valor_pedido: Mapped[int] = mapped_column(BigInteger)
    justificativa: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(12), default="pendente")  # pendente, aprovado, recusado
    valor_concedido: Mapped[int | None] = mapped_column(BigInteger)
    resposta: Mapped[str | None] = mapped_column(String(300))
    criado_em: Mapped[datetime] = mapped_column(server_default=func.now())
    respondido_em: Mapped[datetime | None]


class RelatorioScouting(Base):
    """Relatório de scouting enviado pelo Colab: os alvos analisados e a justificativa do aluno."""

    __tablename__ = "relatorio_scouting"

    id: Mapped[int] = mapped_column(primary_key=True)
    universo_id: Mapped[int] = mapped_column(ForeignKey("universo.id", ondelete="CASCADE"), index=True)
    alvos: Mapped[list] = mapped_column(JSONB)  # ids da base de jogadores
    texto: Mapped[str]
    enviado_em: Mapped[datetime] = mapped_column(server_default=func.now())

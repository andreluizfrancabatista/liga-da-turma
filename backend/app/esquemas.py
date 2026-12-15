"""Entradas e saídas da API. Campos desconhecidos são recusados e todo texto tem tamanho máximo."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


TextoNome = Annotated[str, Field(min_length=1, max_length=200)]
TextoPin = Annotated[str, Field(min_length=1, max_length=20)]
TextoCor = Annotated[str, Field(max_length=7)]


# ------------------------------------------------------------ entradas
class LoginProfessor(Entrada):
    # Sem str_strip na senha: espaços fazem parte dela
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)
    email: str = Field(min_length=3, max_length=254)
    senha: str = Field(min_length=1, max_length=200)


class ConfiguracoesLiga(Entrada):
    tamanho: int = Field(default=20, ge=4, le=60)
    bots_reserva: int = Field(default=2, ge=0, le=10)

    @field_validator("tamanho")
    @classmethod
    def _par(cls, valor: int) -> int:
        if valor % 2:
            raise ValueError("o número de clubes precisa ser par")
        return valor


class CriarLiga(Entrada):
    nome: TextoNome
    configuracoes: ConfiguracoesLiga = ConfiguracoesLiga()


class EditarLiga(Entrada):
    nome: TextoNome | None = None
    configuracoes: ConfiguracoesLiga | None = None


class DuplicarLiga(Entrada):
    nome: TextoNome


class ConfirmarNome(Entrada):
    confirmacao: str = Field(max_length=200)


class ResetarLiga(ConfirmarNome):
    manter_alunos: bool


class EditarAluno(Entrada):
    nome: TextoNome | None = None
    nome_clube: TextoNome | None = None


class EntrarNaLiga(Entrada):
    codigo: str = Field(min_length=1, max_length=20)
    nome_clube: TextoNome
    nome_aluno: TextoNome
    pin: TextoPin


class LoginAluno(Entrada):
    codigo: str = Field(min_length=1, max_length=20)
    nome_clube: TextoNome
    pin: TextoPin


class EditarClube(Entrada):
    nome: TextoNome
    cor_primaria: TextoCor
    cor_secundaria: TextoCor


class TrocarPin(Entrada):
    pin_atual: TextoPin
    pin_novo: TextoPin


class AbrirRodada(Entrada):
    modulo: str = Field(max_length=40)
    com_sujeira: bool = False
    jornadas: int = Field(default=1, ge=1, le=5)


class FecharRodada(Entrada):
    # Permite mudar de ideia sobre quantas jornadas simular na hora de fechar
    jornadas: int | None = Field(default=None, ge=1, le=5)


# ------------------------------------------------------------ saídas
class ProfessorSaida(BaseModel):
    nome: str
    email: str


class ClubeSaida(BaseModel):
    """Só dados públicos do clube. O nome do aluno nunca aparece aqui."""

    id: int
    nome: str
    cor_primaria: str
    cor_secundaria: str
    bot: bool


class AlunoNoPainel(BaseModel):
    id: int
    nome: str
    clube: ClubeSaida
    entrou_em: datetime
    ultimo_acesso_em: datetime | None


class LigaResumo(BaseModel):
    id: int
    nome: str
    codigo: str
    status: str
    criada_em: datetime
    total_clubes: int
    total_alunos: int


class LigaDetalhe(LigaResumo):
    configuracoes: ConfiguracoesLiga
    alunos: list[AlunoNoPainel]
    bots: list[ClubeSaida]


class LigaDoAluno(BaseModel):
    nome: str
    codigo: str
    status: str


class EstadoAluno(BaseModel):
    nome: str
    clube: ClubeSaida
    liga: LigaDoAluno
    clubes: list[ClubeSaida]


class TokenSaida(BaseModel):
    token: str


class PinSaida(BaseModel):
    pin: str


class Jogo(BaseModel):
    """Próximo compromisso de um clube."""

    jornada: int
    mando: bool
    adversario: ClubeSaida


class RodadaSaida(BaseModel):
    id: int
    numero: int
    modulo: str
    com_sujeira: bool
    jornadas: int
    status: str
    aberta_em: datetime
    fechada_em: datetime | None
    publicada_em: datetime | None


class ModuloNaLiga(BaseModel):
    id: str
    vezes: int
    sugerido: bool


class PainelRodadas(BaseModel):
    em_andamento: RodadaSaida | None
    historico: list[RodadaSaida]
    modulos: list[ModuloNaLiga]


class LinhaTabela(BaseModel):
    posicao: int
    clube: ClubeSaida
    pontos: int
    jogos: int
    vitorias: int
    empates: int
    derrotas: int
    gols_pro: int
    gols_contra: int
    saldo: int
    ultimos: list[str]


class PlacarSaida(BaseModel):
    id: int
    mandante_id: int
    visitante_id: int
    gols_mandante: int
    gols_visitante: int


class JornadaSaida(BaseModel):
    numero: int
    rodada: int
    publicada: bool
    partidas: list[PlacarSaida]


class CampeonatoSaida(BaseModel):
    tabela: list[LinhaTabela]
    jornadas: list[JornadaSaida]


class JogadorSaida(BaseModel):
    id: int
    numero: int
    nome: str
    posicao: str
    idade: int
    altura_cm: int
    peso_kg: int
    pe: str
    fora_por: int
    jogos: int
    gols: int
    assistencias: int
    nota_media: float | None


class PartidaSaida(PlacarSaida):
    jornada: int
    mandante: ClubeSaida
    visitante: ClubeSaida
    estatisticas: dict
    eventos: list[dict]
    jogadores: dict[int, str]


class RodadaDoAluno(BaseModel):
    """O que o aluno vê da rodada. Com status 'fechada', os resultados ainda não foram publicados."""

    rodada: RodadaSaida | None
    jogos: list[Jogo]
    jornadas_publicadas: int

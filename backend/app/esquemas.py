"""Entradas e saídas da API. Campos desconhecidos são recusados e todo texto tem tamanho máximo."""

import json
import re
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, field_validator, model_validator

from app.dados import escudos


class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @model_validator(mode="after")
    def _aceito_pelo_banco(self):
        """O PostgreSQL não guarda o caractere nulo nem NaN e infinito em JSON."""
        if "\\u0000" in json.dumps(self.model_dump(mode="python"), allow_nan=False, default=str):
            raise ValueError("caractere não permitido")
        return self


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
    # Supercopa: P(A) = XP_A^k / (XP_A^k + XP_B^k). Vale até a homologação, quando a Supercopa é sorteada
    supercopa_k: float = Field(default=2, ge=1, le=3)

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


class Escudo(Entrada):
    forma: Literal[escudos.FORMAS]
    padrao: Literal[escudos.PADROES]
    simbolo: Literal[escudos.SIMBOLOS]
    # Uma cor livre (#RRGGBB) ou um dos nomes antigos (primaria, secundaria, branco, preto), ainda aceitos
    cor_simbolo: Annotated[str, Field(max_length=10)]
    tamanho_simbolo: Literal["menor", "atual", "maior"] = "atual"

    @field_validator("cor_simbolo")
    @classmethod
    def _cor_simbolo(cls, valor: str) -> str:
        if valor in escudos.CORES_SIMBOLO:
            return valor
        if re.fullmatch(r"#[0-9a-fA-F]{6}", valor):
            return valor.upper()
        raise ValueError("cor do símbolo inválida")


class EditarClube(Entrada):
    nome: TextoNome
    cor_primaria: TextoCor
    cor_secundaria: TextoCor
    # Opcional para não quebrar telas antigas abertas durante uma atualização
    escudo: Escudo | None = None


class TrocarPin(Entrada):
    pin_atual: TextoPin
    pin_novo: TextoPin


class EnviarResposta(Entrada):
    resposta: JsonValue


class EscreverRelatorio(Entrada):
    texto: str = Field(max_length=1200)


class CorrigirRelatorio(Entrada):
    nota: int | None = Field(ge=0, le=3)
    comentario: str = Field(default="", max_length=600)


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
    escudo: dict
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
    # Só nas arquivadas: quando a liga será excluída automaticamente (retenção)
    excluir_em: datetime | None = None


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


class RodadaSaida(BaseModel):
    id: int
    numero: int
    modulo: str
    valor_xp: int
    status: str
    aberta_em: datetime
    fechada_em: datetime | None


class VersaoDoAluno(BaseModel):
    """Consultada a cada poucos segundos: muda quando há entrega, dica, missão nova, correção ou rodada jogada."""

    versao: str


# ------------------------------------------------------------ atividades
class TarefaSaida(BaseModel):
    codigo: str
    titulo: str
    modulo: str
    tipo: str
    xp_maximo: int
    xp: int
    tentativas: int
    dicas_vistas: int
    total_dicas: int
    concluida: bool
    reais: int | None = None  # o dinheiro da qualidade desta tarefa (já ganho e máximo)
    reais_maximo: int | None = None


class TarefaColab(TarefaSaida):
    enunciado: str


class RelatorioSaida(BaseModel):
    id: int
    texto: str
    tem_imagem: bool
    nota: int | None
    comentario: str
    enviado_em: datetime


class DinheiroDaMissao(BaseModel):
    entrega: int  # paga quando todas as tarefas foram enviadas (metade depois do prazo)
    entregue: bool
    relatorio: int  # parte da qualidade que vem do relatório (já ganha)
    relatorio_maximo: int


class AtividadeSaida(BaseModel):
    notebook: str
    missao: int
    modulo: str
    prazo_aberto: bool
    tarefas: list[TarefaSaida]
    relatorio: RelatorioSaida | None
    dinheiro: DinheiroDaMissao | None = None


class NivelSaida(BaseModel):
    id: str
    a_partir: int


class ProgressoSaida(BaseModel):
    xp: int
    nivel: NivelSaida
    proximo_nivel: NivelSaida | None
    niveis: list[NivelSaida]


class TabelaColab(BaseModel):
    nome: str
    descricao: str
    colunas: dict[str, str]


class RodadaColab(BaseModel):
    numero: int
    modulo: str
    clube: str
    tarefas: list[TarefaColab]
    tabelas: list[TabelaColab]


class DicaSaida(BaseModel):
    dica: str | None
    numero: int
    total: int


class ResultadoEntrega(BaseModel):
    correta: bool
    mensagem: str
    xp: int
    xp_maximo: int
    ja_concluida: bool


class RelatorioParaCorrigir(RelatorioSaida):
    rodada: int
    modulo: str
    aluno: str
    clube: ClubeSaida


class XpDoAluno(BaseModel):
    aluno_id: int
    nome: str
    clube: ClubeSaida
    total: int
    nivel: str
    por_rodada: dict[int, int]
    por_modulo: dict[str, int]
    relatorios_corrigidos: int
    relatorios_pendentes: int


class XpDaLiga(BaseModel):
    rodadas: list[RodadaSaida]
    alunos: list[XpDoAluno]


# ------------------------------------------------------------ carreira
class EscolherEstado(Entrada):
    estado: Annotated[str, Field(min_length=2, max_length=2)]


class EnviarScouting(Entrada):
    alvos: Annotated[list[int], Field(min_length=1, max_length=10)]
    texto: Annotated[str, Field(max_length=4000)]


class FestaDaTorcida(Entrada):
    cor: Annotated[str, Field(pattern=r"^#[0-9a-fA-F]{6}$")]
    lema: Annotated[str, Field(min_length=3, max_length=60)]


class PedirEmprestimo(Entrada):
    valor: int = Field(ge=10_000, le=5_000_000)
    justificativa: Annotated[str, Field(min_length=20, max_length=500)]


class ResponderEmprestimo(Entrada):
    aprovar: bool
    valor: int | None = Field(default=None, ge=1_000, le=20_000_000)  # vazio: o valor pedido
    resposta: Annotated[str | None, Field(max_length=300)] = None

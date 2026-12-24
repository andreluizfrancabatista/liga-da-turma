"""Entradas e saídas da API. Campos desconhecidos são recusados e todo texto tem tamanho máximo."""

import json
import re
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, field_validator, model_validator

from app.dados import escudos
from app.modulos import XP_PADRAO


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
    # XP de cada módulo, usado nas próximas rodadas que forem abertas
    xp: dict[str, Annotated[int, Field(ge=0, le=1000)]] = Field(default_factory=lambda: dict(XP_PADRAO))
    # XP que equivale à nota 10, só como sugestão para o professor
    xp_referencia: int | None = Field(default=None, ge=1, le=100000)
    # "carreira": cada aluno no seu estadual, com missões; "campeonato": o modo antigo, liga compartilhada
    modo: Literal["campeonato", "carreira"] = "campeonato"
    # Supercopa: P(A) = XP_A^k / (XP_A^k + XP_B^k). Vale até a homologação, quando a Supercopa é sorteada
    supercopa_k: float = Field(default=2, ge=1, le=3)

    @field_validator("xp")
    @classmethod
    def _todos_os_modulos(cls, valor: dict[str, int]) -> dict[str, int]:
        if not valor.keys() <= XP_PADRAO.keys():
            raise ValueError("módulo desconhecido")
        return XP_PADRAO | valor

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


class AbrirRodada(Entrada):
    modulo: str = Field(max_length=40)
    com_sujeira: bool = False
    jornadas: int = Field(default=1, ge=1, le=5)


class FecharRodada(Entrada):
    # Permite mudar de ideia sobre quantas jornadas simular na hora de fechar
    jornadas: int | None = Field(default=None, ge=1, le=5)


class EnviarResposta(Entrada):
    resposta: JsonValue


class TomarDecisao(Entrada):
    escolha: dict[Annotated[str, Field(max_length=40)], list[Annotated[str, Field(max_length=40)]]]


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
    modo: str = "campeonato"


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
    valor_xp: int
    jornadas: int
    status: str
    aberta_em: datetime
    fechada_em: datetime | None
    publicada_em: datetime | None


class ModuloNaLiga(BaseModel):
    id: str
    vezes: int
    sugerido: bool
    disponivel: bool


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


class LanceTelao(BaseModel):
    minuto: int
    # gol, trave, defesa, cartao_vermelho ou lesao
    tipo: str
    lado: str
    jogador: str | None = None
    assistencia: str | None = None
    origem: str | None = None


class PartidaTelao(BaseModel):
    id: int
    mandante: ClubeSaida
    visitante: ClubeSaida
    gols_mandante: int
    gols_visitante: int
    # posse, finalizacoes, no_alvo e xg, cada um como [mandante, visitante]
    numeros: dict[str, list[float]]
    lances: list[LanceTelao]


class JornadaTelao(BaseModel):
    numero: int
    partidas: list[PartidaTelao]


class RodadaTelao(BaseModel):
    numero: int
    modulo: str
    status: str


class TelaoSaida(BaseModel):
    """O fechamento de uma rodada, para projetar em aula. Só clubes: nenhum nome de aluno."""

    liga: str
    rodada: RodadaTelao | None
    # True enquanto a turma ainda não viu estes resultados
    pode_publicar: bool
    jornadas: list[JornadaTelao]
    tabela_antes: list[LinhaTabela]
    tabela_depois: list[LinhaTabela]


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
    # Muda quando há entrega, decisão ou relatório corrigido: a interface busca os detalhes de novo
    versao: str


# ------------------------------------------------------------ atividades
class TarefaSaida(BaseModel):
    codigo: str
    titulo: str
    modulo: str
    tipo: str
    para_decidir: bool
    xp_maximo: float
    xp: float
    tentativas: int
    dicas_vistas: int
    total_dicas: int
    concluida: bool
    reais: int | None = None  # modo carreira: o dinheiro da qualidade desta tarefa (já ganho e máximo)
    reais_maximo: int | None = None


class TarefaColab(TarefaSaida):
    enunciado: str


class OpcaoSaida(BaseModel):
    id: str
    rotulo: str


class CampoDecisao(BaseModel):
    id: str
    rotulo: str
    maximo: int
    opcoes: list[OpcaoSaida]


class RespostaEnviada(BaseModel):
    codigo: str
    titulo: str
    resposta: str


class DecisaoSaida(BaseModel):
    texto: str
    liberada: bool
    faltam: list[str]
    respostas: list[RespostaEnviada]
    campos: list[CampoDecisao]
    escolha: dict[str, list[str]] | None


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
    missao: int = 0  # número da rodada (no modo carreira, a missão)
    modulo: str = ""
    prazo_aberto: bool = True
    tarefas: list[TarefaSaida]
    decisao: DecisaoSaida
    relatorio: RelatorioSaida | None
    dinheiro: DinheiroDaMissao | None = None  # só no modo carreira


class NivelSaida(BaseModel):
    id: str
    a_partir: int


class RodadaPassada(BaseModel):
    numero: int
    modulo: str
    xp: float
    tarefas_concluidas: int
    tarefas: int
    relatorio: RelatorioSaida | None
    # Só preenchidos se o aluno decidiu
    decisao: str | None
    melhor_escolha: dict[str, list[str]]


class ProgressoSaida(BaseModel):
    xp: float
    nivel: NivelSaida
    proximo_nivel: NivelSaida | None
    niveis: list[NivelSaida]
    rodadas: list[RodadaPassada]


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
    xp: float
    xp_maximo: float
    ja_concluida: bool
    decisao_liberada: bool


class EntregaDoAluno(BaseModel):
    aluno_id: int
    nome: str
    clube: ClubeSaida
    concluidas: list[str]
    tentadas: list[str]
    tentativas: int
    dicas: int
    decidiu: bool
    relatorio: bool


class AcompanhamentoSaida(BaseModel):
    tarefas: list[str]
    alunos: list[EntregaDoAluno]


class RelatorioParaCorrigir(RelatorioSaida):
    rodada: int
    modulo: str
    aluno: str
    clube: ClubeSaida


class XpDoAluno(BaseModel):
    aluno_id: int
    nome: str
    clube: ClubeSaida
    total: float
    nivel: str
    nota_sugerida: float | None
    por_rodada: dict[int, float]
    por_modulo: dict[str, float]
    relatorios_corrigidos: int
    relatorios_pendentes: int


class XpDaLiga(BaseModel):
    rodadas: list[RodadaSaida]
    alunos: list[XpDoAluno]


# ------------------------------------------------------------ modo carreira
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

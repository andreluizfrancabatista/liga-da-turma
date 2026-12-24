"""As 15 missões do semestre, na ordem fixa, e o ciclo de cada uma.

O professor libera as missões no ritmo da turma. Uma missão liberada fica disponível até a homologação:
- prazo aberto (status ABERTA): entrega paga o valor cheio, e o relatório do módulo pode ser enviado;
- prazo encerrado (status FECHADA): a entrega ainda vale XP e dispara a rodada, mas paga metade, e o
  relatório que não veio conta zero.
As 14 primeiras somam os 100 XP do semestre. A 15ª, a Festa da torcida, é de entretenimento e não vale XP.
"""

from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.erros import ErroApi
from app.modelos import Aluno, Liga, MissaoCarreira, Rodada, StatusLiga, StatusRodada, Universo
from app.seguranca import agora


@dataclass(frozen=True)
class Missao:
    numero: int
    modulo: str
    xp: int
    notebook: str | None  # None: a missão acontece no próprio jogo


MISSOES = (
    Missao(1, "abertura", 5, "00-abertura.ipynb"),
    Missao(2, "limpeza-1", 7, "01-limpeza-1.ipynb"),
    Missao(3, "limpeza-2", 7, "02-limpeza-2.ipynb"),
    Missao(4, "visualizacao", 7, "03-visualizacao.ipynb"),
    Missao(5, "correlacao", 7, "04-correlacao.ipynb"),
    Missao(6, "atributos", 7, "05-atributos.ipynb"),
    Missao(7, "regressao-linear", 7, "06-regressao-linear.ipynb"),
    Missao(8, "regressao-logistica", 7, "07-regressao-logistica.ipynb"),
    Missao(9, "knn", 7, "08-knn.ipynb"),
    Missao(10, "arvore", 7, "09-arvore.ipynb"),
    Missao(11, "random-forest", 7, "10-random-forest.ipynb"),
    Missao(12, "agrupamento", 7, "11-agrupamento.ipynb"),
    Missao(13, "pycaret", 7, "12-pycaret.ipynb"),
    Missao(14, "extra", 11, "13-extra.ipynb"),
    Missao(15, "festa", 0, None),
)
assert sum(m.xp for m in MISSOES) == 100
FESTA = 15

# XP de cada tarefa, sempre inteiro. O relatório vale a nota (0 a 3 XP); na missão 1, até 1 XP.
XP_DAS_TAREFAS = {1: {"sc": 1, "t1": 1, "t2": 1, "t3": 1}, 14: {"t1": 2, "t2": 3, "t3": 3}}
XP_DAS_TAREFAS_PADRAO = {"t1": 1, "t2": 1, "t3": 2}


def xp_da_tarefa(numero: int, codigo: str) -> int:
    return XP_DAS_TAREFAS.get(numero, XP_DAS_TAREFAS_PADRAO)[codigo]


def xp_do_relatorio_maximo(numero: int) -> int:
    return 1 if numero == 1 else 3


for _m in MISSOES[:-1]:  # cada missão soma exatamente o seu XP
    _tarefas = sum(XP_DAS_TAREFAS.get(_m.numero, XP_DAS_TAREFAS_PADRAO).values())
    assert _tarefas + xp_do_relatorio_maximo(_m.numero) == _m.xp


def da_rodada(rodada: Rodada) -> Missao:
    return MISSOES[rodada.numero - 1]


def liberadas(db: Session, liga_id: int) -> list[Rodada]:
    consulta = select(Rodada).where(Rodada.liga_id == liga_id).order_by(Rodada.numero)
    return list(db.scalars(consulta))


def liberar(db: Session, liga: Liga) -> Rodada:
    """Libera a próxima missão da ordem."""
    if liga.status is not StatusLiga.ATIVA:
        raise ErroApi("status_nao_permite")
    proxima = (db.scalar(select(func.max(Rodada.numero)).where(Rodada.liga_id == liga.id)) or 0) + 1
    if proxima > len(MISSOES):
        raise ErroApi("sem_missoes")
    missao = MISSOES[proxima - 1]
    rodada = Rodada(liga_id=liga.id, numero=proxima, modulo=missao.modulo, valor_xp=missao.xp, jornadas=1)
    db.add(rodada)
    db.flush()
    return rodada


def encerrar_prazo(db: Session, liga: Liga, numero: int) -> Rodada:
    rodada = db.scalar(select(Rodada).where(Rodada.liga_id == liga.id, Rodada.numero == numero).with_for_update())
    if rodada is None:
        raise ErroApi("nao_encontrado")
    if rodada.status is StatusRodada.ABERTA:
        rodada.status = StatusRodada.FECHADA
        rodada.fechada_em = agora()
    return rodada


def buscar(db: Session, aluno: Aluno, numero: int | None, *, travar: bool = False) -> Rodada:
    """A missão pedida, ou, sem número, a primeira liberada que o aluno ainda não entregou (ou a última)."""
    consulta = select(Rodada).where(Rodada.liga_id == aluno.clube.liga_id)
    if numero is not None:
        consulta = consulta.where(Rodada.numero == numero)
    else:
        entregues = (
            select(MissaoCarreira.rodada_id)
            .join(Universo, Universo.id == MissaoCarreira.universo_id)
            .where(Universo.aluno_id == aluno.id)
        )
        pendentes = consulta.where(Rodada.id.not_in(entregues), Rodada.numero != FESTA).order_by(Rodada.numero)
        if rodada := db.scalar(pendentes.limit(1)):
            consulta = select(Rodada).where(Rodada.id == rodada.id)
        else:
            consulta = consulta.where(Rodada.numero != FESTA).order_by(Rodada.numero.desc())
    if travar:
        consulta = consulta.with_for_update(read=True)
    rodada = db.scalar(consulta.limit(1))
    if rodada is None:
        raise ErroApi("missao_nao_liberada")
    return rodada


def prazo_aberto(rodada: Rodada) -> bool:
    return rodada.status is StatusRodada.ABERTA

"""O que os geradores das missões enxergam no modo carreira.

Os módulos continuam analisando partidas do clube do aluno e do próximo adversário, agora tiradas do
estadual dele: a temporada passada (30 jogos simulados quando o universo é criado) e os jogos que o
clube já fez na carreira. As partidas do adversário são simuladas na hora, sempre iguais (semente fixa).
"""

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session, undefer

from app.carreira import mercado, rodadas
from app.carreira import universo as carreira
from app.modelos import Aluno, ClubeCarreira, FaseCarreira, JogoCarreira, Liga, Universo
from app.modulos.abertura.gerador import tabela_mercado
from app.modulos.base import Contexto
from app.simulacao import elenco, motor
from app.simulacao.calendario import confrontos
from app.simulacao.sementes import derivar

JOGOS_TEMPORADA_PASSADA = 30
JOGOS_ADVERSARIO = 15
TEMPORADA_PASSADA = 0  # número da fase que guarda a temporada passada


def _sem_forca(time: elenco.Time) -> elenco.Time:
    time.forca = 0.0
    return time


def criar_temporada_passada(db: Session, liga: Liga, universo: Universo) -> None:
    """30 jogos do elenco inicial contra os clubes da Série C. Só servem de dados para as missões."""
    rivais = [c for c in universo.clubes if c.divisao == "C"]
    fase = FaseCarreira(
        numero=TEMPORADA_PASSADA,
        divisao="C",
        clubes=[c.id for c in rivais],
        tabela={},
        rodadas_jogadas=0,
    )
    universo.fases.insert(0, fase)
    aluno = _sem_forca(carreira.time_do_aluno(db, universo.aluno))
    for jornada in range(1, JOGOS_TEMPORADA_PASSADA + 1):
        k = (jornada - 1) % len(rivais)
        rival = _sem_forca(carreira.time_do_jogo(rivais[k]))
        em_casa = jornada % 2 == 1
        casa, fora = (aluno, rival) if em_casa else (rival, aluno)
        semente = derivar(liga.segredo, "carreira", "temporada-passada", universo.id, jornada)
        partida = motor.simular(semente, casa, fora)
        fase.jogos.append(
            JogoCarreira(
                rodada=0,
                jornada=jornada,
                mandante=0 if em_casa else k + 1,
                visitante=k + 1 if em_casa else 0,
                gols_mandante=partida.gols[0],
                gols_visitante=partida.gols[1],
                semente=semente,
                versao_motor=motor.VERSAO,
                estatisticas=partida.estatisticas,
                eventos=partida.eventos,
            )
        )
        for j in aluno.jogadores:  # sem lesões arrastadas: é só um registro do passado
            j.fora_por = 0
    db.flush()


def _proximo_adversario(universo: Universo, clubes: dict[int, ClubeCarreira]) -> ClubeCarreira:
    fase = universo.fases[-1]
    if fase.numero == TEMPORADA_PASSADA or fase.rodadas_jogadas >= len(rodadas.JORNADAS_POR_RODADA):
        return clubes[fase.clubes[0]]
    jornada = int(fase.tabela.get("jornadas", 0)) + 1
    for m, v in confrontos(rodadas.CLUBES, jornada):
        if 0 in (m, v):
            return clubes[fase.clubes[(m or v) - 1]]
    return clubes[fase.clubes[0]]


def _partidas_do_adversario(liga: Liga, universo: Universo, adversario: ClubeCarreira, ids: dict[int, int]):
    """Jogos simulados do adversário contra os outros clubes da divisão dele."""
    outros = [c for c in universo.clubes if c.divisao == adversario.divisao and c.id != adversario.id]
    time = _sem_forca(carreira.time_do_jogo(adversario))
    partidas = []
    for jornada in range(1, JOGOS_ADVERSARIO + 1):
        rival_clube = outros[(jornada - 1) % len(outros)]
        rival = _sem_forca(carreira.time_do_jogo(rival_clube))
        em_casa = jornada % 2 == 0
        casa, fora = (time, rival) if em_casa else (rival, time)
        semente = derivar(liga.segredo, "carreira", "adversario", universo.id, adversario.id, jornada)
        p = motor.simular(semente, casa, fora)
        mandante, visitante = (adversario, rival_clube) if em_casa else (rival_clube, adversario)
        partidas.append(
            {
                "temporada": 0,
                "jornada": jornada,
                "mandante_id": ids.get(mandante.id, -mandante.id),
                "visitante_id": ids.get(visitante.id, -visitante.id),
                "estatisticas": p.estatisticas,
                "eventos": p.eventos,
            }
        )
    return partidas, [time, *(carreira.time_do_jogo(c) for c in outros)]


def montar(db: Session, liga: Liga, aluno: Aluno, rng: np.random.Generator) -> Contexto:
    universo = carreira.buscar(db, aluno)
    clubes = {c.id: c for c in universo.clubes}
    meu = carreira.time_do_aluno(db, aluno)
    ids = {}  # clube_carreira.id -> id usado nas tabelas (negativo, para não colidir com o do aluno)

    partidas = []
    jogos = db.scalars(
        select(JogoCarreira)
        .join(FaseCarreira, FaseCarreira.id == JogoCarreira.fase_id)
        .where(FaseCarreira.universo_id == universo.id, JogoCarreira.estatisticas.is_not(None))
        .order_by(FaseCarreira.numero, JogoCarreira.jornada, JogoCarreira.id)
        .options(undefer(JogoCarreira.estatisticas), undefer(JogoCarreira.eventos))
    )
    fases = {f.id: f for f in universo.fases}
    times_vistos = {}
    for j in jogos:
        fase = fases[j.fase_id]

        def clube_id(indice: int, fase=fase) -> int:
            if indice == 0:
                return aluno.clube_id
            return -fase.clubes[indice - 1]

        for indice in (j.mandante, j.visitante):
            if indice:
                times_vistos[fase.clubes[indice - 1]] = True
        partidas.append(
            {
                "temporada": fase.numero,
                "jornada": j.jornada,
                "mandante_id": clube_id(j.mandante),
                "visitante_id": clube_id(j.visitante),
                "estatisticas": j.estatisticas,
                "eventos": j.eventos,
            }
        )

    adversario = _proximo_adversario(universo, clubes)
    partidas_adversario, times_adversario = _partidas_do_adversario(liga, universo, adversario, ids)
    nomes = {j.id: j.nome for j in meu.jogadores}
    for clube_id in times_vistos:
        nomes |= {j.id: j.nome for j in carreira.time_do_jogo(clubes[clube_id]).jogadores}
    for time in times_adversario:
        nomes |= {j.id: j.nome for j in time.jogadores}

    return Contexto(
        rng=rng,
        clube_id=aluno.clube_id,
        adversario_id=-adversario.id,
        jogadores=meu.jogadores,
        partidas=partidas,
        partidas_adversario=partidas_adversario,
        nomes=nomes,
        estilo_adversario=adversario.estilo,
        mercado=tabela_mercado(mercado.base(liga)),
        atletas=mercado.base(liga),
    )

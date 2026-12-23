"""O estadual de cada aluno: criação, entrega de missões e rodadas.

Fluxo: o aluno envia todas as tarefas de uma missão -> a missão entra na fila (MissaoCarreira) -> a próxima
rodada do estadual dele é jogada, com a posição definida pelo aproveitamento de XP até ali.

Esperas:
- a última rodada de cada fase espera os relatórios das missões daquela fase: corrigidos, ou a missão
  fechada sem relatório (aí ele conta zero);
- a rodada da última missão do semestre espera a homologação da liga.
"""

import random

import numpy as np
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.carreira import faixas, forca, jogadores, rodadas
from app.dados import clubes_bots, escudos
from app.dados.estados import ESTADOS
from app.erros import ErroApi
from app.modelos import (
    Aluno,
    ClubeCarreira,
    FaseCarreira,
    Jogador,
    JogoCarreira,
    Liga,
    MissaoCarreira,
    Pacote,
    Relatorio,
    Rodada,
    StatusRodada,
    Tarefa,
    Universo,
)
from app.seguranca import agora
from app.servicos import xp as regras_xp
from app.simulacao import elenco, motor
from app.simulacao.sementes import derivar, gerador

DIVISOES = ("C", "B", "A")
RODADAS_POR_FASE = len(rodadas.JORNADAS_POR_RODADA)
MISSOES = 15
CLUBES_POR_DIVISAO = rodadas.CLUBES - 1
FORCA_INICIAL = 45.0
FORCA_BOTS = {"C": 42.0, "B": 48.0, "A": 54.0}
DESVIO_BOTS = 3.0
ID_BOTS = 10_000_000  # ids dos jogadores dos clubes do jogo, para não colidir com os do banco


# ------------------------------------------------------------ criação
def buscar(db: Session, aluno: Aluno, *, travar: bool = False) -> Universo | None:
    consulta = select(Universo).where(Universo.aluno_id == aluno.id)
    if travar:
        consulta = consulta.with_for_update().execution_options(populate_existing=True)
    return db.scalar(consulta)


def estados_livres(db: Session, liga: Liga) -> list[str]:
    ocupados = set(db.scalars(select(Universo.estado).where(Universo.liga_id == liga.id)))
    return [uf for uf in ESTADOS if uf not in ocupados]


def criar(db: Session, liga: Liga, aluno: Aluno, estado: str) -> Universo:
    estado = estado.strip().upper()
    if estado not in ESTADOS:
        raise ErroApi("estado_invalido")
    if buscar(db, aluno):
        raise ErroApi("universo_ja_existe")
    universo = Universo(liga_id=liga.id, aluno_id=aluno.id, estado=estado, divisao="C")
    db.add(universo)
    try:
        db.flush()
    except IntegrityError as erro:
        db.rollback()
        raise ErroApi("estado_ocupado") from erro

    sorteio = random.Random(derivar(liga.segredo, "carreira", "clubes", aluno.id))
    cidades = sorteio.sample(clubes_bots.CIDADES, len(DIVISOES) * CLUBES_POR_DIVISAO)
    numeros = gerador(derivar(liga.segredo, "carreira", "forcas", aluno.id))
    for k, cidade in enumerate(cidades):
        divisao = DIVISOES[k // CLUBES_POR_DIVISAO]
        primaria, secundaria = sorteio.choice(clubes_bots.CORES)
        universo.clubes.append(
            ClubeCarreira(
                divisao=divisao,
                nome=f"{sorteio.choice(clubes_bots.PREFIXOS)} {cidade}",
                cor_primaria=primaria,
                cor_secundaria=secundaria,
                escudo=escudos.sortear(sorteio),
                forca=round(float(numeros.normal(FORCA_BOTS[divisao], DESVIO_BOTS)), 1),
                estilo=sorteio.choice(list(motor.ESTILOS)),
                faixa_fragil=sorteio.randrange(6),
                semente=derivar(liga.segredo, "carreira", "elenco", aluno.id, k),
            )
        )
    db.flush()

    # O elenco inicial do aluno: 18 jogadores modestos
    db.execute(delete(Jogador).where(Jogador.clube_id == aluno.clube_id))
    rng = gerador(derivar(liga.segredo, "carreira", "elenco-inicial", aluno.id))
    for j in jogadores.gerar_elenco(rng, FORCA_INICIAL):
        db.add(
            Jogador(
                clube_id=aluno.clube_id,
                numero=j.numero,
                nome=j.nome,
                posicao=j.posicao,
                idade=j.idade,
                altura_cm=j.altura_cm,
                peso_kg=j.peso_kg,
                pe=j.pe,
                atributos=j.atributos,
                propensao_oculta=j.propensao,
            )
        )
    _nova_fase(universo, 1, "C")
    db.flush()
    return universo


def _nova_fase(universo: Universo, numero: int, divisao: str) -> FaseCarreira:
    ids = [c.id for c in universo.clubes if c.divisao == divisao]
    fase = FaseCarreira(numero=numero, divisao=divisao, clubes=ids, tabela=_tabela_json(rodadas.Tabela()))
    universo.fases.append(fase)
    universo.divisao = divisao
    return fase


def _tabela_json(t: rodadas.Tabela) -> dict:
    return {
        "pontos": t.pontos.tolist(),
        "vitorias": t.vitorias.tolist(),
        "gols_pro": t.gols_pro.tolist(),
        "gols_contra": t.gols_contra.tolist(),
        "jornadas": t.jornadas,
    }


def _tabela(dados: dict) -> rodadas.Tabela:
    return rodadas.Tabela(
        np.array(dados["pontos"]),
        np.array(dados["vitorias"]),
        np.array(dados["gols_pro"]),
        np.array(dados["gols_contra"]),
        dados["jornadas"],
    )


# ------------------------------------------------------------ XP
def xp_das_missoes(db: Session, aluno: Aluno, rodada_ids: list[int]) -> tuple[float, float]:
    """(XP obtido, XP máximo) das missões. Relatório pendente conta zero; o máximo inclui o relatório."""
    if not rodada_ids:
        return 0.0, 0.0
    obtido, maximo = db.execute(
        select(
            func.coalesce(func.sum(Tarefa.xp_maximo * Tarefa.melhor_fracao), 0),
            func.coalesce(func.sum(Tarefa.xp_maximo), 0),
        )
        .join(Pacote, Tarefa.pacote_id == Pacote.id)
        .where(Pacote.aluno_id == aluno.id, Pacote.rodada_id.in_(rodada_ids))
    ).one()
    valores = dict(db.execute(select(Rodada.id, Rodada.valor_xp).where(Rodada.id.in_(rodada_ids))).all())
    maximo += sum(regras_xp.do_relatorio(v, 3) for v in valores.values())
    for rodada_id, nota in db.execute(
        select(Relatorio.rodada_id, Relatorio.nota).where(
            Relatorio.aluno_id == aluno.id, Relatorio.rodada_id.in_(rodada_ids)
        )
    ):
        obtido += regras_xp.do_relatorio(valores[rodada_id], nota)
    return float(obtido), float(maximo)


def _relatorios_pendentes(db: Session, aluno: Aluno, rodada_ids: list[int]) -> bool:
    """Algum relatório ainda pode mudar o XP: enviado e sem correção, ou não enviado com a missão aberta."""
    enviados = dict(
        db.execute(
            select(Relatorio.rodada_id, Relatorio.nota).where(
                Relatorio.aluno_id == aluno.id, Relatorio.rodada_id.in_(rodada_ids)
            )
        ).all()
    )
    if any(nota is None for nota in enviados.values()):
        return True
    abertas = db.scalars(select(Rodada.id).where(Rodada.id.in_(rodada_ids), Rodada.status == StatusRodada.ABERTA))
    return any(r not in enviados for r in abertas)


# ------------------------------------------------------------ entregas
def missao_completa(pacote: Pacote) -> bool:
    return bool(pacote.tarefas) and all(t.tentativas > 0 for t in pacote.tarefas)


def registrar_entrega(db: Session, aluno: Aluno, pacote: Pacote) -> bool:
    """Chamado depois de cada envio de tarefa. Devolve True se a missão acabou de entrar na fila."""
    universo = buscar(db, aluno, travar=True)
    if universo is None or not missao_completa(pacote):
        return False
    missoes = db.scalars(select(MissaoCarreira).where(MissaoCarreira.universo_id == universo.id)).all()
    if any(m.rodada_id == pacote.rodada_id for m in missoes) or len(missoes) >= MISSOES:
        return False
    db.add(MissaoCarreira(universo_id=universo.id, rodada_id=pacote.rodada_id, ordem=len(missoes) + 1))
    db.flush()
    processar(db, universo)
    return True


def homologada(liga: Liga) -> bool:
    return bool((liga.configuracoes or {}).get("homologada_em"))


def processar_liga(db: Session, liga: Liga) -> None:
    """Depois de algo que vale para a turma toda (fechar uma missão, homologar)."""
    for universo in db.scalars(select(Universo).where(Universo.liga_id == liga.id).with_for_update()):
        processar(db, universo)


def homologar(db: Session, liga: Liga) -> None:
    liga.configuracoes = {**(liga.configuracoes or {}), "homologada_em": agora().isoformat()}
    db.flush()
    processar_liga(db, liga)


def situacao(db: Session, universo: Universo) -> str:
    """'pronta' (nada esperando), 'aguardando_correcao' ou 'aguardando_homologacao'."""
    pendente = _proxima(db, universo)
    if pendente is None:
        return "pronta"
    return _espera(db, universo, pendente) or "pronta"


def _proxima(db: Session, universo: Universo) -> MissaoCarreira | None:
    consulta = (
        select(MissaoCarreira)
        .where(MissaoCarreira.universo_id == universo.id, MissaoCarreira.jogada_em.is_(None))
        .order_by(MissaoCarreira.ordem)
        .limit(1)
    )
    return db.scalar(consulta)


def _missoes_ate(db: Session, universo: Universo, ordem: int, desde: int = 1) -> list[int]:
    consulta = select(MissaoCarreira.rodada_id).where(
        MissaoCarreira.universo_id == universo.id, MissaoCarreira.ordem.between(desde, ordem)
    )
    return list(db.scalars(consulta))


def _espera(db: Session, universo: Universo, missao: MissaoCarreira) -> str | None:
    rodada = (missao.ordem - 1) % RODADAS_POR_FASE
    if missao.ordem == MISSOES and not homologada(db.get(Liga, universo.liga_id)):
        return "aguardando_homologacao"
    if rodada == RODADAS_POR_FASE - 1:
        inicio = missao.ordem - RODADAS_POR_FASE + 1
        if _relatorios_pendentes(db, universo.aluno, _missoes_ate(db, universo, missao.ordem, inicio)):
            return "aguardando_correcao"
    return None


def processar(db: Session, universo: Universo) -> int:
    """Joga as rodadas que estão na fila e podem ser jogadas. Devolve quantas jogou."""
    jogadas = 0
    while (missao := _proxima(db, universo)) is not None and _espera(db, universo, missao) is None:
        _jogar(db, universo, missao)
        jogadas += 1
    return jogadas


# ------------------------------------------------------------ rodada
def _time_do_aluno(db: Session, aluno: Aluno) -> elenco.Time:
    registros = db.scalars(select(Jogador).where(Jogador.clube_id == aluno.clube_id).order_by(Jogador.id))
    jogadores_ = [
        elenco.Jogador(
            id=r.id,
            numero=r.numero,
            nome=r.nome,
            posicao=r.posicao,
            idade=r.idade,
            altura_cm=r.altura_cm,
            peso_kg=r.peso_kg,
            pe=r.pe,
            atributos=r.atributos,
            propensao=r.propensao_oculta,
        )
        for r in registros
    ]
    return elenco.Time(id=0, jogadores=jogadores_, estilo="posse", faixa_fragil=0)


def time_do_jogo(clube: ClubeCarreira, posicao_na_lista: int) -> elenco.Time:
    """Elenco de um clube do jogo, gerado da semente (sempre o mesmo)."""
    primeiro = ID_BOTS + 100 * posicao_na_lista
    jogadores_ = jogadores.gerar_elenco(gerador(clube.semente), clube.forca, primeiro_id=primeiro)
    return elenco.Time(id=clube.id, jogadores=jogadores_, estilo=clube.estilo, faixa_fragil=clube.faixa_fragil)


def _jogar(db: Session, universo: Universo, missao: MissaoCarreira) -> None:
    liga = db.get(Liga, universo.liga_id)
    aluno = universo.aluno
    fase = universo.fases[-1]
    rodada = (missao.ordem - 1) % RODADAS_POR_FASE
    assert fase.rodadas_jogadas == rodada, "fila de missões fora de ordem"

    obtido, maximo = xp_das_missoes(db, aluno, _missoes_ate(db, universo, missao.ordem))
    alvo = faixas.posicao(faixas.aproveitamento(obtido, maximo))

    clubes = {c.id: c for c in universo.clubes}
    times = [_time_do_aluno(db, aluno)] + [time_do_jogo(clubes[i], k + 1) for k, i in enumerate(fase.clubes)]
    forcas = [forca.forca_time(times[0].jogadores)] + [clubes[i].forca for i in fase.clubes]

    rng = gerador(derivar(liga.segredo, "carreira", "rodada", universo.id, fase.numero, rodada))
    jogos, tabela = rodadas.gerar_rodada(rng, _tabela(fase.tabela), rodada, forcas, alvo)
    for jogo in jogos:
        semente = derivar(liga.segredo, "carreira", "jogo", universo.id, fase.numero, jogo.jornada, jogo.mandante)
        registro = JogoCarreira(
            rodada=rodada,
            jornada=jogo.jornada,
            mandante=jogo.mandante,
            visitante=jogo.visitante,
            gols_mandante=jogo.gols_mandante,
            gols_visitante=jogo.gols_visitante,
            semente=semente,
            versao_motor=motor.VERSAO,
        )
        if 0 in (jogo.mandante, jogo.visitante):
            casa, fora = times[jogo.mandante], times[jogo.visitante]
            for t in (casa, fora):
                t.forca = 0.0
            partida = motor.simular(semente, casa, fora, gols_alvo=(jogo.gols_mandante, jogo.gols_visitante))
            registro.estatisticas, registro.eventos = partida.estatisticas, partida.eventos
        fase.jogos.append(registro)

    fase.tabela = _tabela_json(tabela)
    fase.rodadas_jogadas = rodada + 1
    missao.jogada_em = agora()
    if rodada == RODADAS_POR_FASE - 1:
        _encerrar_fase(universo, fase, tabela)
    db.flush()


def _encerrar_fase(universo: Universo, fase: FaseCarreira, tabela: rodadas.Tabela) -> None:
    fase.posicao_final = tabela.posicao()
    nivel = DIVISOES.index(fase.divisao)
    fase.subiu = faixas.sobe(fase.posicao_final) and nivel < len(DIVISOES) - 1
    if fase.numero * RODADAS_POR_FASE < MISSOES:
        _nova_fase(universo, fase.numero + 1, DIVISOES[nivel + 1] if fase.subiu else fase.divisao)


# ------------------------------------------------------------ leitura
def resumo(db: Session, universo: Universo) -> dict:
    """O que o painel do aluno mostra."""
    aluno = universo.aluno
    fase = universo.fases[-1]
    clubes = {c.id: c for c in universo.clubes}
    nomes = [aluno.clube.nome] + [clubes[i].nome for i in fase.clubes]
    tabela = _tabela(fase.tabela)
    saldo = tabela.gols_pro - tabela.gols_contra
    linhas = [
        {
            "posicao": k + 1,
            "indice": c,
            "clube": nomes[c],
            "do_aluno": c == 0,
            "pontos": int(tabela.pontos[c]),
            "vitorias": int(tabela.vitorias[c]),
            "gols_pro": int(tabela.gols_pro[c]),
            "gols_contra": int(tabela.gols_contra[c]),
            "saldo": int(saldo[c]),
        }
        for k, c in enumerate(tabela.ordem())
    ]
    entregues = _missoes_ate(db, universo, MISSOES)
    obtido, maximo = xp_das_missoes(db, aluno, entregues)
    aproveitamento = faixas.aproveitamento(obtido, maximo)
    jogos = [
        {
            "id": j.id,
            "rodada": j.rodada,
            "jornada": j.jornada,
            "mandante": nomes[j.mandante],
            "visitante": nomes[j.visitante],
            "gols_mandante": j.gols_mandante,
            "gols_visitante": j.gols_visitante,
            "do_aluno": 0 in (j.mandante, j.visitante),
        }
        for j in fase.jogos
    ]
    return {
        "estado": universo.estado,
        "nome_estado": ESTADOS[universo.estado],
        "divisao": fase.divisao,
        "fase": fase.numero,
        "rodadas_jogadas": fase.rodadas_jogadas,
        "missoes_entregues": len(entregues),
        "aproveitamento": round(aproveitamento, 1),
        "posicao_pelo_xp": faixas.posicao(aproveitamento),
        "situacao": situacao(db, universo),
        "tabela": linhas,
        "jogos": jogos,
        "fases": [
            {"numero": f.numero, "divisao": f.divisao, "posicao_final": f.posicao_final, "subiu": f.subiu}
            for f in universo.fases
        ],
    }

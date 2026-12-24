"""O estadual de cada aluno: criação, entrega de missões e rodadas.

Fluxo: o aluno envia todas as tarefas de uma missão -> a missão entra na fila (MissaoCarreira) -> quando o
relatório dela é corrigido, o estadual dele joga a "rodada" da missão (no jogo, 2 ou 3 rodadas de partidas,
que no código se chamam jornadas), com a posição definida pelo aproveitamento de XP até ali.

Esperas:
- cada missão espera o seu relatório: corrigido, ou a missão fechada sem relatório (aí ele conta zero);
  a última da fase confere de novo os relatórios da fase inteira;
- a última missão do semestre (a festa) espera a homologação da liga.
"""

import random

import numpy as np
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.carreira import economia, faixas, forca, jogadores, rodadas, scouting
from app.carreira import missoes as missoes_carreira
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
MISSOES = len(missoes_carreira.MISSOES)
CLUBES_POR_DIVISAO = rodadas.CLUBES - 1
FORCA_INICIAL = 45.0
FORCA_BOTS = {"C": 42.0, "B": 48.0, "A": 54.0}
# Os bots da fase acompanham o aluno: a média deles fica no máximo esta distância abaixo da força do time dele.
# Assim um elenco caro dá vantagem nos jogos, mas os placares continuam plausíveis em qualquer posição de XP.
BOTS_ATRAS = 3.0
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
    nomes = clubes_bots.nomes_variados(sorteio, cidades)
    for k, nome in enumerate(nomes):
        divisao = DIVISOES[k // CLUBES_POR_DIVISAO]
        primaria, secundaria = sorteio.choice(clubes_bots.CORES)
        universo.clubes.append(
            ClubeCarreira(
                divisao=divisao,
                nome=nome,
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

    # O elenco inicial do aluno: 18 jogadores modestos. O caixa começa pequeno e os departamentos no nível 1.
    db.execute(delete(Jogador).where(Jogador.clube_id == aluno.clube_id))
    rng = gerador(derivar(liga.segredo, "carreira", "elenco-inicial", aluno.id))
    db.add_all(economia.elenco_inicial(rng, aluno.clube_id, FORCA_INICIAL))
    universo.departamentos = dict.fromkeys(economia.DEPARTAMENTOS, 1)
    universo.caixa = 0
    economia.lancar(db, universo, "inicial", economia.CAIXA_INICIAL, "Caixa inicial do clube")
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
    """(XP obtido, XP máximo) das missões, em números inteiros. Relatório pendente conta zero; o máximo o inclui."""
    if not rodada_ids:
        return 0.0, 0.0
    obtido, maximo = db.execute(
        select(func.coalesce(func.sum(regras_xp.OBTIDO_SQL), 0), func.coalesce(func.sum(Tarefa.xp_maximo), 0))
        .join(Pacote, Tarefa.pacote_id == Pacote.id)
        .where(Pacote.aluno_id == aluno.id, Pacote.rodada_id.in_(rodada_ids))
    ).one()
    numeros = dict(db.execute(select(Rodada.id, Rodada.numero).where(Rodada.id.in_(rodada_ids))).all())
    maximo += sum(missoes_carreira.xp_do_relatorio_maximo(n) for n in numeros.values() if n != missoes_carreira.FESTA)
    for rodada_id, nota in db.execute(
        select(Relatorio.rodada_id, Relatorio.nota).where(
            Relatorio.aluno_id == aluno.id, Relatorio.rodada_id.in_(rodada_ids)
        )
    ):
        obtido += regras_xp.do_relatorio(nota, numeros[rodada_id])
    return float(obtido), float(maximo)


# ------------------------------------------------------------ entregas
def missao_completa(pacote: Pacote) -> bool:
    return bool(pacote.tarefas) and all(t.tentativas > 0 for t in pacote.tarefas)


def registrar_entrega(db: Session, aluno: Aluno, pacote: Pacote) -> bool:
    """Chamado depois de cada envio de tarefa. Devolve True se a missão acabou de entrar na fila."""
    universo = buscar(db, aluno, travar=True)
    if universo is None:
        return False
    entrou = missao_completa(pacote) and _enfileirar(db, universo, db.get(Rodada, pacote.rodada_id))
    processar(db, universo)  # também acerta o dinheiro da qualidade, se o XP subiu
    return entrou


def _enfileirar(db: Session, universo: Universo, rodada: Rodada) -> bool:
    missoes = db.scalars(select(MissaoCarreira).where(MissaoCarreira.universo_id == universo.id)).all()
    if any(m.rodada_id == rodada.id for m in missoes) or len(missoes) >= MISSOES:
        return False
    missao = MissaoCarreira(
        universo_id=universo.id,
        rodada_id=rodada.id,
        ordem=len(missoes) + 1,
        atrasada=rodada.status is not StatusRodada.ABERTA,
    )
    db.add(missao)
    db.flush()
    db.refresh(missao)  # entregue_em vem do banco
    economia.pagar_entrega(db, universo, missao)
    scouting.pagar_constancia(db, universo, missao)
    return True


def festa(db: Session, universo: Universo, cor: str, lema: str) -> None:
    """Missão 15: escolher a cor do uniforme comemorativo e o lema da torcida é a entrega."""
    rodada = db.scalar(
        select(Rodada).where(Rodada.liga_id == universo.liga_id, Rodada.numero == missoes_carreira.FESTA)
    )
    if rodada is None:
        raise ErroApi("missao_nao_liberada")
    universo.festa = {"cor": cor, "lema": lema}
    _enfileirar(db, universo, rodada)
    processar(db, universo)


def missoes_do_aluno(db: Session, aluno: Aluno) -> list[dict]:
    universo = buscar(db, aluno)
    entregues = {}
    if universo:
        consulta = select(MissaoCarreira).where(MissaoCarreira.universo_id == universo.id)
        entregues = {m.rodada_id: m for m in db.scalars(consulta)}
    pacotes = {p.rodada_id: p for p in db.scalars(select(Pacote).where(Pacote.aluno_id == aluno.id))}
    relatorios = {r.rodada_id: r for r in db.scalars(select(Relatorio).where(Relatorio.aluno_id == aluno.id))}
    saida = []
    for rodada in missoes_carreira.liberadas(db, aluno.clube.liga_id):
        info = missoes_carreira.da_rodada(rodada)
        pacote, relatorio, missao = pacotes.get(rodada.id), relatorios.get(rodada.id), entregues.get(rodada.id)
        obtido, maximo = xp_das_missoes(db, aluno, [rodada.id]) if pacote else (0.0, 0.0)
        saida.append(
            {
                "numero": rodada.numero,
                "modulo": rodada.modulo,
                "notebook": info.notebook,
                "xp": rodada.valor_xp,
                "prazo_aberto": rodada.status is StatusRodada.ABERTA,
                "entregue": missao is not None,
                "atrasada": bool(missao and missao.atrasada),
                "tarefas_enviadas": sum(t.tentativas > 0 for t in pacote.tarefas) if pacote else 0,
                "tarefas": len(pacote.tarefas) if pacote else None,
                "xp_obtido": round(obtido, 1),
                "xp_maximo": round(maximo, 1) if pacote else None,
                "relatorio": None if relatorio is None else ("corrigido" if relatorio.nota is not None else "enviado"),
            }
        )
    return saida


def homologada(liga: Liga) -> bool:
    return bool((liga.configuracoes or {}).get("homologada_em"))


def processar_liga(db: Session, liga: Liga) -> None:
    """Depois de algo que vale para a turma toda (fechar uma missão, homologar)."""
    for universo in db.scalars(select(Universo).where(Universo.liga_id == liga.id).with_for_update()):
        processar(db, universo)


def homologar(db: Session, liga: Liga) -> None:
    """Fecha o semestre: relatórios sem correção passam a contar zero, as rodadas finais são jogadas e a Supercopa é
    sorteada. Depois disso nada mais muda a nota. Pedir de novo não faz nada."""
    from app.carreira import supercopa

    if homologada(liga):
        return
    liga.configuracoes = {**(liga.configuracoes or {}), "homologada_em": agora().isoformat()}
    db.flush()
    processar_liga(db, liga)
    supercopa.gerar(db, liga)


def exigir_semestre_aberto(liga: Liga) -> None:
    if homologada(liga):
        raise ErroApi("semestre_homologado")


def situacao(db: Session, universo: Universo) -> str:
    """'pronta' (nada esperando), 'aguardando_relatorio', 'aguardando_correcao' ou 'aguardando_homologacao'."""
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
    """Por que a rodada desta missão ainda não pode acontecer (None: pode).

    A rodada usa o XP da missão completo: tarefas mais o relatório corrigido. Então ela espera o relatório: que o
    aluno envie e o professor corrija. Relatório que não veio até o fim do prazo conta zero e libera a rodada. A última
    missão (a festa) espera a homologação. Depois da homologação, nada mais espera."""
    if homologada(db.get(Liga, universo.liga_id)):
        return None
    if missao.ordem == MISSOES:
        return "aguardando_homologacao"
    rodada = (missao.ordem - 1) % RODADAS_POR_FASE
    inicio = missao.ordem - rodada if rodada == RODADAS_POR_FASE - 1 else missao.ordem  # a última confere a fase
    for rodada_id in _missoes_ate(db, universo, missao.ordem, inicio):
        if (espera := _espera_do_relatorio(db, universo.aluno, rodada_id)) is not None:
            return espera
    return None


def _espera_do_relatorio(db: Session, aluno: Aluno, rodada_id: int) -> str | None:
    if (
        db.scalar(select(Rodada.modulo).where(Rodada.id == rodada_id))
        == missoes_carreira.MISSOES[missoes_carreira.FESTA - 1].modulo
    ):
        return None  # a festa não tem relatório
    nota = db.execute(
        select(Relatorio.id, Relatorio.nota).where(Relatorio.aluno_id == aluno.id, Relatorio.rodada_id == rodada_id)
    ).first()
    if nota is None:
        aberta = db.scalar(select(Rodada.status).where(Rodada.id == rodada_id)) is StatusRodada.ABERTA
        return "aguardando_relatorio" if aberta else None
    return "aguardando_correcao" if nota.nota is None else None


def processar(db: Session, universo: Universo) -> int:
    """Acerta o dinheiro da qualidade e joga as rodadas da fila que podem ser jogadas. Devolve quantas jogou."""
    economia.acertar_qualidade(db, universo, lambda rodada_id: xp_das_missoes(db, universo.aluno, [rodada_id]))
    jogadas = 0
    while (missao := _proxima(db, universo)) is not None and _espera(db, universo, missao) is None:
        _jogar(db, universo, missao)
        jogadas += 1
    return jogadas


# ------------------------------------------------------------ rodada
def time_do_aluno(db: Session, aluno: Aluno) -> elenco.Time:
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
            fora_por=r.fora_por,
        )
        for r in registros
    ]
    return elenco.Time(id=0, jogadores=jogadores_, estilo="posse", faixa_fragil=0)


def time_do_jogo(clube: ClubeCarreira) -> elenco.Time:
    """Elenco de um clube do jogo, gerado da semente (sempre o mesmo, com os mesmos ids)."""
    primeiro = ID_BOTS + 100 * clube.id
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
    times = [time_do_aluno(db, aluno)] + [time_do_jogo(clubes[i]) for i in fase.clubes]
    bonus = economia.BONUS_ANALISE[economia.nivel(universo, "analise")]
    minha = forca.forca_time(times[0].jogadores) + bonus
    reforco = max(0.0, minha - BOTS_ATRAS - FORCA_BOTS[fase.divisao])
    forcas = [minha] + [clubes[i].forca + reforco for i in fase.clubes]

    rng = gerador(derivar(liga.segredo, "carreira", "rodada", universo.id, fase.numero, rodada))
    jogos, tabela = rodadas.gerar_rodada(rng, _tabela(fase.tabela), rodada, forcas, alvo)
    meus = {j.id: j for j in times[0].jogadores}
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
            # Lesões: valem para os próximos jogos; o departamento médico encurta as novas
            for jogador_id, fora_por in partida.fora_por.items():
                if jogador_id in meus:
                    antes = meus[jogador_id].fora_por
                    nova = fora_por > max(0, antes - 1)
                    meus[jogador_id].fora_por = economia.reduzir_lesao(universo, fora_por) if nova else fora_por
        fase.jogos.append(registro)

    elenco_db = list(db.scalars(select(Jogador).where(Jogador.clube_id == aluno.clube_id)))
    for r in elenco_db:
        if r.id in meus:
            r.fora_por = meus[r.id].fora_por
    texto = f"missão {missao.ordem}, fase {fase.numero}"
    economia.custos_da_rodada(db, universo, elenco_db, texto)
    economia.evoluir(
        gerador(derivar(liga.segredo, "carreira", "evolucao", universo.id, missao.ordem)), universo, elenco_db
    )

    fase.tabela = _tabela_json(tabela)
    fase.rodadas_jogadas = rodada + 1
    missao.jogada_em = agora()
    if rodada == RODADAS_POR_FASE - 1:
        _encerrar_fase(universo, fase, tabela)
        if len(universo.fases) > fase.numero:  # começou uma fase nova: revelações da base
            rng_base = gerador(derivar(liga.segredo, "carreira", "base", universo.id, fase.numero))
            db.add_all(economia.jovens_da_base(rng_base, universo, elenco_db))
    db.flush()


def _encerrar_fase(universo: Universo, fase: FaseCarreira, tabela: rodadas.Tabela) -> None:
    fase.posicao_final = tabela.posicao()
    nivel = DIVISOES.index(fase.divisao)
    fase.subiu = faixas.sobe(fase.posicao_final) and nivel < len(DIVISOES) - 1
    if fase.numero * RODADAS_POR_FASE < MISSOES:
        _nova_fase(universo, fase.numero + 1, DIVISOES[nivel + 1] if fase.subiu else fase.divisao)


# ------------------------------------------------------------ leitura
def _clubes_da_fase(universo: Universo, fase: FaseCarreira) -> list[dict]:
    """No formato de ClubeSaida. Os clubes do jogo levam id negativo, para não colidir com os da liga."""
    meu = universo.aluno.clube
    clubes = {c.id: c for c in universo.clubes}
    lista = [{"id": meu.id, "nome": meu.nome, "cor_primaria": meu.cor_primaria,
              "cor_secundaria": meu.cor_secundaria, "escudo": meu.escudo, "bot": False}]  # fmt: skip
    for i in fase.clubes:
        c = clubes[i]
        lista.append({"id": -c.id, "nome": c.nome, "cor_primaria": c.cor_primaria,
                      "cor_secundaria": c.cor_secundaria, "escudo": c.escudo, "bot": True})  # fmt: skip
    return lista


def _classificacao(fase: FaseCarreira, clubes: list[dict]) -> list[dict]:
    tabela = _tabela(fase.tabela)
    linhas = [
        {"clube": clubes[c], "pontos": int(tabela.pontos[c]), "jogos": 0, "vitorias": 0, "empates": 0,
         "derrotas": 0, "gols_pro": 0, "gols_contra": 0, "ultimos": []}
        for c in range(rodadas.CLUBES)
    ]  # fmt: skip
    for j in sorted(fase.jogos, key=lambda j: j.jornada):
        for c, pro, contra in (
            (j.mandante, j.gols_mandante, j.gols_visitante),
            (j.visitante, j.gols_visitante, j.gols_mandante),
        ):
            linha = linhas[c]
            resultado = "V" if pro > contra else "E" if pro == contra else "D"
            linha["jogos"] += 1
            linha[{"V": "vitorias", "E": "empates", "D": "derrotas"}[resultado]] += 1
            linha["gols_pro"] += pro
            linha["gols_contra"] += contra
            linha["ultimos"] = [*linha["ultimos"], resultado][-5:]
    saida = []
    for posicao, c in enumerate(tabela.ordem(), start=1):
        linha = linhas[c]
        saida.append({**linha, "posicao": posicao, "saldo": linha["gols_pro"] - linha["gols_contra"]})
    return saida


def resumo(db: Session, universo: Universo) -> dict:
    """O que o painel do aluno mostra."""
    aluno = universo.aluno
    fase = universo.fases[-1]
    clubes = _clubes_da_fase(universo, fase)
    entregues = _missoes_ate(db, universo, MISSOES)
    obtido, maximo = xp_das_missoes(db, aluno, entregues)
    aproveitamento = faixas.aproveitamento(obtido, maximo)
    jogos = [
        {
            "id": j.id,
            "rodada": j.rodada + 1,
            "jornada": j.jornada,
            "mandante_id": clubes[j.mandante]["id"],
            "visitante_id": clubes[j.visitante]["id"],
            "gols_mandante": j.gols_mandante,
            "gols_visitante": j.gols_visitante,
            "do_aluno": 0 in (j.mandante, j.visitante),
        }
        for j in sorted(fase.jogos, key=lambda j: (j.jornada, j.id))
    ]
    return {
        "estado": universo.estado,
        "nome_estado": ESTADOS[universo.estado],
        "divisao": fase.divisao,
        "fase": fase.numero,
        "rodadas_jogadas": fase.rodadas_jogadas,
        "rodadas_por_fase": RODADAS_POR_FASE,
        "missoes_entregues": len(entregues),
        "missoes": MISSOES,
        "aproveitamento": round(aproveitamento, 1),
        "posicao_pelo_xp": faixas.posicao(aproveitamento),
        "situacao": situacao(db, universo),
        "caixa": universo.caixa,
        "festa": universo.festa,
        "festa_liberada": db.scalar(
            select(func.count(Rodada.id)).where(
                Rodada.liga_id == universo.liga_id, Rodada.numero == missoes_carreira.FESTA
            )
        )
        > 0,
        "clubes": clubes,
        "tabela": _classificacao(fase, clubes),
        "jogos": jogos,
        "fases": [
            {"numero": f.numero, "divisao": f.divisao, "posicao_final": f.posicao_final, "subiu": f.subiu}
            for f in universo.fases
        ],
    }


def jogo(db: Session, universo: Universo, jogo_id: int) -> dict:
    """Um jogo do aluno, com lances e números, no formato de PartidaSaida."""
    registro = db.get(JogoCarreira, jogo_id)
    fase = next((f for f in universo.fases if registro and f.id == registro.fase_id), None)
    if fase is None or registro.eventos is None:
        raise ErroApi("nao_encontrado")
    clubes = _clubes_da_fase(universo, fase)
    rivais = {c.id: c for c in universo.clubes}
    nomes = dict(db.execute(select(Jogador.id, Jogador.nome).where(Jogador.clube_id == universo.aluno.clube_id)).all())
    for lado in (registro.mandante, registro.visitante):
        if lado:
            for j in time_do_jogo(rivais[fase.clubes[lado - 1]]).jogadores:
                nomes[j.id] = j.nome
    return {
        "id": registro.id,
        "jornada": registro.jornada,
        "gols_mandante": registro.gols_mandante,
        "gols_visitante": registro.gols_visitante,
        "mandante": clubes[registro.mandante],
        "visitante": clubes[registro.visitante],
        "estatisticas": registro.estatisticas,
        "eventos": registro.eventos,
        "jogadores": nomes,
    }

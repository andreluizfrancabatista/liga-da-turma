"""Temporada passada, rodadas, partidas e classificação. As funções não fazem commit.

Quem chama precisa ter carregado a liga com trava (ligas.carregar(..., travar=True)) para alterar.
"""

from collections import Counter, defaultdict

from sqlalchemy import delete, func, insert, or_, select
from sqlalchemy.orm import Session, undefer

from app.erros import ErroApi
from app.esquemas import ConfiguracoesLiga
from app.modelos import Aluno, Clube, Decisao, Jogador, Liga, Partida, Rodada, StatusLiga, StatusRodada
from app.modulos import MODULOS, disponivel
from app.modulos.base import Contexto
from app.seguranca import agora
from app.simulacao import calendario, elenco, forca, motor
from app.simulacao.sementes import derivar, gerador

PASSADA, ATUAL = 0, 1
# Igual para ligas de qualquer tamanho: todo clube tem o mesmo volume de dados desde a primeira aula
JORNADAS_TEMPORADA_PASSADA = 30
PONTOS = {"V": 3, "E": 1, "D": 0}


# ------------------------------------------------------------ preparação e limpeza
def preparar(db: Session, liga: Liga) -> None:
    """Sorteia o calendário, cria os elencos e simula a temporada passada."""
    db.flush()  # bots recém-criados ainda não têm id
    rng = gerador(derivar(liga.segredo, "preparacao"))
    # No modo carreira, quem escolheu o estado antes do início já recebeu o elenco do estadual
    com_elenco = set(db.scalars(select(Jogador.clube_id).where(Jogador.clube_id.in_([c.id for c in liga.clubes]))))
    for posicao, clube in zip(rng.permutation(len(liga.clubes)), liga.clubes, strict=True):
        clube.ordem = int(posicao)
        clube.perfil_oculto = elenco.gerar_perfil(rng)
        jogadores_do_clube = elenco.gerar_jogadores(rng)  # sorteia sempre, para os outros clubes não mudarem
        if clube.id in com_elenco:
            continue
        for j in jogadores_do_clube:
            db.add(
                Jogador(
                    clube_id=clube.id,
                    numero=j.numero,
                    nome=j.nome,
                    posicao=j.posicao,
                    idade=j.idade,
                    altura_cm=j.altura_cm,
                    peso_kg=j.peso_kg,
                    pe=j.pe,
                    atributos=j.atributos,
                    propensao_oculta=j.propensao,
                    carga=0.0,
                    fora_por=0,
                )  # fmt: skip
            )
    db.flush()
    times, registros = _montar_times(db, liga)
    linhas = []
    for jornada in range(1, JORNADAS_TEMPORADA_PASSADA + 1):
        # Cada clube viveu fases melhores e piores, na mesma faixa de efeito das decisões do jogo
        for time in times.values():
            time.forca = float(rng.uniform(-1, 1)) * forca.EFEITO_DECISAO / 2
        linhas += _simular_jornada(liga, times, PASSADA, jornada, rodada_id=None)
    db.execute(insert(Partida), linhas)
    # A liga começa com todos descansados
    for registro in registros.values():
        registro.carga, registro.fora_por = 0.0, 0


def apagar(db: Session, liga: Liga) -> None:
    db.execute(delete(Partida).where(Partida.liga_id == liga.id))
    db.execute(delete(Rodada).where(Rodada.liga_id == liga.id))
    db.execute(delete(Jogador).where(Jogador.clube_id.in_([c.id for c in liga.clubes])))
    for clube in liga.clubes:
        clube.ordem, clube.perfil_oculto = None, {}


# ------------------------------------------------------------ simulação
def _montar_times(
    db: Session, liga: Liga, so: set[int] | None = None
) -> tuple[dict[int, elenco.Time], dict[int, Jogador]]:
    times = {
        c.id: elenco.Time(id=c.id, jogadores=[], **c.perfil_oculto) for c in liga.clubes if so is None or c.id in so
    }
    registros = {}
    for r in db.scalars(select(Jogador).where(Jogador.clube_id.in_(times)).order_by(Jogador.id)):
        registros[r.id] = r
        times[r.clube_id].jogadores.append(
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
                carga=r.carga,
                fora_por=r.fora_por,
            )  # fmt: skip
        )
    return times, registros


def confrontos(liga: Liga, jornada: int) -> list[tuple[Clube, Clube]]:
    por_ordem = sorted(liga.clubes, key=lambda c: c.ordem)
    return [(por_ordem[a], por_ordem[b]) for a, b in calendario.confrontos(len(por_ordem), jornada)]


def _simular_jornada(liga: Liga, times: dict, temporada: int, jornada: int, rodada_id: int | None) -> list[dict]:
    """Simula todas as partidas e atualiza carga e lesões nos times recebidos."""
    linhas = []
    for mandante, visitante in confrontos(liga, jornada):
        casa, fora = times[mandante.id], times[visitante.id]
        semente = derivar(liga.segredo, "partida", temporada, jornada, mandante.ordem, visitante.ordem)
        partida = motor.simular(semente, casa, fora)
        for time in (casa, fora):
            for j in time.jogadores:
                j.carga, j.fora_por = partida.carga[j.id], partida.fora_por[j.id]
        linhas.append(
            {
                "liga_id": liga.id,
                "rodada_id": rodada_id,
                "temporada": temporada,
                "jornada": jornada,
                "mandante_id": mandante.id,
                "visitante_id": visitante.id,
                "gols_mandante": partida.gols[0],
                "gols_visitante": partida.gols[1],
                "semente": semente,
                "versao_motor": motor.VERSAO,
                "forcas": {"mandante": round(casa.forca, 4), "visitante": round(fora.forca, 4)},
                "estatisticas": partida.estatisticas,
                "eventos": partida.eventos,
            }
        )
    return linhas


def _qualidades(db: Session, rodada: Rodada, liga: Liga) -> dict[int, float]:
    """Qualidade da decisão de cada clube. Quem não decidiu, e os bots, jogam com a decisão neutra (0)."""
    consulta = select(Aluno.clube_id, Decisao.qualidade).join(Aluno).where(Decisao.rodada_id == rodada.id)
    return {clube.id: 0.0 for clube in liga.clubes} | dict(db.execute(consulta).all())


def contexto_para_modulo(db: Session, liga: Liga, clube: Clube, rng) -> Contexto:
    """O que os geradores de tarefas enxergam: elenco e partidas do clube e do próximo adversário."""
    [(_, _, adversario)] = proximos_jogos(liga, clube, jornadas_disputadas(db, liga) + 1, 1)
    times, _ = _montar_times(db, liga, {clube.id, adversario.id})
    consulta = (
        select(Partida)
        .where(or_(*[c.in_([clube.id, adversario.id]) for c in (Partida.mandante_id, Partida.visitante_id)]))
        .order_by(Partida.temporada, Partida.jornada, Partida.id)
        .options(undefer(Partida.estatisticas), undefer(Partida.eventos))
    )
    campos = ("temporada", "jornada", "mandante_id", "visitante_id", "estatisticas", "eventos")
    todas = [{c: getattr(p, c) for c in campos} for p in db.scalars(consulta)]

    def de(clube_id: int) -> list[dict]:
        return [p for p in todas if clube_id in (p["mandante_id"], p["visitante_id"])]

    return Contexto(
        rng=rng,
        clube_id=clube.id,
        adversario_id=adversario.id,
        jogadores=times[clube.id].jogadores,
        partidas=de(clube.id),
        partidas_adversario=de(adversario.id),
        nomes={j.id: j.nome for time in times.values() for j in time.jogadores},
        estilo_adversario=times[adversario.id].estilo,
        atletas=_base_de_jogadores(liga),
    )


def _base_de_jogadores(liga):
    """As missões usam a base de jogadores do mercado, a mesma do modo carreira."""
    from app.carreira import mercado

    return mercado.base(liga)


# ------------------------------------------------------------ rodadas
def rodada_em_andamento(db: Session, liga: Liga) -> Rodada | None:
    return db.scalar(select(Rodada).where(Rodada.liga_id == liga.id, Rodada.status != StatusRodada.PUBLICADA))


def rodadas(db: Session, liga: Liga) -> list[Rodada]:
    return list(db.scalars(select(Rodada).where(Rodada.liga_id == liga.id).order_by(Rodada.numero.desc())))


def jornadas_disputadas(db: Session, liga: Liga, *, so_publicadas: bool = False) -> int:
    consulta = select(func.coalesce(func.sum(Rodada.jornadas), 0)).where(
        Rodada.liga_id == liga.id, Rodada.status != StatusRodada.ABERTA
    )
    if so_publicadas:
        consulta = consulta.where(Rodada.status == StatusRodada.PUBLICADA)
    return db.scalar(consulta)


def _exigir_em_andamento(db: Session, liga: Liga, status: StatusRodada) -> Rodada:
    rodada = rodada_em_andamento(db, liga)
    if rodada is None or rodada.status is not status:
        raise ErroApi("sem_rodada")
    return rodada


def abrir_rodada(db: Session, liga: Liga, modulo: str, com_sujeira: bool, jornadas: int) -> Rodada:
    if liga.status is not StatusLiga.ATIVA:
        raise ErroApi("status_nao_permite")
    if modulo not in MODULOS:
        raise ErroApi("dados_invalidos", campos=["modulo"])
    if not disponivel(modulo):
        raise ErroApi("modulo_indisponivel")
    if rodada_em_andamento(db, liga):
        raise ErroApi("rodada_pendente")
    ultima = db.scalar(select(func.max(Rodada.numero)).where(Rodada.liga_id == liga.id)) or 0
    valor = ConfiguracoesLiga(
        **{k: v for k, v in liga.configuracoes.items() if k in ConfiguracoesLiga.model_fields}
    ).xp[modulo]
    rodada = Rodada(
        liga_id=liga.id, numero=ultima + 1, modulo=modulo, com_sujeira=com_sujeira, jornadas=jornadas, valor_xp=valor
    )
    db.add(rodada)
    db.flush()
    return rodada


def cancelar_rodada(db: Session, liga: Liga) -> None:
    """Desfaz uma abertura por engano. Depois de simulada, a rodada não pode mais ser cancelada."""
    db.delete(_exigir_em_andamento(db, liga, StatusRodada.ABERTA))


def fechar_rodada(db: Session, liga: Liga, jornadas: int | None = None) -> Rodada:
    """Simula as partidas. Os resultados ficam ocultos para a turma até publicar_rodada."""
    rodada = _exigir_em_andamento(db, liga, StatusRodada.ABERTA)
    primeira = jornadas_disputadas(db, liga) + 1
    rodada.jornadas = jornadas or rodada.jornadas
    qualidades = _qualidades(db, rodada, liga)
    pontos = _pontos_por_clube(db, liga)
    times, registros = _montar_times(db, liga)
    for jornada in range(primeira, primeira + rodada.jornadas):
        for clube_id, time in times.items():
            time.forca = forca.forca(qualidades[clube_id], pontos[clube_id])
        linhas = _simular_jornada(liga, times, ATUAL, jornada, rodada.id)
        db.execute(insert(Partida), linhas)
        for linha in linhas:
            casa, fora = _resultados(linha["gols_mandante"], linha["gols_visitante"])
            pontos[linha["mandante_id"]].append(PONTOS[casa])
            pontos[linha["visitante_id"]].append(PONTOS[fora])
    for time in times.values():
        for j in time.jogadores:
            registros[j.id].carga, registros[j.id].fora_por = j.carga, j.fora_por
    rodada.status, rodada.fechada_em = StatusRodada.FECHADA, agora()
    return rodada


def publicar_rodada(db: Session, liga: Liga) -> Rodada:
    rodada = _exigir_em_andamento(db, liga, StatusRodada.FECHADA)
    rodada.status, rodada.publicada_em = StatusRodada.PUBLICADA, agora()
    return rodada


def vezes_por_modulo(db: Session, liga: Liga) -> Counter:
    consulta = select(Rodada.modulo, func.count()).where(Rodada.liga_id == liga.id).group_by(Rodada.modulo)
    return Counter(dict(db.execute(consulta).all()))


# ------------------------------------------------------------ consultas
def _resultados(gols_casa: int, gols_fora: int) -> tuple[str, str]:
    return ("V", "D") if gols_casa > gols_fora else ("D", "V") if gols_casa < gols_fora else ("E", "E")


def partidas(db: Session, liga: Liga, *, so_publicadas: bool) -> list[tuple[Partida, Rodada]]:
    consulta = (
        select(Partida, Rodada)
        .join(Rodada, Partida.rodada_id == Rodada.id)
        .where(Partida.liga_id == liga.id, Partida.temporada == ATUAL)
        .order_by(Partida.jornada, Partida.id)
    )
    if so_publicadas:
        consulta = consulta.where(Rodada.status == StatusRodada.PUBLICADA)
    return [tuple(linha) for linha in db.execute(consulta)]


def _pontos_por_clube(db: Session, liga: Liga) -> dict[int, list[int]]:
    pontos = defaultdict(list)
    for p, _ in partidas(db, liga, so_publicadas=False):
        casa, fora = _resultados(p.gols_mandante, p.gols_visitante)
        pontos[p.mandante_id].append(PONTOS[casa])
        pontos[p.visitante_id].append(PONTOS[fora])
    return pontos


def classificacao(liga: Liga, lista: list[Partida]) -> list[dict]:
    """Desempate: vitórias, saldo, gols marcados e, por fim, ordem alfabética."""
    linhas = {
        c.id: {"clube": c, "pontos": 0, "jogos": 0, "vitorias": 0, "empates": 0, "derrotas": 0,
               "gols_pro": 0, "gols_contra": 0, "ultimos": []}
        for c in liga.clubes
    }  # fmt: skip
    nomes = {"V": "vitorias", "E": "empates", "D": "derrotas"}
    for p in lista:
        casa, fora = _resultados(p.gols_mandante, p.gols_visitante)
        for clube_id, resultado, pro, contra in (
            (p.mandante_id, casa, p.gols_mandante, p.gols_visitante),
            (p.visitante_id, fora, p.gols_visitante, p.gols_mandante),
        ):
            linha = linhas[clube_id]
            linha["jogos"] += 1
            linha["pontos"] += PONTOS[resultado]
            linha[nomes[resultado]] += 1
            linha["gols_pro"] += pro
            linha["gols_contra"] += contra
            linha["ultimos"] = [*linha["ultimos"], resultado][-5:]
    for linha in linhas.values():
        linha["saldo"] = linha["gols_pro"] - linha["gols_contra"]
    ordem = sorted(
        linhas.values(),
        key=lambda i: (-i["pontos"], -i["vitorias"], -i["saldo"], -i["gols_pro"], i["clube"].nome_chave),
    )
    return [{"posicao": n, **linha} for n, linha in enumerate(ordem, 1)]


def proximos_jogos(liga: Liga, clube: Clube, a_partir: int, quantidade: int) -> list[tuple[int, bool, Clube]]:
    """(jornada, joga em casa, adversário). Só existe calendário depois que a liga começa."""
    if clube.ordem is None:
        return []
    jogos = []
    for jornada in range(a_partir, a_partir + quantidade):
        casa, fora = next(par for par in confrontos(liga, jornada) if clube in par)
        jogos.append((jornada, casa is clube, fora if casa is clube else casa))
    return jogos


def buscar_partida(db: Session, liga: Liga, partida_id: int, *, so_publicadas: bool) -> Partida:
    consulta = (
        select(Partida)
        .join(Rodada, Partida.rodada_id == Rodada.id)
        .where(Partida.id == partida_id, Partida.liga_id == liga.id)
        .options(undefer(Partida.estatisticas), undefer(Partida.eventos))
    )
    if so_publicadas:
        consulta = consulta.where(Rodada.status == StatusRodada.PUBLICADA)
    partida = db.scalar(consulta)
    if partida is None:
        raise ErroApi("nao_encontrado")
    return partida


def rodada_do_telao(db: Session, liga: Liga) -> Rodada | None:
    """A rodada fechada que espera publicação ou, se não houver, a última publicada (para rever)."""
    consulta = (
        select(Rodada)
        .where(Rodada.liga_id == liga.id, Rodada.status.in_([StatusRodada.FECHADA, StatusRodada.PUBLICADA]))
        .order_by(Rodada.numero.desc())
    )
    return db.scalars(consulta).first()


def partidas_da_rodada(db: Session, rodada: Rodada) -> list[Partida]:
    consulta = (
        select(Partida)
        .where(Partida.rodada_id == rodada.id, Partida.temporada == ATUAL)
        .options(undefer(Partida.estatisticas), undefer(Partida.eventos))
        .order_by(Partida.jornada, Partida.id)
    )
    return list(db.scalars(consulta))


def elenco_com_numeros(db: Session, clube: Clube, *, so_publicadas: bool) -> list[dict]:
    """Jogadores do clube com os números somados nas partidas da liga que quem consulta já pode ver."""
    consulta = (
        select(Partida)
        .join(Rodada, Partida.rodada_id == Rodada.id)
        .where(or_(Partida.mandante_id == clube.id, Partida.visitante_id == clube.id), Partida.temporada == ATUAL)
        .options(undefer(Partida.estatisticas))
    )
    if so_publicadas:
        consulta = consulta.where(Rodada.status == StatusRodada.PUBLICADA)
    somas: dict[int, Counter] = defaultdict(Counter)
    for p in db.scalars(consulta):
        for linha in p.estatisticas["mandante" if p.mandante_id == clube.id else "visitante"]["jogadores"]:
            somas[linha["jogador_id"]].update(
                {"jogos": 1, "gols": linha["gols"], "assistencias": linha["assistencias"], "notas": linha["nota"]}
            )
    # Uma rodada fechada e não publicada já mudou as lesões: mostrar o campo entregaria parte do resultado
    ocultar = so_publicadas and db.scalar(
        select(Rodada.id).where(Rodada.liga_id == clube.liga_id, Rodada.status == StatusRodada.FECHADA)
    )
    ordem = list(elenco.COMPOSICAO)
    registros = db.scalars(select(Jogador).where(Jogador.clube_id == clube.id))
    saida = []
    for j in sorted(registros, key=lambda j: (ordem.index(j.posicao), j.numero)):
        s = somas[j.id]
        saida.append(
            {
                "jogador": j,
                "fora_por": 0 if ocultar else j.fora_por,
                "jogos": s["jogos"],
                "gols": s["gols"],
                "assistencias": s["assistencias"],
                "nota_media": round(s["notas"] / s["jogos"], 1) if s["jogos"] else None,
            }
        )
    return saida

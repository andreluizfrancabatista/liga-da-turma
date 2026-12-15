from sqlalchemy import select
from sqlalchemy.orm import Session

from app import esquemas as s
from app import modulos
from app.modelos import Aluno, Clube, Jogador, Liga, Partida, Rodada, StatusLiga, StatusRodada
from app.servicos import campeonato, ligas


def clube(c: Clube) -> s.ClubeSaida:
    return s.ClubeSaida(
        id=c.id, nome=c.nome, cor_primaria=c.cor_primaria, cor_secundaria=c.cor_secundaria, bot=c.aluno is None
    )


def _resumo(liga: Liga) -> dict:
    return {
        "id": liga.id,
        "nome": liga.nome,
        "codigo": liga.codigo,
        "status": liga.status,
        "criada_em": liga.criada_em,
        "total_clubes": len(liga.clubes),
        "total_alunos": len(ligas.alunos(liga)),
    }


def liga_resumo(liga: Liga) -> s.LigaResumo:
    return s.LigaResumo(**_resumo(liga))


def liga_detalhe(liga: Liga) -> s.LigaDetalhe:
    return s.LigaDetalhe(
        **_resumo(liga),
        configuracoes=s.ConfiguracoesLiga(**liga.configuracoes),
        alunos=[
            s.AlunoNoPainel(
                id=a.id, nome=a.nome, clube=clube(a.clube), entrou_em=a.entrou_em, ultimo_acesso_em=a.ultimo_acesso_em
            )
            for a in sorted(ligas.alunos(liga), key=lambda a: a.nome.casefold())
        ],
        bots=[clube(c) for c in ligas.bots(liga)],
    )


def estado_aluno(aluno: Aluno) -> s.EstadoAluno:
    liga = aluno.clube.liga
    return s.EstadoAluno(
        nome=aluno.nome,
        clube=clube(aluno.clube),
        liga=s.LigaDoAluno(nome=liga.nome, codigo=liga.codigo, status=liga.status),
        clubes=sorted((clube(c) for c in liga.clubes), key=lambda c: c.nome.casefold()),
    )


# ------------------------------------------------------------ campeonato
def rodada(r: Rodada) -> s.RodadaSaida:
    return s.RodadaSaida(**{campo: getattr(r, campo) for campo in s.RodadaSaida.model_fields})


def painel_rodadas(db: Session, liga: Liga) -> s.PainelRodadas:
    todas = campeonato.rodadas(db, liga)
    vezes = campeonato.vezes_por_modulo(db, liga)
    proximo = modulos.sugerido(vezes)
    return s.PainelRodadas(
        em_andamento=next((rodada(r) for r in todas if r.status != StatusRodada.PUBLICADA), None),
        historico=[rodada(r) for r in todas if r.status == StatusRodada.PUBLICADA],
        modulos=[s.ModuloNaLiga(id=m, vezes=vezes[m], sugerido=m == proximo) for m in modulos.MODULOS],
    )


def _placar(p: Partida) -> dict:
    return {campo: getattr(p, campo) for campo in s.PlacarSaida.model_fields}


def tabela_e_jornadas(db: Session, liga: Liga, *, so_publicadas: bool) -> s.CampeonatoSaida:
    lista = campeonato.partidas(db, liga, so_publicadas=so_publicadas)
    jornadas: dict[int, s.JornadaSaida] = {}
    for p, r in lista:
        jornada = jornadas.setdefault(
            p.jornada,
            s.JornadaSaida(
                numero=p.jornada, rodada=r.numero, publicada=r.status == StatusRodada.PUBLICADA, partidas=[]
            ),
        )
        jornada.partidas.append(s.PlacarSaida(**_placar(p)))
    linhas = campeonato.classificacao(liga, [p for p, _ in lista])
    return s.CampeonatoSaida(
        tabela=[s.LinhaTabela(**linha | {"clube": clube(linha["clube"])}) for linha in linhas],
        jornadas=list(jornadas.values()),
    )


def partida(db: Session, liga: Liga, p: Partida) -> s.PartidaSaida:
    clubes = {c.id: c for c in liga.clubes}
    nomes = db.execute(select(Jogador.id, Jogador.nome).where(Jogador.clube_id.in_([p.mandante_id, p.visitante_id])))
    return s.PartidaSaida(
        **_placar(p),
        jornada=p.jornada,
        mandante=clube(clubes[p.mandante_id]),
        visitante=clube(clubes[p.visitante_id]),
        estatisticas=p.estatisticas,
        eventos=p.eventos,
        jogadores=dict(nomes.all()),
    )


def elenco(linhas: list[dict]) -> list[s.JogadorSaida]:
    cadastro = ("id", "numero", "nome", "posicao", "idade", "altura_cm", "peso_kg", "pe")
    return [
        s.JogadorSaida(
            **{campo: getattr(linha["jogador"], campo) for campo in cadastro},
            **{campo: valor for campo, valor in linha.items() if campo != "jogador"},
        )
        for linha in linhas
    ]


def rodada_do_aluno(db: Session, aluno: Aluno) -> s.RodadaDoAluno:
    liga = aluno.clube.liga
    atual = campeonato.rodada_em_andamento(db, liga)
    publicadas = campeonato.jornadas_disputadas(db, liga, so_publicadas=True)
    jogos = []
    if liga.status is StatusLiga.ATIVA:
        jogos = campeonato.proximos_jogos(liga, aluno.clube, publicadas + 1, atual.jornadas if atual else 1)
    return s.RodadaDoAluno(
        rodada=rodada(atual) if atual else None,
        jogos=[s.Jogo(jornada=n, mando=casa, adversario=clube(rival)) for n, casa, rival in jogos],
        jornadas_publicadas=publicadas,
    )

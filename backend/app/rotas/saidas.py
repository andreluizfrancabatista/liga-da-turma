from fastapi import Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import esquemas as s
from app import modulos
from app.erros import ErroApi
from app.modelos import (
    Aluno,
    Clube,
    Decisao,
    Jogador,
    Liga,
    MissaoCarreira,
    Pacote,
    Partida,
    Relatorio,
    Rodada,
    StatusLiga,
    StatusRodada,
    Tarefa,
)
from app.servicos import atividades, campeonato, correcao, ligas, limpeza, xp


def configuracoes(liga: Liga) -> s.ConfiguracoesLiga:
    """Só o que o professor edita: o estado do semestre (homologação, Supercopa) também fica na liga."""
    guardadas = liga.configuracoes or {}
    return s.ConfiguracoesLiga(**{k: v for k, v in guardadas.items() if k in s.ConfiguracoesLiga.model_fields})


def clube(c: Clube) -> s.ClubeSaida:
    return s.ClubeSaida(
        id=c.id,
        nome=c.nome,
        cor_primaria=c.cor_primaria,
        cor_secundaria=c.cor_secundaria,
        escudo=c.escudo,
        bot=c.aluno is None,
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
        "excluir_em": limpeza.prazo_de_exclusao(liga),
    }


def liga_resumo(liga: Liga) -> s.LigaResumo:
    return s.LigaResumo(**_resumo(liga))


def liga_detalhe(liga: Liga) -> s.LigaDetalhe:
    return s.LigaDetalhe(
        **_resumo(liga),
        configuracoes=configuracoes(liga),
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
        liga=s.LigaDoAluno(
            nome=liga.nome,
            codigo=liga.codigo,
            status=liga.status,
            modo=(liga.configuracoes or {}).get("modo", "campeonato"),
        ),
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
        modulos=[
            s.ModuloNaLiga(id=m, vezes=vezes[m], sugerido=m == proximo, disponivel=modulos.disponivel(m))
            for m in modulos.MODULOS
        ],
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


NUMEROS_TELAO = ("posse", "finalizacoes", "no_alvo", "xg")


def _lances_telao(p: Partida, nomes: dict[int, str]) -> list[s.LanceTelao]:
    """Só o que vale narrar: gols, bolas na trave, grandes defesas, expulsões e lesões."""
    lances = []
    for e in p.eventos:
        tipo = e["tipo"]
        if tipo == "finalizacao":
            resultado = e.get("resultado")
            if resultado == "gol":
                tipo = "gol"
            elif resultado == "na_trave":
                tipo = "trave"
            elif resultado == "defendida" and e.get("xg", 0) >= 0.25:
                tipo = "defesa"
            else:
                continue
        elif tipo not in ("cartao_vermelho", "lesao"):
            continue
        lances.append(
            s.LanceTelao(
                minuto=e["minuto"],
                tipo=tipo,
                lado=e["lado"],
                jogador=nomes.get(e.get("jogador_id")),
                assistencia=nomes.get(e.get("assistencia_id")) if tipo == "gol" else None,
                origem=e.get("origem") if tipo == "gol" else None,
            )
        )
    return lances


def telao(db: Session, liga: Liga) -> s.TelaoSaida:
    rodada = campeonato.rodada_do_telao(db, liga)
    todas = [p for p, _ in campeonato.partidas(db, liga, so_publicadas=False)]

    def tabela(ate: int | None = None) -> list[s.LinhaTabela]:
        linhas = campeonato.classificacao(liga, [p for p in todas if ate is None or p.jornada <= ate])
        return [s.LinhaTabela(**linha | {"clube": clube(linha["clube"])}) for linha in linhas]

    if rodada is None:
        linhas = tabela()
        return s.TelaoSaida(
            liga=liga.nome, rodada=None, pode_publicar=False, jornadas=[], tabela_antes=linhas, tabela_depois=linhas
        )
    da_rodada = campeonato.partidas_da_rodada(db, rodada)
    ultima = max((p.jornada for p in da_rodada), default=0)
    primeira = min((p.jornada for p in da_rodada), default=ultima + 1)
    clubes = {c.id: c for c in liga.clubes}
    ids = {i for p in da_rodada for i in (p.mandante_id, p.visitante_id)}
    nomes = dict(db.execute(select(Jogador.id, Jogador.nome).where(Jogador.clube_id.in_(ids))).all()) if ids else {}
    jornadas: dict[int, s.JornadaTelao] = {}
    for p in da_rodada:
        jornadas.setdefault(p.jornada, s.JornadaTelao(numero=p.jornada, partidas=[])).partidas.append(
            s.PartidaTelao(
                id=p.id,
                mandante=clube(clubes[p.mandante_id]),
                visitante=clube(clubes[p.visitante_id]),
                gols_mandante=p.gols_mandante,
                gols_visitante=p.gols_visitante,
                numeros={n: [p.estatisticas["mandante"][n], p.estatisticas["visitante"][n]] for n in NUMEROS_TELAO},
                lances=_lances_telao(p, nomes),
            )
        )
    return s.TelaoSaida(
        liga=liga.nome,
        rodada=s.RodadaTelao(numero=rodada.numero, modulo=rodada.modulo, status=rodada.status.value),
        pode_publicar=rodada.status is StatusRodada.FECHADA and liga.status is StatusLiga.ATIVA,
        jornadas=list(jornadas.values()),
        tabela_antes=tabela(primeira - 1),
        tabela_depois=tabela(ultima),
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
        versao=_versao(db, aluno, atual),
    )


# ------------------------------------------------------------ atividades
def _versao(db: Session, aluno: Aluno, atual: Rodada | None) -> str:
    """Resumo barato do que pode ter mudado pelo Colab, por outra aba ou pelo professor."""
    entregas = select(func.coalesce(func.sum(Tarefa.tentativas + Tarefa.dicas_vistas), 0)).join(Pacote)
    if atual:
        entregas = entregas.where(Pacote.aluno_id == aluno.id, Pacote.rodada_id == atual.id)
    corrigidos = select(func.max(Relatorio.corrigido_em)).where(Relatorio.aluno_id == aluno.id)
    return f"{db.scalar(entregas) if atual else 0}/{db.scalar(corrigidos) or ''}"


def tarefa(t: Tarefa) -> dict:
    return {
        "codigo": t.codigo, "titulo": t.titulo, "modulo": t.modulo, "tipo": t.tipo, "para_decidir": t.para_decidir,
        "xp_maximo": t.xp_maximo, "xp": xp.obtido(t.xp_maximo, t.melhor_fracao), "tentativas": t.tentativas,
        "dicas_vistas": t.dicas_vistas, "total_dicas": len(t.dicas), "concluida": t.concluida_em is not None,
    }  # fmt: skip


def responder_imagem(r: Relatorio) -> Response:
    if not r.tem_imagem:
        raise ErroApi("nao_encontrado")
    return Response(r.imagem, media_type="image/webp", headers={"X-Content-Type-Options": "nosniff"})


def relatorio(r: Relatorio | None) -> s.RelatorioSaida | None:
    return None if r is None else s.RelatorioSaida(**{c: getattr(r, c) for c in s.RelatorioSaida.model_fields})


def _dinheiro(db: Session, aluno: Aluno, pacote: Pacote, tarefas: list[dict]) -> s.DinheiroDaMissao | None:
    """O dinheiro de cada parte da missão, no modo carreira: a qualidade se divide como o XP (tarefas e relatório)."""
    from app.carreira import economia
    from app.carreira import universo as carreira

    universo = carreira.buscar(db, aluno)
    if universo is None:
        return None
    entregue = db.scalar(
        select(MissaoCarreira).where(
            MissaoCarreira.universo_id == universo.id, MissaoCarreira.rodada_id == pacote.rodada_id
        )
    )
    atrasada = entregue.atrasada if entregue else pacote.rodada.status is not StatusRodada.ABERTA
    fator = economia.FATOR_ATRASO if atrasada else 1.0
    numero = pacote.rodada.numero
    relatorio_maximo = xp.do_relatorio(pacote.rodada.valor_xp, 3, numero)
    maximo = sum(t["xp_maximo"] for t in tarefas) + relatorio_maximo
    por_xp = economia.PAGAMENTO_QUALIDADE * fator / maximo if maximo else 0.0
    for t in tarefas:
        t["reais"], t["reais_maximo"] = round(t["xp"] * por_xp, -3), round(t["xp_maximo"] * por_xp, -3)
    r = atividades.buscar_relatorio(db, aluno.id, pacote.rodada_id)
    nota = r.nota if r is not None else None
    return s.DinheiroDaMissao(
        entrega=round(economia.PAGAMENTO_ENTREGA * fator),
        entregue=entregue is not None,
        relatorio=round(xp.do_relatorio(pacote.rodada.valor_xp, nota, numero) * por_xp, -3),
        relatorio_maximo=round(relatorio_maximo * por_xp, -3),
    )


def atividade(db: Session, aluno: Aluno, pacote: Pacote) -> s.AtividadeSaida:
    modulo = modulos.carregar(pacote.rodada.modulo)
    tarefas = [tarefa(t) for t in pacote.tarefas]
    dinheiro = _dinheiro(db, aluno, pacote, tarefas)
    faltam = atividades.faltam_para_decidir(pacote)
    decisao = atividades.buscar_decisao(db, aluno.id, pacote.rodada_id)
    return s.AtividadeSaida(
        notebook=modulo.notebook,
        missao=pacote.rodada.numero,
        modulo=pacote.rodada.modulo,
        prazo_aberto=pacote.rodada.status is StatusRodada.ABERTA,
        tarefas=[s.TarefaSaida(**t) for t in tarefas],
        dinheiro=dinheiro,
        decisao=s.DecisaoSaida(
            texto=modulo.decisao.get("texto", ""),
            liberada=not faltam,
            faltam=faltam,
            respostas=[
                s.RespostaEnviada(codigo=t.codigo, titulo=t.titulo, resposta=correcao.resumir(r))
                for t, r in atividades.respostas_para_decidir(db, pacote)
            ],
            # Só o que é público: os valores das opções ficam no servidor
            campos=[
                s.CampoDecisao(
                    id=c["id"],
                    rotulo=modulo.decisao.get("campos", {})[c["id"]]["rotulo"],
                    maximo=c["maximo"],
                    opcoes=[s.OpcaoSaida(id=o, rotulo=rotulo) for o, rotulo in c["opcoes"]],
                )
                for c in pacote.decisao
            ],
            escolha=decisao.escolha if decisao else None,
        ),
        relatorio=relatorio(atividades.buscar_relatorio(db, aluno.id, pacote.rodada_id)),
    )


def progresso(db: Session, aluno: Aluno) -> s.ProgressoSaida:
    liga = aluno.clube.liga
    meu = xp.lancamentos(db, liga).get(aluno.id, xp.VAZIO)
    atual, proximo = xp.nivel(meu["total"], xp.niveis(liga))
    passadas = []
    for r in campeonato.rodadas(db, liga):
        pacote = atividades.buscar_pacote(db, aluno, r) if r.status == StatusRodada.PUBLICADA else None
        if pacote is None:
            continue
        decisao = atividades.buscar_decisao(db, aluno.id, r.id)
        rotulos = modulos.carregar(r.modulo).decisao.get("campos", {})
        melhores = atividades.melhor_escolha(pacote.decisao)
        passadas.append(
            s.RodadaPassada(
                numero=r.numero,
                modulo=r.modulo,
                xp=meu["por_rodada"].get(r.numero, 0),
                tarefas_concluidas=sum(t.concluida_em is not None for t in pacote.tarefas),
                tarefas=len(pacote.tarefas),
                relatorio=relatorio(atividades.buscar_relatorio(db, aluno.id, r.id)),
                decisao=atividades.conceito(decisao.qualidade) if decisao else None,
                melhor_escolha={rotulos[c]["rotulo"]: o for c, o in melhores.items()} if decisao else {},
            )
        )
    return s.ProgressoSaida(
        xp=meu["total"],
        nivel=s.NivelSaida(id=atual[0], a_partir=atual[1]),
        proximo_nivel=s.NivelSaida(id=proximo[0], a_partir=proximo[1]) if proximo else None,
        niveis=[s.NivelSaida(id=i, a_partir=a) for i, a in xp.niveis(liga)],
        rodadas=passadas,
    )


# ------------------------------------------------------------ painel do professor
def acompanhamento(db: Session, liga: Liga, r: Rodada) -> s.AcompanhamentoSaida:
    """Quem já fez o quê. Aluno que ainda não abriu a rodada aparece zerado."""
    pacotes = {p.aluno_id: p for p in db.scalars(select(Pacote).where(Pacote.rodada_id == r.id))}
    decidiram = set(db.scalars(select(Decisao.aluno_id).where(Decisao.rodada_id == r.id)))
    relataram = set(db.scalars(select(Relatorio.aluno_id).where(Relatorio.rodada_id == r.id)))
    codigos: list[str] = []
    linhas = []
    for a in sorted(ligas.alunos(liga), key=lambda a: a.nome.casefold()):
        tarefas = pacotes[a.id].tarefas if a.id in pacotes else []
        codigos = max(codigos, [t.codigo for t in tarefas], key=len)
        linhas.append(
            s.EntregaDoAluno(
                aluno_id=a.id,
                nome=a.nome,
                clube=clube(a.clube),
                concluidas=[t.codigo for t in tarefas if t.concluida_em],
                tentadas=[t.codigo for t in tarefas if t.tentativas and not t.concluida_em],
                tentativas=sum(t.tentativas for t in tarefas),
                dicas=sum(t.dicas_vistas for t in tarefas),
                decidiu=a.id in decidiram,
                relatorio=a.id in relataram,
            )
        )
    return s.AcompanhamentoSaida(tarefas=codigos, alunos=linhas)


def relatorios(db: Session, liga: Liga) -> list[s.RelatorioParaCorrigir]:
    """Pendentes primeiro; em cada grupo, os mais antigos primeiro."""
    consulta = (
        select(Relatorio, Rodada, Aluno)
        .join(Rodada, Relatorio.rodada_id == Rodada.id)
        .join(Aluno, Relatorio.aluno_id == Aluno.id)
        .where(Rodada.liga_id == liga.id)
        .order_by(Relatorio.nota.is_not(None), Rodada.numero, Relatorio.enviado_em)
    )
    return [
        s.RelatorioParaCorrigir(
            **relatorio(r).model_dump(), rodada=rod.numero, modulo=rod.modulo, aluno=a.nome, clube=clube(a.clube)
        )
        for r, rod, a in db.execute(consulta)
    ]


def xp_da_liga(db: Session, liga: Liga) -> s.XpDaLiga:
    lancamentos = xp.lancamentos(db, liga)
    referencia = configuracoes(liga).xp_referencia
    linhas = []
    for a in sorted(ligas.alunos(liga), key=lambda a: a.nome.casefold()):
        meu = lancamentos.get(a.id, xp.VAZIO)
        linhas.append(
            s.XpDoAluno(
                aluno_id=a.id,
                nome=a.nome,
                clube=clube(a.clube),
                total=meu["total"],
                nivel=xp.nivel(meu["total"], xp.niveis(liga))[0][0],
                nota_sugerida=xp.nota_sugerida(meu["total"], referencia),
                por_rodada=meu["por_rodada"],
                por_modulo=meu["por_modulo"],
                relatorios_corrigidos=meu["corrigidos"],
                relatorios_pendentes=meu["pendentes"],
            )
        )
    return s.XpDaLiga(rodadas=[rodada(r) for r in reversed(campeonato.rodadas(db, liga))], alunos=linhas)

from fastapi import Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import esquemas as s
from app import modulos
from app.erros import ErroApi
from app.modelos import (
    Aluno,
    Clube,
    Liga,
    MissaoCarreira,
    Pacote,
    Relatorio,
    Rodada,
    StatusRodada,
    Tarefa,
    Universo,
)
from app.servicos import atividades, ligas, limpeza, xp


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
        ),
        clubes=sorted((clube(c) for c in liga.clubes), key=lambda c: c.nome.casefold()),
    )


# ------------------------------------------------------------ missões
def rodada(r: Rodada) -> s.RodadaSaida:
    return s.RodadaSaida(**{campo: getattr(r, campo) for campo in s.RodadaSaida.model_fields})


def versao_do_aluno(db: Session, aluno: Aluno) -> s.VersaoDoAluno:
    """Resumo barato do que pode ter mudado pelo Colab, por outra aba ou pelo professor."""
    liga = aluno.clube.liga
    entregas = (
        select(func.coalesce(func.sum(Tarefa.tentativas + Tarefa.dicas_vistas), 0))
        .join(Pacote)
        .where(Pacote.aluno_id == aluno.id)
    )
    corrigidos = select(func.max(Relatorio.corrigido_em)).where(Relatorio.aluno_id == aluno.id)
    missoes = select(func.count(Rodada.id), func.count(Rodada.fechada_em)).where(Rodada.liga_id == liga.id)
    jogadas = (
        select(func.count(MissaoCarreira.jogada_em))
        .join(Universo, Universo.id == MissaoCarreira.universo_id)
        .where(Universo.aluno_id == aluno.id)
    )
    liberadas, fechadas = db.execute(missoes).one()
    partes = (
        liga.status.value,
        db.scalar(entregas),
        db.scalar(corrigidos) or "",
        liberadas,
        fechadas,
        db.scalar(jogadas),
    )
    return s.VersaoDoAluno(versao="/".join(str(p) for p in partes))


# ------------------------------------------------------------ atividades
def tarefa(t: Tarefa) -> dict:
    return {
        "codigo": t.codigo, "titulo": t.titulo, "modulo": t.modulo, "tipo": t.tipo,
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
    """O dinheiro de cada parte da missão: a qualidade se divide como o XP (tarefas e relatório)."""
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
    relatorio_maximo = xp.do_relatorio(3, numero)
    maximo = sum(t["xp_maximo"] for t in tarefas) + relatorio_maximo
    por_xp = economia.PAGAMENTO_QUALIDADE * fator / maximo if maximo else 0.0
    for t in tarefas:
        t["reais"], t["reais_maximo"] = round(t["xp"] * por_xp, -3), round(t["xp_maximo"] * por_xp, -3)
    r = atividades.buscar_relatorio(db, aluno.id, pacote.rodada_id)
    nota = r.nota if r is not None else None
    return s.DinheiroDaMissao(
        entrega=round(economia.PAGAMENTO_ENTREGA * fator),
        entregue=entregue is not None,
        relatorio=round(xp.do_relatorio(nota, numero) * por_xp, -3),
        relatorio_maximo=round(relatorio_maximo * por_xp, -3),
    )


def atividade(db: Session, aluno: Aluno, pacote: Pacote) -> s.AtividadeSaida:
    tarefas = [tarefa(t) for t in pacote.tarefas]
    return s.AtividadeSaida(
        notebook=modulos.carregar(pacote.rodada.modulo).notebook,
        missao=pacote.rodada.numero,
        modulo=pacote.rodada.modulo,
        prazo_aberto=pacote.rodada.status is StatusRodada.ABERTA,
        dinheiro=_dinheiro(db, aluno, pacote, tarefas),
        tarefas=[s.TarefaSaida(**t) for t in tarefas],
        relatorio=relatorio(atividades.buscar_relatorio(db, aluno.id, pacote.rodada_id)),
    )


def progresso(db: Session, aluno: Aluno) -> s.ProgressoSaida:
    meu = xp.lancamentos(db, aluno.clube.liga).get(aluno.id, xp.VAZIO)
    atual, proximo = xp.nivel(meu["total"])
    return s.ProgressoSaida(
        xp=meu["total"],
        nivel=s.NivelSaida(id=atual[0], a_partir=atual[1]),
        proximo_nivel=s.NivelSaida(id=proximo[0], a_partir=proximo[1]) if proximo else None,
        niveis=[s.NivelSaida(id=i, a_partir=a) for i, a in xp.NIVEIS],
    )


# ------------------------------------------------------------ painel do professor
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
    linhas = []
    for a in sorted(ligas.alunos(liga), key=lambda a: a.nome.casefold()):
        meu = lancamentos.get(a.id, xp.VAZIO)
        linhas.append(
            s.XpDoAluno(
                aluno_id=a.id,
                nome=a.nome,
                clube=clube(a.clube),
                total=meu["total"],
                nivel=xp.nivel(meu["total"])[0][0],
                por_rodada=meu["por_rodada"],
                por_modulo=meu["por_modulo"],
                relatorios_corrigidos=meu["corrigidos"],
                relatorios_pendentes=meu["pendentes"],
            )
        )
    todas = db.scalars(select(Rodada).where(Rodada.liga_id == liga.id).order_by(Rodada.numero))
    return s.XpDaLiga(rodadas=[rodada(r) for r in todas], alunos=linhas)

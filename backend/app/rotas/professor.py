from fastapi import APIRouter, Request, Response
from sqlalchemy import delete, func, select
from sqlalchemy.orm import selectinload

from app import esquemas as s
from app.carreira import banco, economia, missoes, supercopa
from app.carreira import universo as carreira
from app.dependencias import (
    COOKIE_PROFESSOR,
    AlunoAlteracao,
    Banco,
    Ip,
    LigaAlteracao,
    LigaLeitura,
    ProfessorAtual,
    apagar_cookie,
    definir_cookie,
)
from app.erros import ErroApi
from app.limites import consumir, liberar
from app.modelos import (
    Clube,
    EmprestimoCarreira,
    Liga,
    MissaoCarreira,
    Professor,
    Relatorio,
    Rodada,
    Sessao,
    StatusLiga,
    StatusRodada,
    Universo,
)
from app.rotas import saidas
from app.rotas.saidas import responder_imagem
from app.seguranca import agora, conferir_hash, criar_sessao, encerrar_sessao, gerar_hash
from app.servicos import campeonato, exportacao, ligas, nomes, pins

rotas = APIRouter()


# ------------------------------------------------------------ conta
@rotas.post("/professor/login")
def login(dados: s.LoginProfessor, resposta: Response, db: Banco, ip: Ip) -> s.ProfessorSaida:
    email = dados.email.strip().lower()
    consumir("login-professor-ip", ip, 60, 900)
    # Por e-mail e IP: alguém de fora não consegue trancar a conta do professor
    consumir("login-professor", (email, ip), 10, 900)
    professor = db.scalar(select(Professor).where(Professor.email == email, Professor.ativo))
    if not conferir_hash(professor.senha_hash if professor else None, dados.senha):
        raise ErroApi("login_invalido")
    liberar("login-professor", (email, ip))
    definir_cookie(resposta, COOKIE_PROFESSOR, criar_sessao(db, professor_id=professor.id))
    db.commit()
    return s.ProfessorSaida(nome=professor.nome, email=professor.email)


@rotas.post("/professor/logout", status_code=204)
def logout(request: Request, resposta: Response, db: Banco) -> None:
    encerrar_sessao(db, request.cookies.get(COOKIE_PROFESSOR))
    db.commit()
    apagar_cookie(resposta, COOKIE_PROFESSOR)


@rotas.get("/professor/eu")
def eu(professor: ProfessorAtual) -> s.ProfessorSaida:
    return s.ProfessorSaida(nome=professor.nome, email=professor.email)


# ------------------------------------------------------------ ligas
@rotas.get("/ligas")
def listar_ligas(db: Banco, professor: ProfessorAtual) -> list[s.LigaResumo]:
    consulta = (
        select(Liga)
        .where(Liga.professor_id == professor.id)
        .options(selectinload(Liga.clubes).selectinload(Clube.aluno))
        .order_by(Liga.criada_em.desc(), Liga.id.desc())
    )
    return [saidas.liga_resumo(liga) for liga in db.scalars(consulta)]


@rotas.post("/ligas", status_code=201)
def criar_liga(dados: s.CriarLiga, db: Banco, professor: ProfessorAtual) -> s.LigaDetalhe:
    liga = ligas.criar(db, professor, dados.nome, dados.configuracoes)
    db.commit()
    return saidas.liga_detalhe(liga)


@rotas.get("/ligas/{liga_id}")
def ver_liga(liga: LigaLeitura) -> s.LigaDetalhe:
    return saidas.liga_detalhe(liga)


@rotas.patch("/ligas/{liga_id}")
def editar_liga(dados: s.EditarLiga, liga: LigaAlteracao, db: Banco) -> s.LigaDetalhe:
    ligas.editar(liga, dados.nome, dados.configuracoes)
    db.commit()
    return saidas.liga_detalhe(liga)


@rotas.post("/ligas/{liga_id}/ativar")
def ativar_liga(liga: LigaAlteracao, db: Banco) -> s.LigaDetalhe:
    ligas.ativar(db, liga)
    db.commit()
    return saidas.liga_detalhe(liga)


@rotas.post("/ligas/{liga_id}/encerrar")
def encerrar_liga(liga: LigaAlteracao, db: Banco) -> s.LigaDetalhe:
    ligas.encerrar(db, liga)
    db.commit()
    return saidas.liga_detalhe(liga)


@rotas.post("/ligas/{liga_id}/arquivar")
def arquivar_liga(liga: LigaAlteracao, db: Banco) -> s.LigaDetalhe:
    ligas.arquivar(liga)
    db.commit()
    return saidas.liga_detalhe(liga)


@rotas.post("/ligas/{liga_id}/desarquivar")
def desarquivar_liga(liga: LigaAlteracao, db: Banco) -> s.LigaDetalhe:
    ligas.desarquivar(liga)
    db.commit()
    return saidas.liga_detalhe(liga)


@rotas.post("/ligas/{liga_id}/codigo")
def trocar_codigo(liga: LigaAlteracao, db: Banco) -> s.LigaDetalhe:
    ligas.trocar_codigo(db, liga)
    db.commit()
    return saidas.liga_detalhe(liga)


@rotas.post("/ligas/{liga_id}/duplicar", status_code=201)
def duplicar_liga(dados: s.DuplicarLiga, liga: LigaLeitura, db: Banco, professor: ProfessorAtual) -> s.LigaDetalhe:
    nova = ligas.criar(db, professor, dados.nome, saidas.configuracoes(liga))
    db.commit()
    return saidas.liga_detalhe(nova)


@rotas.post("/ligas/{liga_id}/resetar")
def resetar_liga(dados: s.ResetarLiga, liga: LigaAlteracao, db: Banco) -> s.LigaDetalhe:
    ligas.confirmar_nome(liga, dados.confirmacao)
    ligas.resetar(db, liga, dados.manter_alunos)
    db.commit()
    return saidas.liga_detalhe(liga)


@rotas.delete("/ligas/{liga_id}", status_code=204)
def excluir_liga(dados: s.ConfirmarNome, liga: LigaAlteracao, db: Banco) -> None:
    ligas.confirmar_nome(liga, dados.confirmacao)
    db.delete(liga)
    db.commit()


@rotas.get("/ligas/{liga_id}/exportar.csv")
def exportar(liga: LigaLeitura, db: Banco) -> Response:
    arquivo = nomes.chave(liga.nome).replace(" ", "-")[:60]
    return Response(
        exportacao.csv_alunos(liga, saidas.xp_da_liga(db, liga)),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{arquivo}.csv"'},
    )


# ------------------------------------------------------------ rodadas e campeonato
@rotas.get("/ligas/{liga_id}/rodadas")
def ver_rodadas(liga: LigaLeitura, db: Banco) -> s.PainelRodadas:
    return saidas.painel_rodadas(db, liga)


@rotas.post("/ligas/{liga_id}/rodadas", status_code=201)
def abrir_rodada(dados: s.AbrirRodada, liga: LigaAlteracao, db: Banco) -> s.PainelRodadas:
    campeonato.abrir_rodada(db, liga, dados.modulo, dados.com_sujeira, dados.jornadas)
    db.commit()
    return saidas.painel_rodadas(db, liga)


# As ações valem para a única rodada em andamento. O número na URL evita agir sobre outra rodada
# por causa de uma aba antiga ou de um clique repetido.
def _conferir(db: Banco, liga: Liga, numero: int) -> None:
    atual = campeonato.rodada_em_andamento(db, liga)
    if liga.status is not StatusLiga.ATIVA or atual is None or atual.numero != numero:
        raise ErroApi("sem_rodada")


@rotas.post("/ligas/{liga_id}/rodadas/{numero}/fechar")
def fechar_rodada(numero: int, dados: s.FecharRodada, liga: LigaAlteracao, db: Banco) -> s.PainelRodadas:
    _conferir(db, liga, numero)
    campeonato.fechar_rodada(db, liga, dados.jornadas)
    db.flush()
    carreira.processar_liga(db, liga)  # missão fechada: relatório que não veio passa a contar zero
    db.commit()
    return saidas.painel_rodadas(db, liga)


@rotas.post("/ligas/{liga_id}/rodadas/{numero}/publicar")
def publicar_rodada(numero: int, liga: LigaAlteracao, db: Banco) -> s.PainelRodadas:
    _conferir(db, liga, numero)
    campeonato.publicar_rodada(db, liga)
    db.commit()
    return saidas.painel_rodadas(db, liga)


@rotas.delete("/ligas/{liga_id}/rodadas/{numero}")
def cancelar_rodada(numero: int, liga: LigaAlteracao, db: Banco) -> s.PainelRodadas:
    _conferir(db, liga, numero)
    campeonato.cancelar_rodada(db, liga)
    db.commit()
    return saidas.painel_rodadas(db, liga)


@rotas.get("/ligas/{liga_id}/campeonato")
def ver_campeonato(liga: LigaLeitura, db: Banco) -> s.CampeonatoSaida:
    """Inclui os resultados ainda não publicados para a turma."""
    return saidas.tabela_e_jornadas(db, liga, so_publicadas=False)


@rotas.get("/ligas/{liga_id}/telao")
def ver_telao(liga: LigaLeitura, db: Banco) -> s.TelaoSaida:
    return saidas.telao(db, liga)


@rotas.get("/ligas/{liga_id}/partidas/{partida_id}")
def ver_partida(partida_id: int, liga: LigaLeitura, db: Banco) -> s.PartidaSaida:
    return saidas.partida(db, liga, campeonato.buscar_partida(db, liga, partida_id, so_publicadas=False))


# ------------------------------------------------------------ entregas, relatórios e XP
@rotas.get("/ligas/{liga_id}/rodadas/{numero}/entregas")
def ver_entregas(numero: int, liga: LigaLeitura, db: Banco) -> s.AcompanhamentoSaida:
    rodada = db.scalar(select(Rodada).where(Rodada.liga_id == liga.id, Rodada.numero == numero))
    if rodada is None:
        raise ErroApi("nao_encontrado")
    return saidas.acompanhamento(db, liga, rodada)


@rotas.get("/ligas/{liga_id}/relatorios")
def ver_relatorios(liga: LigaLeitura, db: Banco) -> list[s.RelatorioParaCorrigir]:
    return saidas.relatorios(db, liga)


def _relatorio(db: Banco, liga: Liga, relatorio_id: int) -> Relatorio:
    relatorio = db.get(Relatorio, relatorio_id)
    if relatorio is None or relatorio.rodada.liga_id != liga.id:
        raise ErroApi("nao_encontrado")
    return relatorio


@rotas.get("/ligas/{liga_id}/relatorios/{relatorio_id}/imagem")
def ver_imagem(relatorio_id: int, liga: LigaLeitura, db: Banco) -> Response:
    return responder_imagem(_relatorio(db, liga, relatorio_id))


@rotas.put("/ligas/{liga_id}/relatorios/{relatorio_id}")
def corrigir_relatorio(
    relatorio_id: int, dados: s.CorrigirRelatorio, liga: LigaAlteracao, db: Banco
) -> list[s.RelatorioParaCorrigir]:
    ligas.exigir_status(liga, StatusLiga.PREPARACAO, StatusLiga.ATIVA, StatusLiga.ENCERRADA)
    carreira.exigir_semestre_aberto(liga)  # a nota do semestre e a Supercopa já foram fechadas
    relatorio = _relatorio(db, liga, relatorio_id)
    relatorio.nota, relatorio.comentario, relatorio.corrigido_em = dados.nota, dados.comentario, agora()
    db.flush()
    # Uma rodada que esperava esta correção pode ser jogada agora
    if universo := carreira.buscar(db, relatorio.aluno, travar=True):
        carreira.processar(db, universo)
    db.commit()
    return saidas.relatorios(db, liga)


@rotas.post("/ligas/{liga_id}/homologar")
def homologar(liga: LigaAlteracao, db: Banco) -> dict:
    """Fecha o semestre: as rodadas que esperavam a homologação são jogadas."""
    ligas.exigir_status(liga, StatusLiga.ATIVA, StatusLiga.ENCERRADA)
    carreira.homologar(db, liga)
    db.commit()
    return {"homologada": True, "supercopa": supercopa.para_o_professor(db, liga)}


@rotas.get("/ligas/{liga_id}/supercopa")
def ver_supercopa(liga: LigaLeitura, db: Banco) -> dict:
    return supercopa.para_o_professor(db, liga)


@rotas.get("/ligas/{liga_id}/carreira")
def ver_carreiras(liga: LigaLeitura, db: Banco) -> list[dict]:
    resultado = []
    for universo in db.scalars(select(Universo).where(Universo.liga_id == liga.id).order_by(Universo.estado)):
        r = carreira.resumo(db, universo)
        resultado.append(
            {
                "aluno": universo.aluno.nome,
                "aluno_id": universo.aluno_id,
                **{k: v for k, v in r.items() if k not in ("tabela", "jogos", "clubes")},
            }
        )
    return resultado


@rotas.get("/ligas/{liga_id}/emprestimos")
def ver_emprestimos(liga: LigaLeitura, db: Banco) -> list[dict]:
    return banco.da_liga(db, liga.id)


@rotas.post("/ligas/{liga_id}/emprestimos/{emprestimo_id}")
def responder_emprestimo(
    emprestimo_id: int, dados: s.ResponderEmprestimo, liga: LigaAlteracao, db: Banco
) -> list[dict]:
    pedido = db.get(EmprestimoCarreira, emprestimo_id, with_for_update=True)
    universo = db.get(Universo, pedido.universo_id, with_for_update=True) if pedido else None
    if universo is None or universo.liga_id != liga.id:
        raise ErroApi("nao_encontrado")
    banco.responder(db, pedido, dados.aprovar, dados.valor, dados.resposta)
    db.commit()
    return banco.da_liga(db, liga.id)


def _universo_do_aluno(db, aluno, travar: bool = False) -> Universo:
    consulta = select(Universo).where(Universo.aluno_id == aluno.id)
    universo = db.scalar(consulta.with_for_update() if travar else consulta)
    if universo is None:
        raise ErroApi("sem_universo")
    return universo


@rotas.get("/alunos/{aluno_id}/carreira")
def ver_clube_do_aluno(aluno: AlunoAlteracao, db: Banco) -> dict:
    """O caixa, os departamentos e o extrato de um aluno, para os ajustes do professor."""
    universo = _universo_do_aluno(db, aluno)
    return {
        "aluno": aluno.nome,
        "clube": aluno.clube.nome,
        "caixa": universo.caixa,
        "departamentos": economia.departamentos(universo),
        "extrato": economia.extrato(db, universo, 30),
    }


@rotas.post("/alunos/{aluno_id}/carreira/departamentos/{nome}/desfazer")
def desfazer_nivel(nome: str, aluno: AlunoAlteracao, db: Banco) -> dict:
    economia.desfazer_nivel(db, _universo_do_aluno(db, aluno, travar=True), nome)
    db.commit()
    return ver_clube_do_aluno(aluno, db)


@rotas.get("/ligas/{liga_id}/xp")
def ver_xp(liga: LigaLeitura, db: Banco) -> s.XpDaLiga:
    return saidas.xp_da_liga(db, liga)


# ------------------------------------------------------------ alunos
def _liga_editavel(aluno) -> Liga:
    ligas.exigir_status(aluno.clube.liga, StatusLiga.PREPARACAO, StatusLiga.ATIVA, StatusLiga.ENCERRADA)
    return aluno.clube.liga


@rotas.patch("/alunos/{aluno_id}")
def editar_aluno(dados: s.EditarAluno, aluno: AlunoAlteracao, db: Banco) -> s.LigaDetalhe:
    liga = _liga_editavel(aluno)
    if dados.nome is not None:
        aluno.nome = nomes.limpar(dados.nome, maximo=100)
    if dados.nome_clube is not None:
        ligas.renomear_clube(liga, aluno.clube, dados.nome_clube)
    db.commit()
    return saidas.liga_detalhe(liga)


@rotas.post("/alunos/{aluno_id}/pin")
def redefinir_pin(aluno: AlunoAlteracao, db: Banco) -> s.PinSaida:
    """Sorteia um PIN novo, mostrado uma única vez, e encerra as sessões abertas do aluno."""
    _liga_editavel(aluno)
    pin = pins.sortear()
    aluno.pin_hash = gerar_hash(pin)
    db.execute(delete(Sessao).where(Sessao.aluno_id == aluno.id))
    db.commit()
    liberar("login-aluno", aluno.id)
    return s.PinSaida(pin=pin)


@rotas.delete("/alunos/{aluno_id}")
def remover_aluno(aluno: AlunoAlteracao, db: Banco) -> s.LigaDetalhe:
    # Permitido também em liga arquivada: é como se atende a um pedido de exclusão de dados
    liga = aluno.clube.liga
    ligas.remover_aluno(db, liga, aluno)
    db.commit()
    db.expire_all()
    return saidas.liga_detalhe(liga)


# ------------------------------------------------------------ modo carreira: missões
def _painel_missoes(db: Banco, liga: Liga) -> dict:
    entregas = dict(
        db.execute(
            select(MissaoCarreira.rodada_id, func.count(MissaoCarreira.id))
            .join(Universo, Universo.id == MissaoCarreira.universo_id)
            .where(Universo.liga_id == liga.id)
            .group_by(MissaoCarreira.rodada_id)
        ).all()
    )
    para_corrigir = dict(
        db.execute(
            select(Relatorio.rodada_id, func.count(Relatorio.id))
            .join(Rodada, Rodada.id == Relatorio.rodada_id)
            .where(Rodada.liga_id == liga.id, Relatorio.nota.is_(None))
            .group_by(Relatorio.rodada_id)
        ).all()
    )
    alunos = db.scalar(select(func.count(Universo.id)).where(Universo.liga_id == liga.id))
    liberadas = missoes.liberadas(db, liga.id)
    homologada = carreira.homologada(liga)
    por_numero = {r.numero: r for r in liberadas}

    def situacao(m) -> str:
        r = por_numero.get(m.numero)
        if r is None:
            return "proxima" if m.numero == len(liberadas) + 1 and not homologada else "nao_liberada"
        if homologada:
            return "homologada"
        return "prazo_aberto" if r.status is StatusRodada.ABERTA else "prazo_encerrado"

    plano = []
    for m in missoes.MISSOES:
        r = por_numero.get(m.numero)
        plano.append(
            {
                "numero": m.numero,
                "modulo": m.modulo,
                "xp": m.xp,
                "fase": (m.numero - 1) // carreira.RODADAS_POR_FASE + 1,
                "situacao": situacao(m),
                "liberada_em": r.aberta_em.isoformat() if r else None,
                "entregas": entregas.get(r.id, 0) if r else 0,
                "relatorios_para_corrigir": para_corrigir.get(r.id, 0) if r else 0,
            }
        )
    return {
        "alunos_com_estado": alunos,
        "homologada": homologada,
        "proxima": missoes.MISSOES[len(liberadas)].modulo if len(liberadas) < len(missoes.MISSOES) else None,
        "relatorios_para_corrigir": sum(para_corrigir.values()),
        "plano": plano,
        "missoes": [
            {
                "numero": r.numero,
                "modulo": r.modulo,
                "xp": r.valor_xp,
                "prazo_aberto": r.status is StatusRodada.ABERTA,
                "entregas": entregas.get(r.id, 0),
                "liberada_em": r.aberta_em.isoformat(),
            }
            for r in liberadas
        ],
    }


@rotas.get("/ligas/{liga_id}/missoes")
def ver_missoes(liga: LigaLeitura, db: Banco) -> dict:
    return _painel_missoes(db, liga)


@rotas.post("/ligas/{liga_id}/missoes", status_code=201)
def liberar_missao(liga: LigaAlteracao, db: Banco) -> dict:
    carreira.exigir_semestre_aberto(liga)
    missoes.liberar(db, liga)
    db.commit()
    return _painel_missoes(db, liga)


@rotas.post("/ligas/{liga_id}/missoes/{numero}/encerrar")
def encerrar_prazo(numero: int, liga: LigaAlteracao, db: Banco) -> dict:
    """Fim do prazo: a entrega ainda vale XP, mas paga metade; o relatório que não veio conta zero."""
    missoes.encerrar_prazo(db, liga, numero)
    db.flush()
    carreira.processar_liga(db, liga)
    db.commit()
    return _painel_missoes(db, liga)

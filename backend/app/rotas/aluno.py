import json
import re

from fastapi import APIRouter, Request, Response, UploadFile
from sqlalchemy import delete, select

from app import esquemas as s
from app.carreira import banco, economia, mercado, novidades, scouting, supercopa
from app.carreira import universo as carreira
from app.dados.estados import ESTADOS
from app.dependencias import COOKIE_ALUNO, AlunoAtual, Banco, Ip, apagar_cookie, definir_cookie
from app.erros import ErroApi
from app.limites import consumir, liberar
from app.modelos import Aluno, Clube, Decisao, Entrega, Liga, Pacote, Relatorio, Sessao, StatusLiga, StatusRodada
from app.rotas import saidas
from app.seguranca import agora, conferir_hash, criar_sessao, encerrar_sessao, gerar_hash, token_colab
from app.servicos import atividades, campeonato, imagens, ligas, nomes, pins
from app.servicos import xp as regras_xp

rotas = APIRouter()


def _liga_pelo_codigo(db, codigo: str) -> Liga | None:
    consulta = select(Liga).where(Liga.codigo == ligas.normalizar_codigo(codigo), Liga.status != StatusLiga.ARQUIVADA)
    return db.scalar(consulta)


@rotas.post("/entrar", status_code=201)
def entrar(dados: s.EntrarNaLiga, resposta: Response, db: Banco, ip: Ip) -> s.EstadoAluno:
    consumir("entrar-ip", ip, 300, 600)
    pin = pins.validar(dados.pin)
    encontrada = _liga_pelo_codigo(db, dados.codigo)
    if encontrada is None:
        consumir("codigo-errado-ip", ip, 60, 600)
        raise ErroApi("codigo_liga_invalido")
    pin_hash = gerar_hash(pin)  # antes da trava: é a parte lenta
    liga = ligas.carregar(db, encontrada.id, travar=True)
    if liga is None:
        raise ErroApi("codigo_liga_invalido")
    aluno = ligas.ocupar_vaga(liga, dados.nome_clube, dados.nome_aluno, pin_hash)
    db.flush()
    definir_cookie(resposta, COOKIE_ALUNO, criar_sessao(db, aluno_id=aluno.id))
    db.commit()
    db.refresh(aluno)
    return saidas.estado_aluno(aluno)


@rotas.post("/aluno/login")
def login(dados: s.LoginAluno, resposta: Response, db: Banco, ip: Ip) -> s.EstadoAluno:
    consumir("login-aluno-ip", ip, 300, 600)
    liga = _liga_pelo_codigo(db, dados.codigo)
    aluno = None
    if liga is not None:
        aluno = db.scalar(
            select(Aluno).join(Clube).where(Clube.liga_id == liga.id, Clube.nome_chave == nomes.chave(dados.nome_clube))
        )
    if aluno is not None:
        consumir("login-aluno", aluno.id, 10, 900)
    if not conferir_hash(aluno.pin_hash if aluno else None, dados.pin):
        raise ErroApi("login_invalido")
    liberar("login-aluno", aluno.id)
    definir_cookie(resposta, COOKIE_ALUNO, criar_sessao(db, aluno_id=aluno.id))
    db.commit()
    return saidas.estado_aluno(aluno)


@rotas.post("/aluno/logout", status_code=204)
def logout(request: Request, resposta: Response, db: Banco) -> None:
    encerrar_sessao(db, request.cookies.get(COOKIE_ALUNO))
    db.commit()
    apagar_cookie(resposta, COOKIE_ALUNO)


@rotas.get("/aluno/estado")
def estado(aluno: AlunoAtual) -> s.EstadoAluno:
    return saidas.estado_aluno(aluno)


@rotas.get("/aluno/rodada")
def ver_rodada(aluno: AlunoAtual, db: Banco) -> s.RodadaDoAluno:
    """Resposta leve, consultada a cada poucos segundos pela interface."""
    return saidas.rodada_do_aluno(db, aluno)


@rotas.get("/aluno/campeonato")
def ver_campeonato(aluno: AlunoAtual, db: Banco) -> s.CampeonatoSaida:
    return saidas.tabela_e_jornadas(db, aluno.clube.liga, so_publicadas=True)


@rotas.get("/aluno/partidas/{partida_id}")
def ver_partida(partida_id: int, aluno: AlunoAtual, db: Banco) -> s.PartidaSaida:
    liga = aluno.clube.liga
    return saidas.partida(db, liga, campeonato.buscar_partida(db, liga, partida_id, so_publicadas=True))


@rotas.get("/aluno/elenco")
def ver_elenco(aluno: AlunoAtual, db: Banco) -> list[s.JogadorSaida]:
    return saidas.elenco(campeonato.elenco_com_numeros(db, aluno.clube, so_publicadas=True))


@rotas.put("/aluno/clube")
def editar_clube(dados: s.EditarClube, aluno: AlunoAtual, db: Banco) -> s.EstadoAluno:
    liga = ligas.carregar(db, aluno.clube.liga_id, travar=True)
    ligas.exigir_status(liga, StatusLiga.PREPARACAO, StatusLiga.ATIVA)
    cores = [dados.cor_primaria.upper(), dados.cor_secundaria.upper()]
    if not all(re.fullmatch(r"#[0-9A-F]{6}", cor) for cor in cores):
        raise ErroApi("cor_invalida")
    if cores[0] == cores[1]:
        raise ErroApi("cores_iguais")
    if dados.nome != aluno.clube.nome:
        consumir("renomear-clube", aluno.id, 10, 3600)
        ligas.renomear_clube(liga, aluno.clube, dados.nome)
    aluno.clube.cor_primaria, aluno.clube.cor_secundaria = cores
    if dados.escudo is not None:
        aluno.clube.escudo = dados.escudo.model_dump()
    db.commit()
    return saidas.estado_aluno(aluno)


@rotas.put("/aluno/pin", status_code=204)
def trocar_pin(dados: s.TrocarPin, request: Request, resposta: Response, aluno: AlunoAtual, db: Banco) -> None:
    novo = pins.validar(dados.pin_novo)
    consumir("trocar-pin", aluno.id, 10, 900)
    if not conferir_hash(aluno.pin_hash, dados.pin_atual):
        raise ErroApi("login_invalido")
    aluno.pin_hash = gerar_hash(novo)
    # Encerra as outras sessões (por exemplo, a esquecida no laboratório) e mantém esta
    db.execute(delete(Sessao).where(Sessao.aluno_id == aluno.id))
    definir_cookie(resposta, COOKIE_ALUNO, criar_sessao(db, aluno_id=aluno.id))
    db.commit()


@rotas.get("/aluno/token")
def ver_token(aluno: AlunoAtual) -> s.TokenSaida:
    return s.TokenSaida(token=token_colab(aluno))


@rotas.post("/aluno/token")
def novo_token(aluno: AlunoAtual, db: Banco) -> s.TokenSaida:
    consumir("novo-token", aluno.id, 20, 3600)
    aluno.versao_token += 1
    db.commit()
    return s.TokenSaida(token=token_colab(aluno))


# ------------------------------------------------------------ atividades da rodada
@rotas.get("/aluno/atividade")
def ver_atividade(aluno: AlunoAtual, db: Banco, missao: int | None = None) -> s.AtividadeSaida:
    """No modo carreira, `missao` escolhe a missão; sem ela, a primeira liberada ainda não entregue."""
    rodada = atividades.rodada_do_aluno(db, aluno, missao)
    return saidas.atividade(db, aluno, atividades.obter_pacote(db, aluno, rodada))


@rotas.get("/aluno/progresso")
def ver_progresso(aluno: AlunoAtual, db: Banco) -> s.ProgressoSaida:
    return saidas.progresso(db, aluno)


def _pacote_aberto(db: Banco, aluno: Aluno, missao: int | None = None) -> Pacote:
    """Trava a rodada até o fim da transação: nada entra depois que o professor fecha (ou encerra o prazo)."""
    _exigir_liga_ativa(aluno)
    carreira.exigir_semestre_aberto(aluno.clube.liga)
    pacote = atividades.obter_pacote(db, aluno, atividades.rodada_do_aluno(db, aluno, missao))
    rodada = atividades.rodada_do_aluno(db, aluno, pacote.rodada.numero, travar=True)
    if rodada.status is not StatusRodada.ABERTA:
        raise ErroApi("prazo_encerrado")
    return pacote


def _exigir_liga_ativa(aluno: Aluno) -> None:
    if aluno.clube.liga.status is not StatusLiga.ATIVA:
        raise ErroApi("rodada_nao_aberta")


@rotas.put("/aluno/decisao")
def tomar_decisao(dados: s.TomarDecisao, aluno: AlunoAtual, db: Banco, missao: int | None = None) -> s.AtividadeSaida:
    consumir("decisao", aluno.id, 60, 600)
    pacote = _pacote_aberto(db, aluno, missao)
    atividades.decidir(db, aluno, pacote, dados.escolha)
    db.commit()
    return saidas.atividade(db, aluno, pacote)


@rotas.put("/aluno/relatorio")
def escrever_relatorio(
    dados: s.EscreverRelatorio, aluno: AlunoAtual, db: Banco, missao: int | None = None
) -> s.AtividadeSaida:
    consumir("relatorio", aluno.id, 60, 600)
    pacote = _pacote_aberto(db, aluno, missao)
    atividades.escrever_relatorio(db, aluno, pacote.rodada, dados.texto)
    db.commit()
    return saidas.atividade(db, aluno, pacote)


@rotas.put("/aluno/relatorio/imagem")
def anexar_imagem(imagem: UploadFile, aluno: AlunoAtual, db: Banco, missao: int | None = None) -> s.AtividadeSaida:
    consumir("imagem", aluno.id, 20, 600)
    _exigir_liga_ativa(aluno)
    convertida = imagens.converter(imagem.file.read(imagens.MAX_BYTES + 1))
    pacote = _pacote_aberto(db, aluno, missao)
    atividades.trocar_imagem(db, aluno, pacote.rodada, convertida)
    db.commit()
    return saidas.atividade(db, aluno, pacote)


@rotas.delete("/aluno/relatorio/imagem")
def remover_imagem(aluno: AlunoAtual, db: Banco, missao: int | None = None) -> s.AtividadeSaida:
    pacote = _pacote_aberto(db, aluno, missao)
    atividades.trocar_imagem(db, aluno, pacote.rodada, None)
    db.commit()
    return saidas.atividade(db, aluno, pacote)


@rotas.get("/aluno/relatorios/{relatorio_id}/imagem")
def ver_imagem(relatorio_id: int, aluno: AlunoAtual, db: Banco) -> Response:
    relatorio = db.get(Relatorio, relatorio_id)
    if relatorio is None or relatorio.aluno_id != aluno.id:
        raise ErroApi("nao_encontrado")
    return saidas.responder_imagem(relatorio)


@rotas.get("/aluno/meus-dados")
def meus_dados(aluno: AlunoAtual, db: Banco) -> Response:
    """Cópia de tudo o que o jogo guarda sobre o aluno (direito de acesso da LGPD), em JSON.

    Fica de fora só o que serve para conferir respostas (gabaritos) e para pontuar a decisão, que não são dados
    sobre o aluno. As imagens dos relatórios são baixadas uma a uma na tela da rodada."""
    consumir("meus_dados", aluno.id, 10, 3600)
    clube, liga = aluno.clube, aluno.clube.liga
    pacotes = db.scalars(select(Pacote).where(Pacote.aluno_id == aluno.id).order_by(Pacote.id)).all()
    decisoes = {d.rodada_id: d for d in db.scalars(select(Decisao).where(Decisao.aluno_id == aluno.id))}
    relatorios = {r.rodada_id: r for r in db.scalars(select(Relatorio).where(Relatorio.aluno_id == aluno.id))}
    data = lambda d: d.isoformat() if d else None  # noqa: E731
    rodadas = []
    for pacote in pacotes:
        decisao, relatorio = decisoes.get(pacote.rodada_id), relatorios.get(pacote.rodada_id)
        rodadas.append(
            {
                "rodada": pacote.rodada.numero,
                "modulo": pacote.rodada.modulo,
                "tarefas": [
                    {
                        "codigo": t.codigo,
                        "titulo": t.titulo,
                        "xp": regras_xp.obtido(t.xp_maximo, t.melhor_fracao),
                        "dicas_vistas": t.dicas_vistas,
                        "envios": [
                            {"em": data(e.enviada_em), "resposta": e.resposta, "parte_do_xp": e.fracao}
                            for e in db.scalars(select(Entrega).where(Entrega.tarefa_id == t.id).order_by(Entrega.id))
                        ],
                    }
                    for t in pacote.tarefas
                ],
                "decisao": decisao.escolha if decisao else None,
                "relatorio": relatorio
                and {
                    "texto": relatorio.texto,
                    "tem_imagem": relatorio.tem_imagem,
                    "nota": relatorio.nota,
                    "comentario": relatorio.comentario,
                    "enviado_em": data(relatorio.enviado_em),
                },
            }
        )
    copia = {
        "gerado_em": data(agora()),
        "liga": liga.nome,
        "aluno": {
            "nome": aluno.nome,
            "entrou_em": data(aluno.entrou_em),
            "ultimo_acesso_em": data(aluno.ultimo_acesso_em),
        },
        "clube": {
            "nome": clube.nome,
            "cor_primaria": clube.cor_primaria,
            "cor_secundaria": clube.cor_secundaria,
            "escudo": clube.escudo,
        },
        "rodadas": rodadas,
        "observacao": "O PIN fica guardado só como hash (não dá para recuperá-lo). O token do Colab não é guardado.",
    }
    nome = f"liga-da-turma-meus-dados-{aluno.id}.json"
    return Response(
        json.dumps(copia, ensure_ascii=False, indent=2),
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{nome}"'},
    )


# ------------------------------------------------------------ modo carreira
@rotas.get("/aluno/carreira")
def ver_carreira(aluno: AlunoAtual, db: Banco) -> dict:
    """O estadual do aluno. Sem estado escolhido ainda, devolve os estados livres."""
    universo = carreira.buscar(db, aluno)
    if universo is None:
        livres = carreira.estados_livres(db, aluno.clube.liga)
        return {"universo": None, "estados_livres": [{"sigla": uf, "nome": ESTADOS[uf]} for uf in livres]}
    return {"universo": carreira.resumo(db, universo)}


@rotas.post("/aluno/carreira", status_code=201)
def escolher_estado(dados: s.EscolherEstado, aluno: AlunoAtual, db: Banco) -> dict:
    universo = carreira.criar(db, aluno.clube.liga, aluno, dados.estado)
    db.commit()
    return {"universo": carreira.resumo(db, universo)}


def _universo(db: Banco, aluno: Aluno, *, travar: bool = False):
    universo = carreira.buscar(db, aluno, travar=travar)
    if universo is None:
        raise ErroApi("sem_universo")
    return universo


@rotas.get("/aluno/carreira/jogos/{jogo_id}")
def ver_jogo_da_carreira(jogo_id: int, aluno: AlunoAtual, db: Banco) -> dict:
    return carreira.jogo(db, _universo(db, aluno), jogo_id)


@rotas.get("/aluno/carreira/clube")
def ver_gestao(aluno: AlunoAtual, db: Banco) -> dict:
    """Caixa, departamentos, elenco (sem a camada verdadeira) e extrato."""
    universo = _universo(db, aluno)
    return {
        "caixa": universo.caixa,
        "departamentos": economia.departamentos(universo),
        "elenco": mercado.elenco_publico(db, universo),
        "extrato": economia.extrato(db, universo),
        "scouting": scouting.listar(db, aluno.clube.liga, universo),
        "sequencia_scouting": scouting.sequencia(db, universo),
        "emprestimos": banco.do_universo(db, universo),
    }


@rotas.post("/aluno/carreira/emprestimos", status_code=201)
def pedir_emprestimo(dados: s.PedirEmprestimo, aluno: AlunoAtual, db: Banco) -> dict:
    _exigir_liga_ativa(aluno)
    consumir("emprestimo", aluno.id, 10, 3600)
    banco.pedir(db, _universo(db, aluno, travar=True), dados.valor, dados.justificativa)
    db.commit()
    return ver_gestao(aluno, db)


@rotas.post("/aluno/carreira/departamentos/{nome}")
def melhorar_departamento(nome: str, aluno: AlunoAtual, db: Banco) -> dict:
    _exigir_liga_ativa(aluno)
    economia.melhorar(db, _universo(db, aluno, travar=True), nome)
    db.commit()
    return ver_gestao(aluno, db)


@rotas.get("/aluno/carreira/mercado")
def ver_mercado(
    aluno: AlunoAtual,
    db: Banco,
    posicao: str | None = None,
    idade_maxima: int | None = None,
    valor_maximo: int | None = None,
    nome: str | None = None,
    ordem: str = "valor",
    decrescente: bool = True,
    pagina: int = 1,
) -> dict:
    universo = _universo(db, aluno)
    filtros = {"posicao": posicao, "idade_maxima": idade_maxima, "valor_maximo": valor_maximo, "nome": nome}
    lista = mercado.listar(
        db, aluno.clube.liga, universo, ordem=ordem, decrescente=decrescente, pagina=pagina, **filtros
    )
    return lista | {"caixa": universo.caixa}


@rotas.post("/aluno/carreira/mercado/{base_id}")
def contratar(base_id: int, aluno: AlunoAtual, db: Banco) -> dict:
    _exigir_liga_ativa(aluno)
    consumir("mercado", aluno.id, 60, 300)
    mercado.contratar(db, aluno.clube.liga, _universo(db, aluno, travar=True), base_id)
    db.commit()
    return ver_gestao(aluno, db)


@rotas.post("/aluno/carreira/elenco/{jogador_id}/vender")
def vender(jogador_id: int, aluno: AlunoAtual, db: Banco) -> dict:
    _exigir_liga_ativa(aluno)
    consumir("mercado", aluno.id, 60, 300)
    mercado.vender(db, _universo(db, aluno, travar=True), jogador_id)
    db.commit()
    return ver_gestao(aluno, db)


@rotas.get("/aluno/missoes")
def ver_missoes(aluno: AlunoAtual, db: Banco) -> list[dict]:
    """As missões liberadas, com a situação do aluno em cada uma."""
    return carreira.missoes_do_aluno(db, aluno)


@rotas.get("/aluno/carreira/novidades")
def ver_novidades(aluno: AlunoAtual, db: Banco) -> dict:
    return novidades.ver(db, aluno)


@rotas.post("/aluno/carreira/novidades/{aba}")
def marcar_novidade_vista(aba: str, aluno: AlunoAtual, db: Banco) -> dict:
    resposta = novidades.marcar_visto(db, aluno, aba)
    db.commit()
    return resposta


@rotas.get("/aluno/carreira/supercopa")
def ver_supercopa(aluno: AlunoAtual) -> dict:
    return supercopa.para_o_aluno(aluno.clube.liga, aluno.id)


@rotas.post("/aluno/carreira/festa")
def festa_da_torcida(dados: s.FestaDaTorcida, aluno: AlunoAtual, db: Banco) -> dict:
    """Missão 15: a festa de encerramento. Sem conteúdo da disciplina e sem XP: entregar é escolher."""
    _exigir_liga_ativa(aluno)
    universo = _universo(db, aluno, travar=True)
    carreira.festa(db, universo, dados.cor.upper(), dados.lema.strip())
    db.commit()
    return {"universo": carreira.resumo(db, universo)}

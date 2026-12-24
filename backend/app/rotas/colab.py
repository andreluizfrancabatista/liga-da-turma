"""Rotas usadas pela biblioteca `liga` (pasta cliente/), com o token do aluno.

Há notebooks abertos e bibliotecas já instaladas nas turmas: acrescente campos, mas não mude nem
remova os que existem. Se for inevitável, aumente VERSAO_MINIMA para a biblioteca pedir a atualização.
"""

import gzip
from typing import Annotated

import pandas as pd
from fastapi import APIRouter, Header, Response
from sqlalchemy import select

from app import esquemas as s
from app import estatisticas
from app.carreira import economia, mercado, scouting
from app.carreira import universo as carreira
from app.dependencias import AlunoColab, Banco
from app.erros import ErroApi
from app.limites import consumir
from app.modelos import Aluno, Pacote, StatusLiga, TabelaPacote
from app.rotas import saidas
from app.servicos import atividades
from app.servicos import xp as regras_xp

rotas = APIRouter(prefix="/colab")
VERSAO_MINIMA = 1


# Modo carreira: a biblioteca 1.2 manda a missão do notebook no cabeçalho X-Missao. Sem ele, vale a
# primeira missão liberada que o aluno ainda não entregou.
Missao = Annotated[int | None, Header(alias="X-Missao")]


def _pacote(db: Banco, aluno: Aluno, missao: int | None = None) -> Pacote:
    if aluno.clube.liga.status is not StatusLiga.ATIVA:
        raise ErroApi("rodada_nao_aberta")
    carreira.exigir_semestre_aberto(aluno.clube.liga)
    return atividades.obter_pacote(db, aluno, atividades.rodada_do_aluno(db, aluno, missao))


@rotas.get("/eu")
def eu(aluno: AlunoColab) -> dict:
    liga = aluno.clube.liga
    return {
        "clube": aluno.clube.nome,
        "liga": liga.nome,
        "status_liga": liga.status,
        "versao_minima": VERSAO_MINIMA,
    }


@rotas.get("/rodada")
def rodada(aluno: AlunoColab, db: Banco, missao: Missao = None) -> s.RodadaColab:
    pacote = _pacote(db, aluno, missao)
    tabelas = db.query(TabelaPacote).filter_by(pacote_id=pacote.id).order_by(TabelaPacote.nome)
    return s.RodadaColab(
        numero=pacote.rodada.numero,
        modulo=pacote.rodada.modulo,
        clube=aluno.clube.nome,
        tarefas=[s.TarefaColab(**saidas.tarefa(t), enunciado=t.enunciado) for t in pacote.tarefas],
        tabelas=[s.TabelaColab(nome=t.nome, **t.descricao) for t in tabelas],
    )


@rotas.get("/dados/{nome}")
def dados(
    nome: str, aluno: AlunoColab, db: Banco, accept_encoding: Annotated[str, Header()] = "", missao: Missao = None
) -> Response:
    tabela = db.get(TabelaPacote, (_pacote(db, aluno, missao).id, nome[:60]))
    if tabela is None:
        raise ErroApi("nao_encontrado")
    if "gzip" in accept_encoding:
        cabecalhos = {"Content-Encoding": "gzip", "Vary": "Accept-Encoding"}
        return Response(tabela.csv_gz, media_type="text/csv; charset=utf-8", headers=cabecalhos)
    return Response(gzip.decompress(tabela.csv_gz), media_type="text/csv; charset=utf-8")


@rotas.post("/dicas/{codigo}")
def dica(codigo: str, aluno: AlunoColab, db: Banco, missao: Missao = None) -> s.DicaSaida:
    texto, tarefa = atividades.proxima_dica(db, _pacote(db, aluno, missao), codigo)
    db.commit()
    return s.DicaSaida(dica=texto, numero=tarefa.dicas_vistas, total=len(tarefa.dicas))


@rotas.post("/entregas/{codigo}")
def entregar(
    codigo: str, dados: s.EnviarResposta, aluno: AlunoColab, db: Banco, missao: Missao = None
) -> s.ResultadoEntrega:
    consumir("entrega", aluno.id, 60, 300)
    pacote = _pacote(db, aluno, missao)
    atividades.rodada_do_aluno(db, aluno, pacote.rodada.numero if missao is None else missao, travar=True)
    ja_concluida = atividades.buscar_tarefa(db, pacote, codigo).concluida_em is not None
    tarefa, resultado = atividades.entregar(db, pacote, codigo, dados.resposta)
    db.flush()
    carreira.registrar_entrega(db, aluno, pacote)  # todas as tarefas enviadas: joga a rodada do estadual
    db.commit()
    evento = {"modulo": tarefa.modulo, "tarefa": tarefa.codigo}
    estatisticas.registrar("tarefa_enviada", evento)
    if resultado.correta and not ja_concluida:
        estatisticas.registrar("tarefa_correta", evento)
    return s.ResultadoEntrega(
        correta=resultado.correta,
        mensagem=resultado.mensagem,
        xp=regras_xp.obtido(tarefa.xp_maximo, tarefa.melhor_fracao),
        xp_maximo=tarefa.xp_maximo,
        ja_concluida=ja_concluida,
        decisao_liberada=not atividades.faltam_para_decidir(pacote),
    )


# ------------------------------------------------------------ modo carreira (acrescentado na biblioteca 1.1)
def _universo(db: Banco, aluno: Aluno, *, travar: bool = False):
    universo = carreira.buscar(db, aluno, travar=travar)
    if universo is None:
        raise ErroApi("sem_universo")
    return universo


@rotas.get("/carreira")
def ver_carreira(aluno: AlunoColab, db: Banco) -> dict:
    universo = _universo(db, aluno)
    return {
        "estado": universo.estado,
        "divisao": universo.divisao,
        "caixa": universo.caixa,
        "nivel_scouting": economia.nivel(universo, "scouting"),
        "nivel_efetivo": scouting.nivel_efetivo(db, universo),
        "sequencia": scouting.sequencia(db, universo),
        "limite_sem_analise": mercado.LIMITE_SEM_ANALISE,
        "tabelas": ["mercado", "temporadas", "elenco"],
    }


@rotas.get("/carreira/dados/{nome}")
def dados_da_carreira(
    nome: str, aluno: AlunoColab, db: Banco, accept_encoding: Annotated[str, Header()] = ""
) -> Response:
    consumir("dados-carreira", aluno.id, 120, 300)
    universo = _universo(db, aluno)
    if nome == "elenco":
        conteudo = scouting.csv(pd.DataFrame(mercado.elenco_publico(db, universo)))
    else:
        tabelas = scouting.tabelas(db, aluno.clube.liga, universo)
        if nome not in tabelas:
            raise ErroApi("nao_encontrado")
        conteudo = scouting.csv(tabelas[nome])
    if "gzip" in accept_encoding:
        cabecalhos = {"Content-Encoding": "gzip", "Vary": "Accept-Encoding"}
        return Response(gzip.compress(conteudo, mtime=0), media_type="text/csv; charset=utf-8", headers=cabecalhos)
    return Response(conteudo, media_type="text/csv; charset=utf-8")


@rotas.post("/carreira/scouting", status_code=201)
def enviar_scouting(dados: s.EnviarScouting, aluno: AlunoColab, db: Banco) -> dict:
    consumir("scouting", aluno.id, 30, 300)
    carreira.exigir_semestre_aberto(aluno.clube.liga)
    universo = _universo(db, aluno, travar=True)
    relatorio = scouting.enviar(db, aluno.clube.liga, universo, dados.alvos, dados.texto)
    # O primeiro relatório completa a tarefa de scouting da missão 1, que pode fechar a entrega dela
    for pacote in db.scalars(select(Pacote).where(Pacote.aluno_id == aluno.id)):
        carreira.registrar_entrega(db, aluno, pacote)
    db.commit()
    return {"id": relatorio.id, "alvos": relatorio.alvos, "sequencia": scouting.sequencia(db, universo)}

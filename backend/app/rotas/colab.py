"""Rotas usadas pela biblioteca `liga` (pasta cliente/), com o token do aluno.

Há notebooks abertos e bibliotecas já instaladas nas turmas: acrescente campos, mas não mude nem
remova os que existem. Se for inevitável, aumente VERSAO_MINIMA para a biblioteca pedir a atualização.
"""

import gzip
from typing import Annotated

from fastapi import APIRouter, Header, Response

from app import esquemas as s
from app import estatisticas
from app.carreira import universo as carreira
from app.dependencias import AlunoColab, Banco
from app.erros import ErroApi
from app.limites import consumir
from app.modelos import Aluno, Pacote, StatusLiga, TabelaPacote
from app.rotas import saidas
from app.servicos import atividades

rotas = APIRouter(prefix="/colab")
VERSAO_MINIMA = 1


def _pacote(db: Banco, aluno: Aluno) -> Pacote:
    if aluno.clube.liga.status is not StatusLiga.ATIVA:
        raise ErroApi("rodada_nao_aberta")
    return atividades.obter_pacote(db, aluno, atividades.rodada_aberta(db, aluno.clube.liga_id))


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
def rodada(aluno: AlunoColab, db: Banco) -> s.RodadaColab:
    pacote = _pacote(db, aluno)
    tabelas = db.query(TabelaPacote).filter_by(pacote_id=pacote.id).order_by(TabelaPacote.nome)
    return s.RodadaColab(
        numero=pacote.rodada.numero,
        modulo=pacote.rodada.modulo,
        clube=aluno.clube.nome,
        tarefas=[s.TarefaColab(**saidas.tarefa(t), enunciado=t.enunciado) for t in pacote.tarefas],
        tabelas=[s.TabelaColab(nome=t.nome, **t.descricao) for t in tabelas],
    )


@rotas.get("/dados/{nome}")
def dados(nome: str, aluno: AlunoColab, db: Banco, accept_encoding: Annotated[str, Header()] = "") -> Response:
    tabela = db.get(TabelaPacote, (_pacote(db, aluno).id, nome[:60]))
    if tabela is None:
        raise ErroApi("nao_encontrado")
    if "gzip" in accept_encoding:
        cabecalhos = {"Content-Encoding": "gzip", "Vary": "Accept-Encoding"}
        return Response(tabela.csv_gz, media_type="text/csv; charset=utf-8", headers=cabecalhos)
    return Response(gzip.decompress(tabela.csv_gz), media_type="text/csv; charset=utf-8")


@rotas.post("/dicas/{codigo}")
def dica(codigo: str, aluno: AlunoColab, db: Banco) -> s.DicaSaida:
    texto, tarefa = atividades.proxima_dica(db, _pacote(db, aluno), codigo)
    db.commit()
    return s.DicaSaida(dica=texto, numero=tarefa.dicas_vistas, total=len(tarefa.dicas))


@rotas.post("/entregas/{codigo}")
def entregar(codigo: str, dados: s.EnviarResposta, aluno: AlunoColab, db: Banco) -> s.ResultadoEntrega:
    consumir("entrega", aluno.id, 60, 300)
    pacote = _pacote(db, aluno)
    atividades.rodada_aberta(db, aluno.clube.liga_id, travar=True)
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
        xp=round(tarefa.xp_maximo * tarefa.melhor_fracao, 1),
        xp_maximo=tarefa.xp_maximo,
        ja_concluida=ja_concluida,
        decisao_liberada=not atividades.faltam_para_decidir(pacote),
    )

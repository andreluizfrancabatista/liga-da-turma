"""Quem está fazendo a requisição: professor, aluno (cookies) ou Colab (token)."""

from datetime import timedelta
from typing import Annotated

from fastapi import Cookie, Depends, Header, Request, Response
from sqlalchemy.orm import Session

from app.banco import sessao_banco
from app.config import obter_config
from app.erros import ErroApi
from app.limites import consumir
from app.modelos import Aluno, Liga, Professor, StatusLiga
from app.seguranca import agora, aluno_do_token, buscar_sessao
from app.servicos import ligas

COOKIE_PROFESSOR = "liga_professor"
COOKIE_ALUNO = "liga_aluno"

Banco = Annotated[Session, Depends(sessao_banco)]


def ip_cliente(request: Request) -> str:
    # O Nginx do container preenche X-Real-IP; a API não é acessível por outro caminho.
    return request.headers.get("x-real-ip") or (request.client.host if request.client else "desconhecido")


Ip = Annotated[str, Depends(ip_cliente)]


def definir_cookie(resposta: Response, nome: str, valor: str) -> None:
    config = obter_config()
    resposta.set_cookie(
        nome,
        valor,
        max_age=config.horas_sessao * 3600,
        path=config.caminho_base + "/",
        secure=config.cookie_seguro,
        httponly=True,
        samesite="strict",
    )


def apagar_cookie(resposta: Response, nome: str) -> None:
    resposta.delete_cookie(nome, path=obter_config().caminho_base + "/")


def professor_atual(db: Banco, liga_professor: Annotated[str | None, Cookie()] = None) -> Professor:
    sessao = buscar_sessao(db, liga_professor)
    professor = db.get(Professor, sessao.professor_id) if sessao and sessao.professor_id else None
    if professor is None or not professor.ativo:
        raise ErroApi("nao_autenticado")
    return professor


def _registrar_acesso(db: Session, aluno: Aluno) -> None:
    if aluno.ultimo_acesso_em is None or agora() - aluno.ultimo_acesso_em > timedelta(minutes=5):
        aluno.ultimo_acesso_em = agora()
        db.commit()


def aluno_atual(db: Banco, liga_aluno: Annotated[str | None, Cookie()] = None) -> Aluno:
    sessao = buscar_sessao(db, liga_aluno)
    aluno = db.get(Aluno, sessao.aluno_id) if sessao and sessao.aluno_id else None
    if aluno is None or aluno.clube.liga.status is StatusLiga.ARQUIVADA:
        raise ErroApi("nao_autenticado")
    _registrar_acesso(db, aluno)
    return aluno


def aluno_colab(db: Banco, ip: Ip, authorization: Annotated[str, Header()] = "") -> Aluno:
    tipo, _, token = authorization.partition(" ")
    aluno = aluno_do_token(db, token) if tipo.lower() == "bearer" else None
    if aluno is None or aluno.clube.liga.status is StatusLiga.ARQUIVADA:
        consumir("token-invalido-ip", ip, 100, 600)
        raise ErroApi("token_invalido")
    consumir("colab-aluno", aluno.id, 120, 60)
    _registrar_acesso(db, aluno)
    return aluno


ProfessorAtual = Annotated[Professor, Depends(professor_atual)]
AlunoAtual = Annotated[Aluno, Depends(aluno_atual)]
AlunoColab = Annotated[Aluno, Depends(aluno_colab)]


def _liga_do_professor(db: Session, professor: Professor, liga_id: int, travar: bool) -> Liga:
    liga = ligas.carregar(db, liga_id, travar=travar)
    # Liga de outro professor responde como inexistente
    if liga is None or liga.professor_id != professor.id:
        raise ErroApi("nao_encontrado")
    return liga


def liga_para_ler(liga_id: int, db: Banco, professor: ProfessorAtual) -> Liga:
    return _liga_do_professor(db, professor, liga_id, travar=False)


def liga_para_alterar(liga_id: int, db: Banco, professor: ProfessorAtual) -> Liga:
    return _liga_do_professor(db, professor, liga_id, travar=True)


LigaLeitura = Annotated[Liga, Depends(liga_para_ler)]
LigaAlteracao = Annotated[Liga, Depends(liga_para_alterar)]


def aluno_para_alterar(aluno_id: int, db: Banco, professor: ProfessorAtual) -> Aluno:
    aluno = db.get(Aluno, aluno_id)
    if aluno is None:
        raise ErroApi("nao_encontrado")
    _liga_do_professor(db, professor, aluno.clube.liga_id, travar=True)
    return aluno


AlunoAlteracao = Annotated[Aluno, Depends(aluno_para_alterar)]

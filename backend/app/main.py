import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.exceptions import HTTPException

from app.banco import nova_sessao
from app.config import obter_config
from app.dependencias import COOKIE_ALUNO, COOKIE_PROFESSOR, Banco
from app.erros import CODIGOS, ErroApi
from app.rotas import aluno, colab, professor
from app.servicos import limpeza

registro = logging.getLogger("liga")
config = obter_config()
em_desenvolvimento = config.ambiente == "desenvolvimento"


def _limpar() -> None:
    with nova_sessao() as db:
        limpeza.limpar(db)


async def _retencao() -> None:
    """Retenção automática: a cada 6 horas, enquanto a API estiver no ar."""
    while True:
        try:
            await run_in_threadpool(_limpar)
        except Exception:
            registro.exception("limpeza falhou")
        await asyncio.sleep(6 * 3600)


@asynccontextmanager
async def ciclo(_: FastAPI):
    tarefa = asyncio.create_task(_retencao()) if config.ambiente != "teste" else None
    yield
    if tarefa:
        tarefa.cancel()


# Sem CORS de propósito: o navegador só usa a API pela mesma origem, e o Colab chama pelo Python.
app = FastAPI(
    title="Liga da turma",
    lifespan=ciclo,
    docs_url=f"{config.prefixo_api}/docs" if em_desenvolvimento else None,
    redoc_url=None,
    openapi_url=f"{config.prefixo_api}/openapi.json" if em_desenvolvimento else None,
)


def _erro(codigo: str, detalhes: dict | None = None) -> JSONResponse:
    resposta = JSONResponse({"erro": codigo, "detalhes": detalhes or {}}, status_code=CODIGOS[codigo])
    if codigo == "muitas_tentativas" and detalhes:
        resposta.headers["Retry-After"] = str(detalhes["segundos"])
    return resposta


@app.middleware("http")
async def proteger(request: Request, seguinte):
    """Contra requisições forjadas por outros sites: alterações feitas com cookie exigem um cabeçalho próprio,
    que um formulário de outra origem não consegue enviar (além do SameSite=Strict)."""
    altera = request.method not in ("GET", "HEAD", "OPTIONS")
    usa_cookie = COOKIE_PROFESSOR in request.cookies or COOKIE_ALUNO in request.cookies
    if altera and usa_cookie and request.headers.get("x-liga") != "1":
        return _erro("requisicao_recusada")
    resposta = await seguinte(request)
    resposta.headers["Cache-Control"] = "no-store"
    return resposta


@app.exception_handler(ErroApi)
def erro_api(_: Request, erro: ErroApi):
    return _erro(erro.codigo, erro.detalhes)


@app.exception_handler(RequestValidationError)
def erro_validacao(_: Request, erro: RequestValidationError):
    # Devolve só os nomes dos campos: os valores recebidos podem conter PIN ou senha
    return _erro("dados_invalidos", {"campos": sorted({str(e["loc"][-1]) for e in erro.errors()})})


@app.exception_handler(HTTPException)
def erro_http(_: Request, erro: HTTPException):
    if erro.status_code in (404, 405):
        return _erro("nao_encontrado")
    return _erro("dados_invalidos")


@app.exception_handler(Exception)
def erro_interno(request: Request, erro: Exception):
    registro.error("erro em %s %s", request.method, request.url.path, exc_info=erro)
    return _erro("erro_interno")


@app.get(f"{config.prefixo_api}/saude")
def saude(db: Banco) -> dict:
    db.execute(text("SELECT 1"))
    return {"ok": True}


@app.get(f"{config.prefixo_api}/estatisticas")
def estatisticas() -> dict:
    """Configuração do Umami para o navegador. Sem website-id no .env, as estatísticas ficam desligadas."""
    if not config.umami_website_id:
        return {"website_id": None}
    return {
        "website_id": config.umami_website_id,
        "script": f"{config.umami_url}/script.js",
        "dominio": config.umami_dominio,
    }


app.include_router(professor.rotas, prefix=config.prefixo_api)
app.include_router(aluno.rotas, prefix=config.prefixo_api)
app.include_router(colab.rotas, prefix=config.prefixo_api)

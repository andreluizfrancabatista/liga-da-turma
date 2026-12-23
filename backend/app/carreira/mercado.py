"""Mercado: a base de 2.000 jogadores da turma, com contratação e venda em cada universo.

A base é a mesma para a turma toda (semente da liga); cada universo tem as suas transações: o mesmo
jogador pode ser contratado por todos os alunos, cada um no seu estadual.
"""

from functools import lru_cache

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.carreira import economia, jogadores
from app.erros import ErroApi
from app.modelos import Jogador, Liga, RelatorioScouting, Universo
from app.simulacao.sementes import derivar

POR_PAGINA = 50
LIMITE_SEM_ANALISE = 500_000  # acima disso, só com relatório de scouting que analise o jogador
ORDENS = {
    "valor": lambda a: a.valor,
    "reputacao": lambda a: a.reputacao,
    "idade": lambda a: a.jogador.idade,
    "nome": lambda a: a.jogador.nome,
}


@lru_cache(maxsize=8)
def _base(semente: str) -> tuple[jogadores.Atleta, ...]:
    return tuple(jogadores.gerar_base(semente))


def base(liga: Liga) -> tuple[jogadores.Atleta, ...]:
    return _base(derivar(liga.segredo, "carreira", "base"))


def buscar(liga: Liga, base_id: int) -> jogadores.Atleta:
    lista = base(liga)
    if not 1 <= base_id <= len(lista):
        raise ErroApi("nao_encontrado")
    return lista[base_id - 1]


def elenco(db: Session, universo: Universo) -> list[Jogador]:
    consulta = select(Jogador).where(Jogador.clube_id == universo.aluno.clube_id).order_by(Jogador.id)
    return list(db.scalars(consulta))


def listar(
    db: Session,
    liga: Liga,
    universo: Universo,
    *,
    posicao: str | None = None,
    idade_maxima: int | None = None,
    valor_maximo: int | None = None,
    nome: str | None = None,
    ordem: str = "valor",
    decrescente: bool = True,
    pagina: int = 1,
) -> dict:
    contratados = {j.base_id for j in elenco(db, universo) if j.base_id}
    vistos = analisados(db, universo)
    lista = [a for a in base(liga) if a.jogador.id not in contratados]
    if posicao:
        lista = [a for a in lista if a.jogador.posicao == posicao]
    if idade_maxima:
        lista = [a for a in lista if a.jogador.idade <= idade_maxima]
    if valor_maximo:
        lista = [a for a in lista if a.valor <= valor_maximo]
    if nome:
        lista = [a for a in lista if nome.casefold() in a.jogador.nome.casefold()]
    lista.sort(key=ORDENS.get(ordem, ORDENS["valor"]), reverse=decrescente)
    inicio = (max(1, pagina) - 1) * POR_PAGINA
    return {
        "total": len(lista),
        "pagina": max(1, pagina),
        "por_pagina": POR_PAGINA,
        "limite_sem_analise": LIMITE_SEM_ANALISE,
        "jogadores": [a.publico() | {"analisado": a.jogador.id in vistos} for a in lista[inicio : inicio + POR_PAGINA]],
    }


def analisados(db: Session, universo: Universo) -> set[int]:
    consulta = select(RelatorioScouting.alvos).where(RelatorioScouting.universo_id == universo.id)
    return {a for alvos in db.scalars(consulta) for a in alvos}


def contratar(db: Session, liga: Liga, universo: Universo, base_id: int) -> Jogador:
    atleta = buscar(liga, base_id)
    atual = elenco(db, universo)
    if any(j.base_id == base_id for j in atual):
        raise ErroApi("ja_contratado")
    if len(atual) >= economia.ELENCO_MAXIMO:
        raise ErroApi("elenco_cheio")
    if atleta.valor > LIMITE_SEM_ANALISE and base_id not in analisados(db, universo):
        raise ErroApi("sem_analise")
    if universo.caixa < atleta.valor:
        raise ErroApi("caixa_insuficiente")
    j = atleta.jogador
    novo = economia.registro(
        universo.aluno.clube_id, j, origem="mercado", valor=atleta.valor, salario=atleta.salario,
        potencial=atleta.potencial, base_id=base_id,
    )  # fmt: skip
    novo.numero = economia.numero_livre(atual)
    db.add(novo)
    economia.lancar(db, universo, "contratacao", -atleta.valor, f"Contratação de {j.nome}")
    db.flush()
    return novo


def vender(db: Session, universo: Universo, jogador_id: int) -> int:
    atual = elenco(db, universo)
    jogador = next((j for j in atual if j.id == jogador_id), None)
    if jogador is None:
        raise ErroApi("nao_encontrado")
    if len(atual) <= economia.ELENCO_MINIMO:
        raise ErroApi("elenco_minimo")
    goleiros = sum(j.posicao == "GOL" for j in atual)
    if jogador.posicao == "GOL" and goleiros <= economia.GOLEIROS_MINIMO:
        raise ErroApi("elenco_minimo")
    recebe = round(int(jogador.valor or 0) * 0.5, -3)
    economia.lancar(db, universo, "venda", recebe, f"Venda de {jogador.nome}")
    db.delete(jogador)
    db.flush()
    return recebe


def elenco_publico(db: Session, universo: Universo) -> list[dict]:
    """O elenco como o aluno vê: sem atributos nem nota verdadeira."""
    ordem = list(jogadores.COMPOSICAO_ELENCO)
    return [
        {
            "id": j.id,
            "numero": j.numero,
            "nome": j.nome,
            "posicao": j.posicao,
            "idade": j.idade,
            "origem": j.origem,
            "valor": j.valor,
            "salario": j.salario,
            "fora_por": j.fora_por,
            "base_id": j.base_id,
        }  # fmt: skip
        for j in sorted(elenco(db, universo), key=lambda j: (ordem.index(j.posicao), j.numero))
    ]

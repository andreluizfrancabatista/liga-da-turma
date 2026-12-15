"""Validação de nomes de clubes e alunos: normalização, palavras ofensivas e clubes reais."""

import re
import unicodedata

from app.dados.palavras import CLUBES_REAIS, PALAVRAS_INTEIRAS, TRECHOS
from app.erros import ErroApi

_TROCAS = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s", "!": "i"})
_GENERICAS = {"fc", "ec", "sc", "ac", "cf", "clube", "futebol", "esporte", "esportivo", "de", "f", "c", "e", "s", "a"}


def sem_acentos(texto: str) -> str:
    decomposto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in decomposto if not unicodedata.combining(c)).casefold()


def chave(nome: str) -> str:
    """Forma usada para comparar nomes: 'Trovão  Azul' e 'trovao azul' são o mesmo clube."""
    return " ".join(re.sub(r"[^a-z0-9]+", " ", sem_acentos(nome)).split())


def limpar(nome: str, *, maximo: int, minimo: int = 3) -> str:
    nome = " ".join(unicodedata.normalize("NFC", nome).split())
    if not minimo <= len(nome) <= maximo:
        raise ErroApi("nome_invalido", minimo=minimo, maximo=maximo)
    if any(unicodedata.category(c).startswith("C") for c in nome) or len(chave(nome)) < 2:
        raise ErroApi("nome_invalido", minimo=minimo, maximo=maximo)
    return nome


def ofensivo(nome: str) -> bool:
    simples = sem_acentos(nome)
    for forma in (simples, simples.translate(_TROCAS)):
        palavras = re.findall(r"[a-z]+", forma)
        # Letras repetidas ("merdaaa") contam como uma só
        candidatas = set(palavras) | {re.sub(r"(.)\1+", r"\1", p) for p in palavras}
        if candidatas & PALAVRAS_INTEIRAS:
            return True
        if any(trecho in p for p in candidatas for trecho in TRECHOS):
            return True
        # Letras separadas ("p u t a")
        soltas = "".join(p for p in palavras if len(p) == 1)
        if soltas in PALAVRAS_INTEIRAS or any(t in soltas for t in TRECHOS):
            return True
    return False


def clube_real(nome: str) -> bool:
    nucleo = " ".join(p for p in chave(nome).split() if p not in _GENERICAS)
    return nucleo in CLUBES_REAIS or chave(nome) in CLUBES_REAIS


def validar_nome_clube(nome: str) -> str:
    nome = limpar(nome, maximo=30)
    if ofensivo(nome):
        raise ErroApi("nome_ofensivo")
    if clube_real(nome):
        raise ErroApi("nome_clube_real")
    return nome

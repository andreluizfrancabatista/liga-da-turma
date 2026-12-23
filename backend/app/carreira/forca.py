"""Nota de cada jogador, força do time e gols esperados.

A força nunca decide a posição na tabela (isso é do XP): ela decide placares, quem marca e por quanto.
"""

import math

from app.simulacao.elenco import Jogador
from app.simulacao.motor import FORMACAO_PADRAO

K = 0.09  # quanto 1 ponto de diferença de força muda os gols esperados
TETO = 1.2  # limite do efeito, para os placares continuarem plausíveis
MANDO = 0.1
GOLS_MEDIOS = 1.3


def nota(j: Jogador) -> float:
    """Qualidade do jogador na posição dele, de 0 a 100 (mesma conta do técnico auxiliar, sem o cansaço)."""
    a = j.atributos
    return {
        "GOL": a["goleiro"],
        "ZAG": 0.7 * a["marcacao"] + 0.3 * a["passe"],
        "LAT": 0.4 * a["marcacao"] + 0.3 * a["velocidade"] + 0.3 * a["passe"],
        "VOL": 0.6 * a["marcacao"] + 0.4 * a["passe"],
        "MEI": 0.6 * a["passe"] + 0.4 * a["finalizacao"],
        "ATA": 0.7 * a["finalizacao"] + 0.3 * a["velocidade"],
    }[j.posicao]


def titulares(jogadores: list[Jogador]) -> list[Jogador]:
    """Os melhores aptos por posição, na formação padrão; faltando gente, completa com os melhores de linha."""
    aptos = sorted((j for j in jogadores if j.fora_por == 0), key=nota, reverse=True)
    onze: list[Jogador] = []
    for posicao, vagas in FORMACAO_PADRAO.items():
        onze += [j for j in aptos if j.posicao == posicao][:vagas]
    resto = [j for j in aptos if j not in onze and j.posicao != "GOL"]
    return onze + resto[: 11 - len(onze)]


def forca_time(jogadores: list[Jogador]) -> float:
    onze = titulares(jogadores)
    return sum(nota(j) for j in onze) / len(onze) if onze else 0.0


def gols_esperados(forca_mandante: float, forca_visitante: float) -> tuple[float, float]:
    v = TETO * math.tanh(K * (forca_mandante - forca_visitante) / TETO) + MANDO
    return GOLS_MEDIOS * math.exp(v), GOLS_MEDIOS * math.exp(-v)

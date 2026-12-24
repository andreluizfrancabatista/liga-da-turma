"""Gera as rodadas de um estadual: placares plausíveis que deixam o clube do aluno na posição do XP.

Uma fase tem 8 clubes em turno e returno (14 jornadas). Cada missão entregue dispara uma rodada, com
2, 3, 3, 3 e 3 jornadas. O clube do aluno é sempre o índice 0.

Como funciona uma rodada:
1. Lista todos os resultados possíveis (vitória, empate ou derrota) dos jogos da rodada: até 3^12.
2. Fica com os que põem o aluno na posição-alvo só pelos pontos, sem depender de desempate.
3. Sorteia um deles, com peso pela chance de cada resultado (a força dos elencos) e preferindo tabelas
   equilibradas, para que qualquer posição ainda seja alcançável na última rodada.
4. Sorteia os placares coerentes com esses resultados.
A posição tem de ser a do XP sempre que der; se a posição-alvo for impossível, fica a mais próxima.
(No jogo, cada jornada aparece para o aluno como uma "Rodada"; aqui, rodada é o grupo de jornadas de uma missão.)
"""

from dataclasses import dataclass, field

import numpy as np

from app.carreira.forca import gols_esperados
from app.simulacao.calendario import confrontos

CLUBES = 8
JORNADAS_POR_RODADA = (2, 3, 3, 3, 3)
JORNADAS = sum(JORNADAS_POR_RODADA)  # 14: turno e returno
# Diferença máxima de pontos entre o 1º e o 8º ao fim de cada rodada (menos a última). Mais apertada
# perto do fim: antes da última rodada (3 jornadas, até 9 pontos), qualquer posição ainda é alcançável.
EQUILIBRIO = (6, 6, 6, 4)
CUSTO_DESEQUILIBRIO = 3.0  # quanto pesa cada ponto acima do equilíbrio
MAX_GOLS_JOGO = 8
VITORIA, EMPATE, DERROTA = 0, 1, 2  # do ponto de vista do mandante


@dataclass
class Tabela:
    pontos: np.ndarray = field(default_factory=lambda: np.zeros(CLUBES, int))
    vitorias: np.ndarray = field(default_factory=lambda: np.zeros(CLUBES, int))
    gols_pro: np.ndarray = field(default_factory=lambda: np.zeros(CLUBES, int))
    gols_contra: np.ndarray = field(default_factory=lambda: np.zeros(CLUBES, int))
    jornadas: int = 0

    def copiar(self) -> "Tabela":
        return Tabela(
            self.pontos.copy(), self.vitorias.copy(), self.gols_pro.copy(), self.gols_contra.copy(), self.jornadas
        )

    def registrar(self, mandante: int, visitante: int, gm: int, gv: int) -> None:
        self.gols_pro[mandante] += gm
        self.gols_contra[mandante] += gv
        self.gols_pro[visitante] += gv
        self.gols_contra[visitante] += gm
        if gm > gv:
            self.pontos[mandante] += 3
            self.vitorias[mandante] += 1
        elif gv > gm:
            self.pontos[visitante] += 3
            self.vitorias[visitante] += 1
        else:
            self.pontos[mandante] += 1
            self.pontos[visitante] += 1

    def ordem(self) -> list[int]:
        """Clubes do 1º ao 8º: pontos, vitórias, saldo, gols pró e, por fim, o índice."""
        saldo = self.gols_pro - self.gols_contra
        return sorted(
            range(CLUBES), key=lambda c: (-self.pontos[c], -self.vitorias[c], -saldo[c], -self.gols_pro[c], c)
        )

    def posicao(self, clube: int = 0) -> int:
        return self.ordem().index(clube) + 1


@dataclass
class Jogo:
    jornada: int
    mandante: int
    visitante: int
    gols_mandante: int
    gols_visitante: int


def jogos_da_rodada(rodada: int) -> list[tuple[int, int, int]]:
    """(jornada, mandante, visitante) da rodada (a primeira é 0)."""
    inicio = sum(JORNADAS_POR_RODADA[:rodada])
    return [
        (j, m, v) for j in range(inicio + 1, inicio + JORNADAS_POR_RODADA[rodada] + 1) for m, v in confrontos(CLUBES, j)
    ]


def _chances(forca_m: float, forca_v: float, maximo: int = 12) -> np.ndarray:
    """Probabilidades de vitória, empate e derrota do mandante, pelo modelo de Poisson."""
    lm, lv = gols_esperados(forca_m, forca_v)
    k = np.arange(maximo + 1)
    fat = np.cumprod(np.concatenate([[1], np.arange(1, maximo + 1)]))
    pm, pv = np.exp(-lm) * lm**k / fat, np.exp(-lv) * lv**k / fat
    conjunta = np.outer(pm, pv)
    p = np.array([np.tril(conjunta, -1).sum(), np.trace(conjunta), np.triu(conjunta, 1).sum()])
    return p / p.sum()


def _placar(rng: np.random.Generator, forca_m: float, forca_v: float, resultado: int) -> tuple[int, int]:
    lm, lv = gols_esperados(forca_m, forca_v)
    for _ in range(500):
        gm, gv = int(rng.poisson(lm)), int(rng.poisson(lv))
        if (gm > gv, gm == gv, gm < gv)[resultado] and gm + gv <= MAX_GOLS_JOGO:
            return gm, gv
    return {VITORIA: (1, 0), EMPATE: (0, 0), DERROTA: (0, 1)}[resultado]


def gerar_rodada(
    rng: np.random.Generator, tabela: Tabela, rodada: int, forcas: list[float], alvo: int
) -> tuple[list[Jogo], Tabela]:
    """Joga a rodada e devolve os jogos e a nova tabela. `forcas[c]` é a força do clube c."""
    jogos = jogos_da_rodada(rodada)
    n = len(jogos)
    ultima = rodada == len(JORNADAS_POR_RODADA) - 1

    # Todos os resultados possíveis: cada linha é uma combinação, cada coluna um jogo (dígitos em base 3)
    combinacoes = ((np.arange(3**n, dtype=np.int32)[:, None] // 3 ** np.arange(n, dtype=np.int32)) % 3).astype(np.int8)
    pontos = np.tile(tabela.pontos.astype(np.int16), (len(combinacoes), 1))
    log_chance = np.zeros(len(combinacoes))
    for g, (_, m, v) in enumerate(jogos):
        r = combinacoes[:, g]
        pontos[:, m] += np.where(r == VITORIA, 3, np.where(r == EMPATE, 1, 0))
        pontos[:, v] += np.where(r == DERROTA, 3, np.where(r == EMPATE, 1, 0))
        log_chance += np.log(_chances(forcas[m], forcas[v]))[r]

    acima = (pontos[:, 1:] > pontos[:, :1]).sum(axis=1)
    empatados = (pontos[:, 1:] == pontos[:, :1]).sum(axis=1)
    # Sem empate em pontos com o aluno, a posição sai só dos pontos; com empate, depende do desempate
    distancia = np.abs(acima + 1 - alvo) + np.where(empatados == 0, 0.0, 0.5)
    # A posição do aluno é sempre a do XP (quando dá); entre as combinações que a respeitam, prefere tabelas compactas
    escolhidas = np.flatnonzero(distancia == distancia.min())
    if ultima:
        peso = log_chance[escolhidas]
    else:
        espalhamento = pontos[escolhidas].max(axis=1) - pontos[escolhidas].min(axis=1)
        custo = CUSTO_DESEQUILIBRIO * np.maximum(0, espalhamento - EQUILIBRIO[rodada])
        boas = custo <= custo.min() + 4  # descarta o que é muito pior que o melhor
        escolhidas, custo = escolhidas[boas], custo[boas]
        peso = log_chance[escolhidas] - custo
    peso = np.exp(peso - peso.max())
    linha = combinacoes[int(rng.choice(escolhidas, p=peso / peso.sum()))]
    exige_desempate = distancia[escolhidas].min() % 1 > 0

    # Com empate em pontos, quem decide é o desempate: sorteia placares de novo até acertar (ou desiste)
    for _ in range(200):
        nova = tabela.copiar()
        resultado = []
        for (jornada, m, v), r in zip(jogos, linha, strict=True):
            gm, gv = _placar(rng, forcas[m], forcas[v], int(r))
            nova.registrar(m, v, gm, gv)
            resultado.append(Jogo(jornada, m, v, gm, gv))
        if not exige_desempate or nova.posicao() == alvo:
            break
    nova.jornadas = tabela.jornadas + JORNADAS_POR_RODADA[rodada]
    return resultado, nova

"""Elencos fictícios. Todos os clubes têm a mesma média em cada atributo: a força de partida é igual."""

from dataclasses import dataclass

import numpy as np

from app.dados.jogadores import NOMES, SOBRENOMES

COMPOSICAO = {"GOL": 3, "ZAG": 5, "LAT": 4, "VOL": 3, "MEI": 4, "ATA": 5}
ATRIBUTOS = ("finalizacao", "passe", "marcacao", "velocidade", "resistencia", "goleiro")
MEDIAS = {
    #      fin pas mar vel res gol
    "GOL": (20, 48, 30, 45, 58, 72),
    "ZAG": (38, 55, 74, 58, 66, 15),
    "LAT": (46, 63, 64, 74, 74, 12),
    "VOL": (48, 68, 72, 61, 75, 12),
    "MEI": (63, 75, 52, 67, 69, 12),
    "ATA": (75, 60, 36, 76, 65, 12),
}
ALTURAS = {"GOL": 190, "ZAG": 187, "LAT": 176, "VOL": 180, "MEI": 177, "ATA": 181}
NUMEROS = {
    "GOL": [1, 12, 22], "ZAG": [3, 4, 13, 14, 23], "LAT": [2, 6, 16, 26], "VOL": [5, 8, 15],
    "MEI": [10, 18, 20, 25], "ATA": [7, 9, 11, 17, 19],
}  # fmt: skip
ESTILOS = ("posse", "contra_ataque", "bola_aerea", "pressao")


@dataclass
class Jogador:
    """Serve aos geradores e ao motor. `propensao` é oculta: é o que os modelos de lesão tentam descobrir."""

    id: int
    numero: int
    nome: str
    posicao: str
    idade: int
    altura_cm: int
    peso_kg: int
    pe: str
    atributos: dict[str, int]
    propensao: float
    carga: float = 0.0
    fora_por: int = 0  # partidas que ainda vai perder por lesão


@dataclass
class Time:
    id: int
    jogadores: list[Jogador]
    estilo: str
    faixa_fragil: int  # faixa de 15 minutos (0 a 5) em que sofre mais finalizações
    forca: float = 0.0


def gerar_jogadores(rng: np.random.Generator) -> list[Jogador]:
    posicoes = [p for p, n in COMPOSICAO.items() for _ in range(n)]
    numeros = [n for p in COMPOSICAO for n in NUMEROS[p]]
    nomes = rng.choice(len(NOMES), len(posicoes), replace=False)
    sobrenomes = rng.choice(len(SOBRENOMES), len(posicoes), replace=False)
    valores = np.array([MEDIAS[p] for p in posicoes], float)
    desvios = rng.normal(0, 7, valores.shape)
    valores = np.clip(valores + desvios - desvios.mean(axis=0), 5, 97).round().astype(int)

    jogadores = []
    for i, posicao in enumerate(posicoes):
        altura = int(np.clip(rng.normal(ALTURAS[posicao], 5), 163, 203))
        jogadores.append(
            Jogador(
                id=i,
                numero=numeros[i],
                nome=f"{NOMES[nomes[i]]} {SOBRENOMES[sobrenomes[i]]}",
                posicao=posicao,
                idade=int(np.clip(rng.gamma(9, 1.05) + 16.5, 17, 39)),
                altura_cm=altura,
                peso_kg=int(round(rng.normal(23.3, 1.1) * (altura / 100) ** 2)),
                pe=str(rng.choice(["direito", "esquerdo", "ambos"], p=[0.72, 0.23, 0.05])),
                atributos=dict(zip(ATRIBUTOS, map(int, valores[i]), strict=True)),
                propensao=round(float(rng.normal(0, 0.7)), 3),
            )
        )
    return jogadores


def gerar_perfil(rng: np.random.Generator) -> dict:
    """Características ocultas do clube, que as análises podem revelar."""
    return {"estilo": str(rng.choice(ESTILOS)), "faixa_fragil": int(rng.integers(6))}

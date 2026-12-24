"""Jogador e time no formato que o motor de partidas usa, e o perfil médio de cada posição."""

from dataclasses import dataclass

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

"""Simula uma partida: placar, linha do tempo e estatísticas coerentes entre si.

O número de finalizações segue uma Poisson e cada uma vira gol com a sua própria probabilidade (xG).
Por construção, os gols também seguem uma Poisson com a média definida em forca.py. Escalação, cartões
e substituições mudam QUEM participa dos lances, nunca a chance de cada clube: a vantagem vem só das
decisões e da forma.

A mesma semente com as mesmas entradas produz sempre a mesma partida. Ao mudar o resultado produzido
para uma semente, aumente VERSAO.
"""

import math
from dataclasses import dataclass

import numpy as np

from app.simulacao.elenco import Jogador, Time
from app.simulacao.forca import gols_esperados
from app.simulacao.sementes import gerador

VERSAO = 1
LADOS = ("mandante", "visitante")
FORMACAO_PADRAO = {"GOL": 1, "ZAG": 2, "LAT": 2, "VOL": 1, "MEI": 2, "ATA": 3}
MAX_SUBSTITUICOES = 5

# Peso de cada posição em cada tipo de lance
PESO_CHUTE = {"GOL": 0, "ZAG": 0.5, "LAT": 0.6, "VOL": 0.8, "MEI": 1.7, "ATA": 3.2}
PESO_PASSE = {"GOL": 0.6, "ZAG": 1.2, "LAT": 1.1, "VOL": 1.3, "MEI": 1.3, "ATA": 0.7}
PESO_ASSISTENCIA = {"GOL": 0.05, "ZAG": 0.4, "LAT": 1.3, "VOL": 0.9, "MEI": 2.4, "ATA": 1.5}
PESO_DESARME = {"GOL": 0.02, "ZAG": 1.5, "LAT": 1.3, "VOL": 1.8, "MEI": 0.9, "ATA": 0.4}
PESO_FALTA = {"GOL": 0.05, "ZAG": 1.3, "LAT": 1.1, "VOL": 1.6, "MEI": 1.0, "ATA": 0.9}
DISTANCIA_KM = {"GOL": 5.2, "ZAG": 9.6, "LAT": 10.9, "VOL": 11.2, "MEI": 11.0, "ATA": 10.2}

ORIGENS = ("jogada", "escanteio", "falta", "penalti")
XG_MEDIO = np.array([0.09, 0.08, 0.06, 0.76])
#                    posse, acerto de passe, faltas, desarmes, origem das finalizações
ESTILOS = {
    "posse": (6.0, 0.04, -2.0, -1.0, (0.850, 0.085, 0.050, 0.015)),
    "contra_ataque": (-6.0, -0.02, 0.0, 2.0, (0.855, 0.080, 0.050, 0.015)),
    "bola_aerea": (-2.0, -0.04, 1.0, 0.0, (0.645, 0.255, 0.085, 0.015)),
    "pressao": (2.0, 0.0, 3.0, 5.0, (0.805, 0.120, 0.060, 0.015)),
}
RITMO_FAIXAS = np.array([0.90, 0.95, 1.05, 1.00, 1.05, 1.15])
PESO_FAIXA_FRAGIL = 2.2


@dataclass
class Partida:
    gols: tuple[int, int]
    estatisticas: dict
    eventos: list[dict]
    carga: dict[int, float]  # nova carga de cada jogador
    fora_por: dict[int, int]  # partidas que cada jogador ainda vai perder


def _sortear(rng, jogadores: list[Jogador], pesos) -> Jogador:
    pesos = np.asarray(pesos, float)
    return jogadores[int(np.searchsorted(np.cumsum(pesos), rng.random() * pesos.sum(), side="right"))]


def _nota_tecnico(rng, j: Jogador) -> float:
    """Como o técnico auxiliar escala quando o aluno não decide: qualidade, menos o cansaço."""
    a = j.atributos
    qualidade = {
        "GOL": a["goleiro"],
        "ZAG": 0.7 * a["marcacao"] + 0.3 * a["passe"],
        "LAT": 0.4 * a["marcacao"] + 0.3 * a["velocidade"] + 0.3 * a["passe"],
        "VOL": 0.6 * a["marcacao"] + 0.4 * a["passe"],
        "MEI": 0.6 * a["passe"] + 0.4 * a["finalizacao"],
        "ATA": 0.7 * a["finalizacao"] + 0.3 * a["velocidade"],
    }[j.posicao]
    return qualidade - 9 * max(0.0, j.carga - 1.6) + rng.normal(0, 3)


def escalar(rng, time: Time) -> tuple[list[Jogador], list[Jogador]]:
    """Onze titulares e até nove reservas, sem os lesionados (salvo se não restar goleiro)."""
    aptos = [j for j in time.jogadores if j.fora_por == 0]
    if not any(j.posicao == "GOL" for j in aptos):
        aptos.append(min((j for j in time.jogadores if j.posicao == "GOL"), key=lambda j: j.fora_por))
    notas = {j.id: _nota_tecnico(rng, j) for j in aptos}
    ordem = sorted(aptos, key=lambda j: -notas[j.id])
    titulares: list[Jogador] = []
    for posicao, vagas in FORMACAO_PADRAO.items():
        titulares += [j for j in ordem if j.posicao == posicao][:vagas]
    restantes = [j for j in ordem if j not in titulares]
    # Faltou gente numa posição: completa com os melhores jogadores de linha
    for j in [j for j in restantes if j.posicao != "GOL"][: 11 - len(titulares)]:
        titulares.append(j)
        restantes.remove(j)
    goleiro = [j for j in restantes if j.posicao == "GOL"][:1]
    return titulares, goleiro + [j for j in restantes if j.posicao != "GOL"][:8]


def _minutos(rng, quantidade: int, faixa_fragil: int | None = None) -> np.ndarray:
    pesos = RITMO_FAIXAS.copy()
    if faixa_fragil is not None:
        pesos[faixa_fragil] *= PESO_FAIXA_FRAGIL
    faixas = rng.choice(6, quantidade, p=pesos / pesos.sum())
    return faixas * 15 + rng.integers(1, 16, quantidade)


def _risco_lesao(j: Jogador) -> float:
    return 1 / (1 + math.exp(-(-4.6 + j.propensao + 0.9 * (j.carga - 1.2) + 0.07 * (j.idade - 26))))


class _Lado:
    def __init__(self, rng, time: Time):
        self.time = time
        self.titulares, self.banco = escalar(rng, time)
        self.reservas = list(self.banco)
        self.campo = list(self.titulares)
        self.entrou = {j.id: 0 for j in self.titulares}
        self.saiu: dict[int, int] = {}
        self.substituicoes = 0
        self.numeros: dict[int, dict] = {j.id: dict.fromkeys(CONTADOS, 0) for j in self.titulares}
        self.total = dict.fromkeys(("escanteios", "impedimentos"), 0) | {"xg": 0.0}

    def tirar(self, j: Jogador, minuto: int) -> None:
        self.campo.remove(j)
        self.saiu[j.id] = minuto

    def por(self, rng, saiu: Jogador, minuto: int) -> Jogador | None:
        """Escolhe o reserva: da mesma posição, se houver; goleiro só entra no lugar de goleiro."""
        if self.substituicoes >= MAX_SUBSTITUICOES:
            return None
        opcoes = [j for j in self.reservas if j.posicao == saiu.posicao]
        if not opcoes and saiu.posicao != "GOL":
            opcoes = [j for j in self.reservas if j.posicao != "GOL"]
        if not opcoes:
            return None
        entra = opcoes[int(rng.integers(len(opcoes)))]
        self.reservas.remove(entra)
        self.campo.append(entra)
        self.entrou[entra.id] = minuto
        self.numeros[entra.id] = dict.fromkeys(CONTADOS, 0)
        self.substituicoes += 1
        return entra

    def minutos_de(self, j: Jogador) -> int:
        return self.saiu.get(j.id, 90) - self.entrou[j.id]


CONTADOS = (
    "gols", "assistencias", "finalizacoes", "no_alvo", "passes", "passes_certos", "desarmes", "faltas",
    "amarelos", "vermelhos", "defesas",
)  # fmt: skip


def simular(semente: str, mandante: Time, visitante: Time, gols_alvo: tuple[int, int] | None = None) -> Partida:
    """Com `gols_alvo`, o placar é esse (modo carreira): o motor só escolhe quais finalizações entram."""
    rng = gerador(semente)
    lados = [_Lado(rng, mandante), _Lado(rng, visitante)]
    esperados = gols_esperados(mandante.forca, visitante.forca)
    posse_casa = float(
        np.clip(rng.normal(51 + (ESTILOS[mandante.estilo][0] - ESTILOS[visitante.estilo][0]), 5), 25, 75)
    )
    posses = (round(posse_casa, 1), round(100 - posse_casa, 1))

    # 1) Roteiro: quando acontece cada lance, sem dizer ainda quem participa
    roteiro: list[tuple[int, float, int, str, object]] = []

    def marcar(minutos, lado: int, tipo: str, extras=None) -> None:
        for i, minuto in enumerate(minutos):
            roteiro.append((int(minuto), float(rng.random()), lado, tipo, extras[i] if extras else None))

    for i, lado in enumerate(lados):
        _, _, faltas, _, origens = ESTILOS[lado.time.estilo]
        rival = lados[1 - i].time
        chutes = int(rng.poisson(esperados[i] / float(np.dot(origens, XG_MEDIO))))
        if gols_alvo is not None:
            chutes = max(chutes, gols_alvo[i])
        minutos = _minutos(rng, chutes, rival.faixa_fragil)  # nesta ordem: a mesma semente dá o mesmo jogo
        tipos = [str(o) for o in rng.choice(ORIGENS, chutes, p=origens)]
        if gols_alvo is not None:
            entram = set(rng.choice(chutes, gols_alvo[i], replace=False).tolist()) if chutes else set()
            tipos = [(o, k in entram) for k, o in enumerate(tipos)]
        marcar(minutos, i, "finalizacao", tipos)
        marcar(_minutos(rng, int(rng.poisson(4.8))), i, "escanteio")
        marcar(_minutos(rng, int(rng.poisson(1.8))), i, "impedimento")
        marcar(_minutos(rng, int(rng.poisson(13 + faltas))), i, "falta")
        marcar(rng.integers(55, 87, int(rng.integers(3, 6))), i, "substituicao")
        lesionados = [j for j in lado.titulares if rng.random() < _risco_lesao(j) * (0.3 if j.posicao == "GOL" else 1)]
        marcar(rng.integers(8, 89, len(lesionados)), i, "lesao", lesionados)

    # 2) Os lances em ordem, com quem está em campo naquele minuto
    eventos: list[dict] = []
    gols = [0, 0]
    fora_por = {j.id: max(0, j.fora_por - 1) for lado in lados for j in lado.time.jogadores}

    def anotar(minuto: int, i: int, tipo: str, jogador: Jogador | None = None, **extras) -> None:
        evento = {"minuto": minuto, "tipo": tipo, "lado": LADOS[i]}
        if jogador is not None:
            evento["jogador_id"] = jogador.id
        eventos.append(evento | extras)

    def substituir(minuto: int, i: int, sai: Jogador) -> None:
        lados[i].tirar(sai, minuto)
        entra = lados[i].por(rng, sai, minuto)
        if entra:
            anotar(minuto, i, "substituicao", entra, saiu_id=sai.id)

    for minuto, _, i, tipo, extra in sorted(roteiro, key=lambda r: r[:2]):
        lado, rival = lados[i], lados[1 - i]
        if tipo == "finalizacao":
            _finalizacao(rng, minuto, i, extra, lado, rival, gols, anotar)
        elif tipo == "falta":
            autor = _sortear(rng, lado.campo, [PESO_FALTA[j.posicao] for j in lado.campo])
            n = lado.numeros[autor.id]
            n["faltas"] += 1
            anotar(minuto, i, "falta", autor)
            sorte = rng.random()
            if sorte < 0.004 or (sorte < 0.15 and n["amarelos"] == 1 and rng.random() < 0.5):
                n["vermelhos"] = 1
                anotar(minuto, i, "cartao_vermelho", autor)
                lado.tirar(autor, minuto)
            elif sorte < 0.15 and n["amarelos"] == 0:
                n["amarelos"] = 1
                anotar(minuto, i, "cartao_amarelo", autor)
        elif tipo == "lesao":
            if extra in lado.campo:
                fora_por[extra.id] = int(1 + rng.geometric(0.45))
                anotar(minuto, i, "lesao", extra, partidas_fora=fora_por[extra.id])
                substituir(minuto, i, extra)
        elif tipo == "substituicao":
            opcoes = [j for j in lado.campo if j.posicao != "GOL" and lado.entrou[j.id] == 0]
            if opcoes and lado.substituicoes < MAX_SUBSTITUICOES and any(r.posicao != "GOL" for r in lado.reservas):
                substituir(minuto, i, _sortear(rng, opcoes, [100 - j.atributos["resistencia"] for j in opcoes]))
        else:
            lado.total[tipo + "s"] += 1
            anotar(minuto, i, tipo)

    # 3) Números que não aparecem na linha do tempo
    estatisticas = {
        LADOS[i]: _fechar_numeros(rng, lado, posses[i], gols[i], gols[1 - i]) for i, lado in enumerate(lados)
    }
    carga = {}
    for lado in lados:
        for j in lado.time.jogadores:
            jogou = lado.minutos_de(j) / 90 if j.id in lado.numeros else 0
            carga[j.id] = round(0.6 * j.carga + jogou, 3)
    return Partida(tuple(gols), estatisticas, eventos, carga, fora_por)


def _finalizacao(rng, minuto, i, origem, lado: _Lado, rival: _Lado, gols, anotar) -> None:
    origem, forcado = origem if isinstance(origem, tuple) else (origem, None)
    xg = {
        "jogada": lambda: rng.beta(0.9, 9.1),
        "escanteio": lambda: rng.beta(1.0, 11.5),
        "falta": lambda: 0.06,
        "penalti": lambda: 0.76,
    }[origem]()
    gol = bool(rng.random() < xg) if forcado is None else forcado
    campo = lado.campo
    habilidade = np.array([j.atributos["finalizacao"] for j in campo], float)
    if origem == "penalti":
        autor = campo[int(np.argmax(habilidade))]
    else:
        # Quem finaliza bem aparece mais entre os gols do que entre as chances perdidas
        pesos = np.array([PESO_CHUTE[j.posicao] for j in campo]) * (habilidade / 60) ** (3 if gol else 1)
        autor = _sortear(rng, campo, pesos)
    n = lado.numeros[autor.id]
    n["finalizacoes"] += 1
    lado.total["xg"] += xg
    if gol:
        resultado = "gol"
        gols[i] += 1
        n["gols"] += 1
    else:
        resultado = str(rng.choice(["defendida", "para_fora", "bloqueada", "na_trave"], p=[0.31, 0.41, 0.26, 0.02]))
    if resultado in ("gol", "defendida"):
        n["no_alvo"] += 1
    extras = {"origem": origem, "resultado": resultado, "xg": round(float(xg), 3)}
    if origem == "penalti":
        extras["distancia_m"] = 11.0
    else:
        extras["distancia_m"] = round(float(np.clip(12 * (0.12 / max(xg, 0.004)) ** 0.4 + rng.normal(0, 2), 3, 40)), 1)
    if gol and origem != "penalti" and rng.random() < 0.72:
        outros = [j for j in campo if j is not autor]
        garcom = _sortear(rng, outros, [PESO_ASSISTENCIA[j.posicao] * j.atributos["passe"] for j in outros])
        lado.numeros[garcom.id]["assistencias"] += 1
        extras["assistencia_id"] = garcom.id
    if resultado == "defendida":
        goleiros = [j for j in rival.campo if j.posicao == "GOL"]
        if goleiros:
            rival.numeros[goleiros[0].id]["defesas"] += 1
    anotar(minuto, i, "finalizacao", autor, **extras)


def _fechar_numeros(rng, lado: _Lado, posse: float, feitos: int, sofridos: int) -> dict:
    _, acerto, _, desarmes, _ = ESTILOS[lado.time.estilo]
    jogaram = [j for j in lado.time.jogadores if j.id in lado.numeros]
    minutos = np.array([lado.minutos_de(j) for j in jogaram], float)

    def repartir(total: int, pesos: dict, atributo: str) -> np.ndarray:
        p = np.array([pesos[j.posicao] * j.atributos[atributo] for j in jogaram]) * np.maximum(minutos, 0.5)
        return rng.multinomial(total, p / p.sum())

    passes = repartir(int(max(150, rng.normal(posse * 8.6, 35))), PESO_PASSE, "passe")
    tirados = repartir(int(rng.poisson(16 + desarmes)), PESO_DESARME, "marcacao")
    linhas = []
    for k, j in enumerate(jogaram):
        n = lado.numeros[j.id]
        n["passes"] = int(passes[k])
        taxa = np.clip(0.80 + acerto + (j.atributos["passe"] - 62) / 250 + rng.normal(0, 0.03), 0.4, 0.98)
        n["passes_certos"] = int(rng.binomial(n["passes"], taxa))
        n["desarmes"] = int(tirados[k])
        fracao = minutos[k] / 90
        distancia = (
            DISTANCIA_KM[j.posicao] * fracao * (1 + (j.atributos["resistencia"] - 68) / 300 + rng.normal(0, 0.04))
        )
        ritmo = 0.4 if j.posicao == "GOL" else j.atributos["velocidade"] / 4
        nota = (
            6.0 + 1.1 * n["gols"] + 0.6 * n["assistencias"] + 0.12 * n["no_alvo"] + 0.06 * n["desarmes"]
            + 0.12 * n["defesas"] - 0.25 * n["amarelos"] - 1.2 * n["vermelhos"]
            + (0.15 * (1.2 - sofridos) if j.posicao in ("GOL", "ZAG", "LAT") else 0)
            + 0.15 * np.sign(feitos - sofridos) + rng.normal(0, 0.35)
        )  # fmt: skip
        linhas.append(
            {
                "jogador_id": j.id,
                "posicao": j.posicao,
                "titular": lado.entrou[j.id] == 0,
                "minutos": int(minutos[k]),
                **n,
                "distancia_km": round(max(0.0, float(distancia)), 2),
                "sprints": int(rng.poisson(max(0.1, ritmo * fracao))),
                "nota": round(float(np.clip(nota, 3, 10)), 1),
            }
        )
    somar = ("finalizacoes", "no_alvo", "passes", "passes_certos", "desarmes", "faltas", "amarelos", "vermelhos")
    return {
        "posse": posse,
        "xg": round(lado.total["xg"], 2),
        "escanteios": lado.total["escanteios"],
        "impedimentos": lado.total["impedimentos"],
        **{campo: sum(linha[campo] for linha in linhas) for campo in somar},
        "distancia_km": round(sum(linha["distancia_km"] for linha in linhas), 1),
        "jogadores": linhas,
    }

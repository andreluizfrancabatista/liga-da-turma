"""Peças comuns dos geradores: o que eles recebem, o que devolvem e as tabelas tiradas das partidas."""

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from app.simulacao.elenco import Jogador

FAIXAS = ("1-15", "16-30", "31-45", "46-60", "61-75", "76-90")


class Indefinida(Exception):
    """Com estes dados a pergunta não tem resposta única. O sorteio tenta outra variação."""


@dataclass
class Contexto:
    rng: np.random.Generator
    clube_id: int
    adversario_id: int
    jogadores: list[Jogador]  # do próprio clube
    # Partidas do clube e do próximo adversário, da mais antiga à mais recente: temporada passada e liga
    partidas: list[dict]
    partidas_adversario: list[dict]
    nomes: dict[int, str]  # jogadores dos dois clubes


@dataclass
class Dados:
    tabelas: dict[str, pd.DataFrame]  # o que o aluno recebe
    oculto: dict = field(default_factory=dict)  # apoio para gabaritos e decisão; nunca sai do servidor


@dataclass
class Gabarito:
    """`valor` é a resposta certa. Com `aceitos`, qualquer uma serve (empates).

    `erros_comuns` são pares (resposta errada típica, explicação): se o aluno enviar uma delas,
    recebe a explicação no lugar da mensagem genérica. A explicação nunca revela a resposta.
    """

    valor: object = None
    aceitos: list | None = None
    textos: dict = field(default_factory=dict)
    erros_comuns: list[tuple[object, str]] = field(default_factory=list)


@dataclass
class Campo:
    """Uma escolha da decisão do clube. `valores` diz quanto vale cada opção e não é mostrado ao aluno."""

    id: str
    opcoes: list[tuple[str, str]]  # (identificador, rótulo)
    valores: dict[str, float]
    neutro: float  # valor do que o técnico auxiliar faria sem análise
    peso: float = 1.0
    maximo: int = 1


def faixa(minutos: pd.Series) -> pd.Series:
    return pd.cut(minutos, [0, 15, 30, 45, 60, 75, 90], labels=list(FAIXAS))


def mais_altos(serie: pd.Series) -> list:
    """Índices empatados no maior valor."""
    return [i.item() if hasattr(i, "item") else i for i in serie[serie == serie.max()].index]


# ------------------------------------------------------------ tabelas tiradas das partidas
def _lado(partida: dict, clube_id: int) -> str:
    return "mandante" if partida["mandante_id"] == clube_id else "visitante"


def atuacoes(partidas: list[dict], clube_id: int, nomes: dict[int, str]) -> pd.DataFrame:
    """Uma linha por jogador em cada partida do clube."""
    linhas = []
    for p in partidas:
        for j in p["estatisticas"][_lado(p, clube_id)]["jogadores"]:
            linhas.append(
                {
                    "temporada": p["temporada"],
                    "jornada": p["jornada"],
                    "jogador_id": j["jogador_id"],
                    "nome": nomes[j["jogador_id"]],
                    **{c: j[c] for c in ("posicao", "minutos", "gols", "finalizacoes", "passes", "desarmes")},
                    **{c: j[c] for c in ("distancia_km", "sprints", "nota")},
                }
            )
    tabela = pd.DataFrame(linhas)
    tabela.insert(0, "atuacao_id", range(1, len(tabela) + 1))
    return tabela


def finalizacoes(partidas: list[dict], clube_id: int, nomes: dict[int, str]) -> pd.DataFrame:
    """Uma linha por finalização nas partidas do clube, a favor e contra."""
    linhas = []
    for p in partidas:
        meu = _lado(p, clube_id)
        posicoes = {j["jogador_id"]: j["posicao"] for lado in p["estatisticas"].values() for j in lado["jogadores"]}
        for e in p["eventos"]:
            if e["tipo"] != "finalizacao":
                continue
            favor = e["lado"] == meu
            linhas.append(
                {
                    "jornada": p["jornada"],
                    "mando": "casa" if meu == "mandante" else "fora",
                    "sentido": "a favor" if favor else "contra",
                    "minuto": e["minuto"],
                    "jogador": nomes[e["jogador_id"]] if favor else "jogador rival",
                    "posicao": posicoes[e["jogador_id"]],
                    "origem": e["origem"],
                    "resultado": e["resultado"],
                    "distancia_m": e["distancia_m"],
                    "xg": e["xg"],
                }
            )
    tabela = pd.DataFrame(linhas)
    tabela.insert(0, "finalizacao_id", range(1, len(tabela) + 1))
    return tabela


# ------------------------------------------------------------ sujeira opcional
def sujar(tabela: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Sujeira que dá para desfazer por completo: o gabarito continua o da tabela limpa.

    Linhas repetidas, espaços e maiúsculas trocadas nos textos e vírgula decimal nos números quebrados.
    """
    suja = tabela.copy()
    for coluna in suja.columns:
        if pd.api.types.is_float_dtype(suja[coluna]):
            suja[coluna] = [("" if pd.isna(v) else str(v).replace(".", ",")) for v in suja[coluna]]
        elif not pd.api.types.is_numeric_dtype(suja[coluna]):
            sorte = rng.random(len(suja))
            suja[coluna] = [
                f" {v} " if s < 0.08 else v.upper() if s < 0.16 else v for v, s in zip(suja[coluna], sorte, strict=True)
            ]
    repetidas = suja.sample(max(3, len(suja) // 25), random_state=int(rng.integers(2**31)))
    return pd.concat([suja, repetidas]).sample(frac=1, random_state=int(rng.integers(2**31))).reset_index(drop=True)

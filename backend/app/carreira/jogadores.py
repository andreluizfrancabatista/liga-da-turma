"""Base de jogadores fictícios do mercado, a mesma para toda a turma.

Cada jogador tem três camadas:
- verdadeira: atributos, potencial e propensão a lesão (só o simulador vê);
- observada: idade, físico, pé e o histórico de temporadas, gerado dos atributos com ruído;
- reputação: nota pública que exagera gols e juventude. É ela que define o preço e o salário.

Como o preço segue a reputação, há jogadores caros e fracos e baratos e bons: quem analisa os dados
encontra os subvalorizados. A mesma semente gera sempre a mesma base.
"""

from dataclasses import dataclass, field

import numpy as np

from app.carreira.forca import nota
from app.dados.jogadores import NOMES, SOBRENOMES
from app.simulacao.elenco import ALTURAS, ATRIBUTOS, MEDIAS, Jogador
from app.simulacao.sementes import gerador

TAMANHO = 2000
TEMPORADAS = 3
JOGOS_TEMPORADA = 38
PROPORCAO = {"GOL": 0.10, "ZAG": 0.18, "LAT": 0.16, "VOL": 0.14, "MEI": 0.18, "ATA": 0.24}
# Atributos que mais pesam na nota de cada posição (recebem o nível do jogador por inteiro)
PRINCIPAIS = {
    "GOL": ("goleiro",),
    "ZAG": ("marcacao", "passe"),
    "LAT": ("marcacao", "velocidade", "passe"),
    "VOL": ("marcacao", "passe"),
    "MEI": ("passe", "finalizacao"),
    "ATA": ("finalizacao", "velocidade"),
}
GOLS_90 = {"GOL": 0.0, "ZAG": 0.05, "LAT": 0.06, "VOL": 0.08, "MEI": 0.22, "ATA": 0.48}
ASSIST_90 = {"GOL": 0.01, "ZAG": 0.03, "LAT": 0.12, "VOL": 0.09, "MEI": 0.24, "ATA": 0.16}
PASSES_90 = {"GOL": 28, "ZAG": 55, "LAT": 48, "VOL": 60, "MEI": 52, "ATA": 25}
DESARMES_90 = {"GOL": 0.1, "ZAG": 2.4, "LAT": 2.1, "VOL": 2.9, "MEI": 1.3, "ATA": 0.5}
PRECO_BASE = 90_000  # R$ por jogador de reputação 40
FATOR_PRECO = 1.11  # cada ponto de reputação multiplica o preço por 1,11
SALARIO = 0.03  # salário por missão jogada, como fração do valor de mercado


def preco(reputacao: float) -> int:
    """Valor de mercado em reais, arredondado para milhares."""
    return int(round(PRECO_BASE * FATOR_PRECO ** (reputacao - 40), -3))


@dataclass
class Atleta:
    jogador: Jogador  # camada verdadeira, no formato que o motor de partidas usa
    potencial: int
    historico: list[dict] = field(default_factory=list)  # da temporada mais antiga à mais recente
    reputacao: float = 0.0
    valor: int = 0
    salario: int = 0

    @property
    def nota(self) -> float:
        return nota(self.jogador)

    def publico(self) -> dict:
        """O que o aluno vê pela biblioteca no Colab: nada da camada verdadeira."""
        j = self.jogador
        return {
            "id": j.id,
            "nome": j.nome,
            "posicao": j.posicao,
            "idade": j.idade,
            "altura_cm": j.altura_cm,
            "peso_kg": j.peso_kg,
            "pe": j.pe,
            "reputacao": round(self.reputacao, 1),
            "valor": self.valor,
            "salario": self.salario,
            "historico": self.historico,
        }


def _historico(rng: np.random.Generator, j: Jogador, n: float) -> list[dict]:
    a = j.atributos
    temporadas = []
    for t in range(TEMPORADAS):
        # Os melhores jogam mais; os propensos a lesão perdem jogos
        lesoes = int(rng.poisson(0.6 * np.exp(j.propensao)))
        titularidade = float(np.clip(0.25 + (n - 35) / 50 + rng.normal(0, 0.12), 0.05, 0.97))
        jogos = int(np.clip(rng.binomial(JOGOS_TEMPORADA, titularidade) - 2 * lesoes, 0, JOGOS_TEMPORADA))
        minutos = int(jogos * np.clip(rng.normal(78, 8), 30, 90))
        noventas = minutos / 90
        fator_gol = (a["finalizacao"] / 65) ** 2.2
        fator_passe = a["passe"] / 65
        passes = int(rng.poisson(PASSES_90[j.posicao] * fator_passe * noventas))
        taxa = float(np.clip(0.78 + (a["passe"] - 62) / 250 + rng.normal(0, 0.02), 0.45, 0.96))
        temporadas.append(
            {
                "temporada": t + 1,
                "jogos": jogos,
                "minutos": minutos,
                "gols": int(rng.poisson(GOLS_90[j.posicao] * fator_gol * noventas)),
                "assistencias": int(rng.poisson(ASSIST_90[j.posicao] * fator_passe**2 * noventas)),
                "passes": passes,
                "passes_certos": int(rng.binomial(passes, taxa)),
                "desarmes": int(rng.poisson(DESARMES_90[j.posicao] * (a["marcacao"] / 65) * noventas)),
                "lesoes": lesoes,
            }
        )
    return temporadas


def _reputacao(rng: np.random.Generator, j: Jogador, n: float, historico: list[dict]) -> float:
    """Exagera gols (sem olhar os minutos) e juventude. É o erro que a análise de dados corrige."""
    ultima = historico[-1]
    gols_jogo = ultima["gols"] / max(ultima["jogos"], 1)
    esperado = GOLS_90[j.posicao] * 0.85
    vitrine = 14 * (gols_jogo - esperado) + 2.5 * min(ultima["gols"], 20) / 20 * (j.posicao in ("MEI", "ATA"))
    juventude = 0.5 * (25 - j.idade)
    bruta = n + vitrine + juventude + rng.normal(0, 3.5)
    if bruta > 85:  # comprime o topo em vez de cortar: os craques não ficam todos com o mesmo preço
        bruta = 85 + 10 * float(np.tanh((bruta - 85) / 10))
    return float(max(20.0, bruta))


# Nota de cada posição com nível 0 (o perfil médio de elenco.MEDIAS). O nível soma direto na nota.
NOTA_PERFIL = {"GOL": 72.0, "ZAG": 68.3, "LAT": 66.7, "VOL": 70.4, "MEI": 70.2, "ATA": 75.3}
COMPOSICAO_ELENCO = {"GOL": 2, "ZAG": 4, "LAT": 3, "VOL": 3, "MEI": 3, "ATA": 3}  # 18 jogadores
NUMEROS_ELENCO = {"GOL": [1, 12], "ZAG": [3, 4, 13, 14], "LAT": [2, 6, 16], "VOL": [5, 8, 15],
                  "MEI": [10, 18, 20], "ATA": [7, 9, 11]}  # fmt: skip


def gerar_jogador(rng: np.random.Generator, ident: int, posicao: str, nivel: float, nome: str) -> Jogador:
    """`nivel` desloca o perfil médio da posição: a nota fica perto de NOTA_PERFIL[posicao] + nivel."""
    valores = np.array(MEDIAS[posicao], float) + rng.normal(0, 6, len(ATRIBUTOS))
    for k, atributo in enumerate(ATRIBUTOS):
        valores[k] += nivel if atributo in PRINCIPAIS[posicao] else nivel / 2
    valores = np.clip(valores, 5, 97).round().astype(int)
    altura = int(np.clip(rng.normal(ALTURAS[posicao], 5), 163, 203))
    return Jogador(
        id=ident,
        numero=0,
        nome=nome,
        posicao=posicao,
        idade=int(np.clip(rng.gamma(9, 1.05) + 15.5, 17, 37)),
        altura_cm=altura,
        peso_kg=int(round(rng.normal(23.3, 1.1) * (altura / 100) ** 2)),
        pe=str(rng.choice(["direito", "esquerdo", "ambos"], p=[0.72, 0.23, 0.05])),
        atributos=dict(zip(ATRIBUTOS, map(int, valores), strict=True)),
        propensao=round(float(rng.normal(0, 0.7)), 3),
    )


def _nomes(rng: np.random.Generator, quantidade: int) -> list[str]:
    combinacoes = rng.choice(len(NOMES) * len(SOBRENOMES), quantidade, replace=False)
    return [f"{NOMES[n // len(SOBRENOMES)]} {SOBRENOMES[n % len(SOBRENOMES)]}" for n in combinacoes]


def gerar_elenco(rng: np.random.Generator, forca_alvo: float, primeiro_id: int = 1) -> list[Jogador]:
    """18 jogadores cujo time titular tem força perto de `forca_alvo` (clube inicial do aluno e clubes do jogo)."""
    posicoes = [p for p, n in COMPOSICAO_ELENCO.items() for _ in range(n)]
    numeros = [n for p in COMPOSICAO_ELENCO for n in NUMEROS_ELENCO[p]]
    nomes = _nomes(rng, len(posicoes))
    elenco = []
    for i, posicao in enumerate(posicoes):
        # Reservas um pouco piores que os titulares, como num elenco de verdade
        nivel = forca_alvo - NOTA_PERFIL[posicao] - 2 + rng.normal(0, 3)
        j = gerar_jogador(rng, primeiro_id + i, posicao, nivel, nomes[i])
        j.numero = numeros[i]
        elenco.append(j)
    return elenco


def gerar_base(semente: str, tamanho: int = TAMANHO) -> list[Atleta]:
    rng = gerador(semente)
    posicoes = rng.choice(list(PROPORCAO), tamanho, p=list(PROPORCAO.values()))
    nomes = _nomes(rng, tamanho)
    base = []
    for i, posicao in enumerate(posicoes):
        jogador = gerar_jogador(rng, i + 1, str(posicao), rng.normal(-20, 11), nomes[i])
        n = nota(jogador)
        crescimento = max(0.0, 27 - jogador.idade) * rng.uniform(0.6, 2.0)
        historico = _historico(rng, jogador, n)
        reputacao = _reputacao(rng, jogador, n, historico)
        valor = preco(reputacao)
        base.append(
            Atleta(
                jogador=jogador,
                potencial=int(min(97, round(n + crescimento))),
                historico=historico,
                reputacao=reputacao,
                valor=valor,
                salario=int(round(valor * SALARIO, -2)),
            )
        )
    return base

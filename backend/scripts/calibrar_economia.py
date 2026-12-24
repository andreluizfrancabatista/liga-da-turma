"""Calibração da economia do modo carreira: o caixa e a força do time ao longo das 15 missões, por perfil de aluno.

Usa as mesmas constantes e funções do jogo (preços, salários, bilheteria, departamentos, base de jogadores), mas
sem banco de dados: cada missão paga a entrega e a qualidade, joga a rodada (bilheteria menos salários) e o
"aluno" toma as decisões do seu perfil antes da missão seguinte.

Uso (dentro do container da API): python scripts/calibrar_economia.py [sementes] [opções]

Opções para testar outros valores sem mexer no jogo:
  --salario 0.03            salário por missão, como fração do valor
  --preco 1.5               multiplica o valor de todos os jogadores (compra, venda e salário)
  (sem opções, usa os valores do jogo)
  --bilheteria 60,110,...   bilheteria por missão de cada nível do estádio, em milhares
  --bots-seguem 3           bots da fase com força = máx(força da divisão, força do aluno - 3); -1 desliga
  --proposta                atalho antigo: salário 4% e bilheteria 100,250,450,700,1000
"""

import sys
from dataclasses import dataclass, field

import numpy as np

from app.carreira import economia, jogadores
from app.carreira.forca import forca_time, titulares
from app.carreira.universo import BOTS_ATRAS, FORCA_BOTS, FORCA_INICIAL
from app.simulacao.sementes import derivar, gerador

MISSOES = 15


def _opcao(nome, padrao):
    return sys.argv[sys.argv.index(nome) + 1] if nome in sys.argv else padrao


PROPOSTA = "--proposta" in sys.argv
SALARIO = float(_opcao("--salario", 0.04 if PROPOSTA else jogadores.SALARIO))
PRECO = float(_opcao("--preco", 1.0))
_bilheteria = _opcao("--bilheteria", "100,250,450,700,1000" if PROPOSTA else None)
BILHETERIA = (
    {n: int(v) * 1000 for n, v in enumerate(_bilheteria.split(","), start=1)} if _bilheteria else economia.BILHETERIA
)
BOTS_SEGUEM = float(_opcao("--bots-seguem", BOTS_ATRAS))  # negativo: bots com a força fixa da divisão
DIVISAO_POR_FASE = ("C", "B", "A")


@dataclass
class Clube:
    elenco: list  # (jogador do motor, valor, salário, idade)
    caixa: int = economia.CAIXA_INICIAL
    deps: dict = field(default_factory=lambda: dict.fromkeys(economia.DEPARTAMENTOS, 1))
    gastos: dict = field(default_factory=lambda: {"jogadores": 0, "departamentos": 0, "salarios": 0})
    negativo: int = 0  # missões terminadas com caixa negativo

    def forca(self) -> float:
        return forca_time([j for j, *_ in self.elenco]) + economia.BONUS_ANALISE[self.deps["analise"]]

    def folha(self) -> int:
        return sum(s for _, _, s, _ in self.elenco)


def clube_inicial(semente: str) -> Clube:
    rng = gerador(semente)
    elenco = []
    for r in economia.elenco_inicial(rng, 0, FORCA_INICIAL):
        r.fora_por = 0
        elenco.append((economia.jogadores_dataclass(r), r.valor * PRECO, round(r.valor * PRECO * SALARIO, -2), r.idade))
    return Clube(elenco)


def melhorar(c: Clube, dep: str, ate: int) -> bool:
    n = c.deps[dep]
    if n >= ate or n >= economia.NIVEL_MAXIMO:
        return False
    custo = economia.CUSTO_NIVEL[n + 1]
    if c.caixa < custo:
        return False
    c.caixa -= custo
    c.deps[dep] = n + 1
    c.gastos["departamentos"] += custo
    return True


def contratar_melhor(c: Clube, base: list, reserva: int, teto: int | None = None) -> bool:
    """Compra quem mais sobe a força do time titular, dentro do caixa (guardando `reserva`)."""
    if len(c.elenco) >= economia.ELENCO_MAXIMO:
        return False
    disponivel = c.caixa - reserva
    if teto is not None:
        disponivel = min(disponivel, teto)
    meus = {j.id for j, *_ in c.elenco}
    atual = forca_time([j for j, *_ in c.elenco])
    melhor, ganho = None, 0.05
    for a in base:
        valor = a.valor * PRECO
        if valor > disponivel or a.jogador.id in meus:
            continue
        novo = forca_time([j for j, *_ in c.elenco] + [a.jogador]) - atual
        if novo / max(valor, 1) * 1e6 > ganho:  # ganho de força por milhão
            melhor, ganho = a, novo / max(valor, 1) * 1e6
    if melhor is None:
        return False
    valor = melhor.valor * PRECO
    c.caixa -= valor
    c.gastos["jogadores"] += valor
    c.elenco.append((melhor.jogador, valor, round(valor * SALARIO, -2), melhor.jogador.idade))
    # Elenco cheio de reservas caros: vende o reserva mais caro que não é titular (metade do valor)
    if len(c.elenco) > 24:
        onze = {j.id for j in titulares([j for j, *_ in c.elenco])}
        reservas = [x for x in c.elenco if x[0].id not in onze and x[0].posicao != "GOL"]
        if reservas:
            caro = max(reservas, key=lambda x: x[1])
            c.elenco.remove(caro)
            c.caixa += round(caro[1] * 0.5, -3)
    return True


PERFIS = {
    "poupador (não gasta nada)": lambda c, base, m: None,
    "estádio primeiro": lambda c, base, m: melhorar(c, "estadio", 5),
    "contratador (sempre compra)": lambda c, base, m: [contratar_melhor(c, base, reserva=100_000) for _ in range(3)],
    "contratador só até R$ 500 mil (sem relatório de scouting)": lambda c, base, m: [
        contratar_melhor(c, base, reserva=100_000, teto=500_000) for _ in range(3)
    ],
    "equilibrado": lambda c, base, m: (
        melhorar(c, "analise", 3),
        melhorar(c, "treinamento", 3),
        melhorar(c, "estadio", 3),
        contratar_melhor(c, base, reserva=c.folha() * 3),
    ),
    "gasta tudo em departamentos": lambda c, base, m: [melhorar(c, d, 5) for d in economia.DEPARTAMENTOS],
}


def simular(perfil: str, qualidade: float, atrasos: float, semente: int) -> list[dict]:
    base = jogadores.gerar_base(derivar("calibracao", semente))
    c = clube_inicial(derivar("calibracao", "clube", semente))
    rng = np.random.default_rng(semente)
    linhas = []
    for m in range(1, MISSOES + 1):
        PERFIS[perfil](c, base, m)
        atrasada = rng.random() < atrasos
        fator = economia.FATOR_ATRASO if atrasada else 1.0
        if m < MISSOES:  # a festa não vale XP nem paga qualidade
            c.caixa += round(economia.PAGAMENTO_ENTREGA * fator)
            c.caixa += round(economia.PAGAMENTO_QUALIDADE * qualidade * fator, -3)
        else:
            c.caixa += round(economia.PAGAMENTO_ENTREGA * fator)
        c.caixa += BILHETERIA[c.deps["estadio"]]
        folha = c.folha()
        c.caixa -= folha
        c.gastos["salarios"] += folha
        c.negativo += c.caixa < 0
        divisao = DIVISAO_POR_FASE[(m - 1) // 5]
        bot = FORCA_BOTS[divisao] if BOTS_SEGUEM < 0 else max(FORCA_BOTS[divisao], c.forca() - BOTS_SEGUEM)
        linhas.append(
            {"missao": m, "caixa": c.caixa, "forca": c.forca(), "folha": folha, "bot": bot,
             "elenco": len(c.elenco), "deps": dict(c.deps), "gastos": dict(c.gastos), "negativo": c.negativo}
        )  # fmt: skip
    return linhas


def mi(v: float) -> str:
    return f"{v / 1e6:6.2f}"


def main() -> None:
    numeros = sys.argv[1:2] if len(sys.argv) > 1 and sys.argv[1].isdigit() else []
    sementes = range(int(numeros[0]) if numeros else 3)
    cenarios = [(p, 1.0, 0.0) for p in PERFIS] + [("contratador (sempre compra)", 0.6, 0.3), ("equilibrado", 0.6, 0.3)]
    print(f"Salário {SALARIO:.0%}, preços x{PRECO}, bilheteria {list(BILHETERIA.values())}, bots seguem: {BOTS_SEGUEM}")
    print("Valores em R$ milhões. Força: média dos titulares (+ bônus da análise). Bots: C 42, B 48, A 54.\n")
    for perfil, qualidade, atrasos in cenarios:
        resultados = [simular(perfil, qualidade, atrasos, s) for s in sementes]
        print(f"## {perfil} | qualidade {qualidade:.0%} | {atrasos:.0%} das entregas atrasadas")
        print(" missão | caixa  | força (bot) | folha/missão | elenco")
        for m in (1, 3, 5, 8, 10, 13, 15):
            linhas = [r[m - 1] for r in resultados]
            caixa = np.mean([x["caixa"] for x in linhas])
            forca = np.mean([x["forca"] for x in linhas])
            folha = np.mean([x["folha"] for x in linhas])
            elenco = np.mean([x["elenco"] for x in linhas])
            bot = np.mean([x["bot"] for x in linhas])
            print(f"   {m:2d}   | {mi(caixa)} | {forca:5.1f} ({bot:.0f})  |    {mi(folha)}    | {elenco:4.1f}")
        fim = [r[-1] for r in resultados]
        g = {k: np.mean([x["gastos"][k] for x in fim]) for k in fim[0]["gastos"]}
        print(
            f"   gastos no semestre: jogadores {mi(g['jogadores'])}, departamentos {mi(g['departamentos'])}, "
            f"salários {mi(g['salarios'])}; missões com caixa negativo: {np.mean([x['negativo'] for x in fim]):.1f}"
        )
        print(f"   departamentos no fim: {fim[0]['deps']}\n")  # fmt: skip


if __name__ == "__main__":
    main()

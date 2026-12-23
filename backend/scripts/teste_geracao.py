"""Teste do gerador de rodadas: com que frequência a posição final sai exata, por cenário.

Uso (dentro do container da API): python scripts/teste_geracao.py
"""

import numpy as np

from app.carreira import rodadas
from app.simulacao.sementes import derivar, gerador

CENARIOS = {
    "estável em 2º": [2] * 5,
    "melhora aos poucos": [6, 5, 4, 3, 2],
    "piora no fim": [1, 1, 2, 3, 4],
    "salto no fim: 1º para 5º": [1, 1, 1, 1, 5],
    "salto no fim: 8º para 1º": [8, 8, 8, 8, 1],
    "aleatório": None,
}


def main(n: int = 50) -> None:
    rng = np.random.default_rng(1)
    for nome, alvos in CENARIOS.items():
        exatas, espalhamento = 0, []
        for k in range(n):
            a = alvos or [int(x) for x in rng.integers(1, 9, 5)]
            forcas = [float(f) for f in rng.normal(50, 6, 8)]
            g, tabela = gerador(derivar("cenario", nome, k)), rodadas.Tabela()
            for r, alvo in enumerate(a):
                _, tabela = rodadas.gerar_rodada(g, tabela, r, forcas, alvo)
            exatas += tabela.posicao() == a[-1]
            espalhamento.append(int(tabela.pontos.max() - tabela.pontos.min()))
        print(f"{nome}: posição final exata em {100 * exatas / n:.1f}%; diferença 1º-8º {np.mean(espalhamento):.1f}")


if __name__ == "__main__":
    main()

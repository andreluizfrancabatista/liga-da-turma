"""Modo carreira, etapa 1: faixas, base de jogadores, força e gerador de rodadas com posição-alvo."""

import numpy as np
import pytest

from app.carreira import faixas, forca, jogadores, rodadas
from app.simulacao import motor
from app.simulacao.elenco import Time
from app.simulacao.sementes import derivar, gerador


# ------------------------------------------------------------ faixas
@pytest.mark.parametrize(
    ("pct", "lugar"),
    [(100, 1), (90, 1), (89.9, 2), (80, 2), (75, 3), (60, 4), (59.9, 5), (45, 6), (30, 7), (29.9, 8), (0, 8)],
)
def test_faixas(pct, lugar):
    assert faixas.posicao(pct) == lugar


def test_aproveitamento_e_acesso():
    assert faixas.aproveitamento(0, 0) == 0
    assert faixas.aproveitamento(14, 20) == 70
    assert faixas.aproveitamento(30, 20) == 100
    assert [faixas.sobe(p) for p in range(1, 9)] == [True] * 4 + [False] * 4
    assert faixas.aprovado(60) and not faixas.aprovado(59.9)


# ------------------------------------------------------------ base de jogadores
@pytest.fixture(scope="module")
def base():
    return jogadores.gerar_base(derivar("teste", "base"))


def test_base_deterministica_e_unica(base):
    outra = jogadores.gerar_base(derivar("teste", "base"))
    assert len(base) == jogadores.TAMANHO
    assert [a.publico() for a in base[:50]] == [a.publico() for a in outra[:50]]
    assert len({a.jogador.nome for a in base}) == len(base)
    assert len({a.jogador.id for a in base}) == len(base)


def test_base_vai_de_fraco_a_craque(base):
    notas = np.array([a.nota for a in base])
    assert notas.min() < 30 and notas.max() > 80
    assert 45 < np.median(notas) < 56


def test_publico_nao_revela_a_camada_verdadeira(base):
    dados = base[0].publico()
    assert not {"atributos", "potencial", "propensao", "nota"} & set(dados)
    assert len(dados["historico"]) == jogadores.TEMPORADAS


def test_reputacao_erra_e_o_preco_segue_a_reputacao(base):
    notas = np.array([a.nota for a in base])
    reputacoes = np.array([a.reputacao for a in base])
    assert 0.8 < np.corrcoef(notas, reputacoes)[0, 1] < 0.98  # parecida, mas não igual: há o que descobrir
    assert all(a.valor == jogadores.preco(a.reputacao) for a in base[:100])
    # Atacantes com muitos gols numa temporada ficam caros além do que valem
    atacantes = [a for a in base if a.jogador.posicao == "ATA"]
    gols = np.array([a.historico[-1]["gols"] / max(a.historico[-1]["jogos"], 1) for a in atacantes])
    erro = np.array([a.reputacao - a.nota for a in atacantes])
    assert np.corrcoef(gols, erro)[0, 1] > 0.2


def test_preco_dobra_a_cada_6_6_pontos():
    assert jogadores.preco(40) == 60_000
    assert 1.95 < jogadores.preco(56.6) / jogadores.preco(50) < 2.05


# ------------------------------------------------------------ força
def test_forca_do_time_e_gols_com_teto(base):
    goleiros = [a.jogador for a in base if a.jogador.posicao == "GOL"]
    linha = [a.jogador for a in base if a.jogador.posicao != "GOL"]
    elenco = goleiros[:2] + linha[:30]
    assert len(forca.titulares(elenco)) == 11
    assert sum(j.posicao == "GOL" for j in forca.titulares(elenco)) == 1
    iguais = forca.gols_esperados(50, 50)
    assert iguais[0] > iguais[1]  # mando
    muito, absurdo = forca.gols_esperados(80, 50), forca.gols_esperados(99, 20)
    assert absurdo[0] < 5 and absurdo[0] / muito[0] < 1.3  # o teto segura goleadas absurdas


# ------------------------------------------------------------ rodadas com posição-alvo
def test_calendario_da_fase():
    assert rodadas.JORNADAS == 14
    todos = [j for r in range(5) for j in rodadas.jogos_da_rodada(r)]
    assert len(todos) == 14 * 4
    pares = {(m, v) for _, m, v in todos}
    assert len(pares) == 56  # cada par se enfrenta duas vezes, uma em cada mando


def _fase(semente: str, alvos: list[int], forcas: list[float]) -> list[int]:
    rng = gerador(semente)
    tabela = rodadas.Tabela()
    posicoes = []
    for r, alvo in enumerate(alvos):
        _, tabela = rodadas.gerar_rodada(rng, tabela, r, forcas, alvo)
        posicoes.append(tabela.posicao())
    return posicoes


@pytest.mark.parametrize("inicio", range(1, 9))
@pytest.mark.parametrize("fim", range(1, 9))
def test_qualquer_salto_na_ultima_rodada_termina_na_posicao_exata(inicio, fim):
    forcas = [50.0, 47, 49, 50, 51, 52, 53, 55]
    posicoes = _fase(derivar("salto", inicio, fim), [inicio] * 4 + [fim], forcas)
    assert posicoes[-1] == fim


def test_alvos_aleatorios_e_elencos_desiguais():
    rng = np.random.default_rng(7)
    for k in range(40):
        alvos = [int(a) for a in rng.integers(1, 9, 5)]
        forcas = [float(rng.normal(55, 10))] + [float(f) for f in rng.normal(50, 6, 7)]
        posicoes = _fase(derivar("aleatorio", k), alvos, forcas)
        assert posicoes[-1] == alvos[-1]
        # Nas rodadas do meio, a posição fica perto do alvo
        assert np.mean(np.abs(np.array(posicoes[:-1]) - np.array(alvos[:-1]))) <= 1


def test_mesma_semente_mesmos_placares():
    forcas = [60.0, 50, 50, 50, 50, 50, 50, 50]
    a = rodadas.gerar_rodada(gerador(derivar("x", 1)), rodadas.Tabela(), 0, forcas, 3)[0]
    b = rodadas.gerar_rodada(gerador(derivar("x", 1)), rodadas.Tabela(), 0, forcas, 3)[0]
    assert a == b


def test_elenco_forte_chega_com_mais_folga():
    """A posição é a mesma; o elenco forte faz mais pontos e mais gols."""
    saldo = {}
    for nome, forca_aluno in (("forte", 70.0), ("fraco", 40.0)):
        total = 0
        for k in range(15):
            rng = gerador(derivar("folga", nome, k))
            tabela = rodadas.Tabela()
            for r in range(5):
                _, tabela = rodadas.gerar_rodada(rng, tabela, r, [forca_aluno] + [50.0] * 7, 4)
            assert tabela.posicao() == 4
            total += tabela.gols_pro[0] - tabela.gols_contra[0]
        saldo[nome] = total / 15
    assert saldo["forte"] > saldo["fraco"] + 5


def test_placares_plausiveis():
    rng = np.random.default_rng(3)
    gols = []
    for k in range(20):
        tabela = rodadas.Tabela()
        for r in range(5):
            jogos, tabela = rodadas.gerar_rodada(
                gerador(derivar("plaus", k, r)), tabela, r, [float(rng.normal(50, 8)) for _ in range(8)], 8 - r
            )
            gols += [j.gols_mandante + j.gols_visitante for j in jogos]
    assert 2 < np.mean(gols) < 3.6 and max(gols) <= 11


# ------------------------------------------------------------ motor com placar fixo
def test_motor_respeita_o_placar_do_gerador(base):
    def time(i, atletas):
        return Time(id=i, jogadores=[a.jogador for a in atletas], estilo="posse", faixa_fragil=2)

    gols = [a for a in base if a.jogador.posicao == "GOL"]
    linha = [a for a in base if a.jogador.posicao != "GOL"]
    casa, fora = time(1, gols[:2] + linha[:20]), time(2, gols[2:4] + linha[20:40])
    for alvo in [(0, 0), (3, 1), (0, 4), (6, 2)]:
        partida = motor.simular(derivar("placar", *alvo), casa, fora, gols_alvo=alvo)
        assert partida.gols == alvo
        marcados = [e for e in partida.eventos if e["tipo"] == "finalizacao" and e["resultado"] == "gol"]
        assert len(marcados) == sum(alvo)

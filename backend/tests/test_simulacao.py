from collections import Counter

import numpy as np
import pytest

from app.simulacao import calendario, elenco, forca, motor
from app.simulacao.sementes import derivar, gerador


def novo_time(i: int, estilo="posse", faixa=0) -> elenco.Time:
    jogadores = elenco.gerar_jogadores(gerador(derivar("teste", "time", i)))
    for j in jogadores:
        j.id += 100 * i
    return elenco.Time(id=i, jogadores=jogadores, estilo=estilo, faixa_fragil=faixa)


@pytest.fixture(scope="module")
def muitas():
    """4 mil partidas entre dois clubes iguais, para conferir as médias."""
    a, b = novo_time(1), novo_time(2, estilo="pressao", faixa=4)
    return [motor.simular(derivar("teste", n), a, b) for n in range(4000)]


# ------------------------------------------------------------ calendário
@pytest.mark.parametrize("total", [4, 6, 20, 34, 60])
def test_turno_e_returno(total):
    voltas = total - 1
    ciclo = [calendario.confrontos(total, j) for j in range(1, 2 * voltas + 1)]
    for jornada in ciclo:
        assert sorted(c for par in jornada for c in par) == list(range(total))
    pares = Counter(par for jornada in ciclo for par in jornada)
    assert len(pares) == total * voltas and set(pares.values()) == {1}  # cada mando uma única vez
    turno = [frozenset(par) for jornada in ciclo[:voltas] for par in jornada]
    assert len(set(turno)) == len(turno)
    assert calendario.confrontos(total, 2 * voltas + 1) == ciclo[0]


@pytest.mark.parametrize("total", [4, 20, 60])
def test_mando_equilibrado_em_qualquer_momento(total):
    saldo = Counter()
    for jornada in range(1, 2 * (total - 1) + 1):
        for casa, fora in calendario.confrontos(total, jornada):
            saldo[casa] += 1
            saldo[fora] -= 1
        assert max(map(abs, saldo.values())) <= 2


def test_calendario_recusa_numero_impar():
    with pytest.raises(ValueError):
        calendario.confrontos(5, 1)


# ------------------------------------------------------------ força
def test_forca_limitada():
    assert forca.forca(0, []) == 0
    assert forca.forca(99, [3] * 50) == pytest.approx(0.20, abs=0.001)
    assert forca.forca(-99, [0] * 50) == pytest.approx(-0.16 * 0.33 - 0.04, abs=0.001)


def test_elencos_tem_a_mesma_forca_media():
    medias = np.array([[list(j.atributos.values()) for j in novo_time(i).jogadores] for i in range(12)]).mean(axis=1)
    assert np.ptp(medias, axis=0).max() < 1.5


# ------------------------------------------------------------ motor
def test_mesma_semente_mesma_partida():
    s = derivar("teste", "x")
    assert motor.simular(s, novo_time(1), novo_time(2)) == motor.simular(s, novo_time(1), novo_time(2))
    assert motor.simular(s, novo_time(1), novo_time(2)) != motor.simular(
        derivar("teste", "y"), novo_time(1), novo_time(2)
    )


def test_gols_seguem_o_modelo(muitas):
    gols = np.array([p.gols for p in muitas])
    for lado, esperado in enumerate(forca.gols_esperados(0, 0)):
        assert gols[:, lado].mean() == pytest.approx(esperado, abs=0.07)
        assert gols[:, lado].var() == pytest.approx(esperado, abs=0.13)  # Poisson: variância = média


def test_decisao_ajuda_mas_a_zebra_existe():
    a, b = novo_time(1), novo_time(2)
    a.forca = forca.forca(1, [])
    saldo = []
    for n in range(4000):  # metade em casa, metade fora
        p = motor.simular(derivar("t", n), *((a, b) if n % 2 else (b, a))).gols
        saldo.append(p[0] - p[1] if n % 2 else p[1] - p[0])
    saldo = np.array(saldo)
    assert (saldo > 0).mean() == pytest.approx(0.465, abs=0.03)
    assert (saldo < 0).mean() > 0.24


def test_faixa_fragil_aparece_nos_dados(muitas):
    sofridas = Counter(
        (e["minuto"] - 1) // 15
        for p in muitas
        for e in p.eventos
        if e["tipo"] == "finalizacao" and e["lado"] == "mandante"
    )
    assert sofridas.most_common(1)[0][0] == 4


def test_estatisticas_batem_com_os_eventos(muitas):
    for p in muitas[:400]:
        expulsos, sairam = set(), set()
        assert [e["minuto"] for e in p.eventos] == sorted(e["minuto"] for e in p.eventos)
        for i, lado in enumerate(motor.LADOS):
            numeros = p.estatisticas[lado]
            meus = [e for e in p.eventos if e["lado"] == lado]
            chutes = [e for e in meus if e["tipo"] == "finalizacao"]
            assert sum(e["resultado"] == "gol" for e in chutes) == p.gols[i]
            assert sum(j["gols"] for j in numeros["jogadores"]) == p.gols[i]
            assert numeros["finalizacoes"] == len(chutes)
            assert numeros["passes_certos"] <= numeros["passes"]
            assert sum(j["titular"] for j in numeros["jogadores"]) == 11
            assert sum(e["tipo"] == "substituicao" for e in meus) <= 5
            assert max(j["minutos"] for j in numeros["jogadores"]) <= 90
        assert sum(p.estatisticas[lado]["posse"] for lado in motor.LADOS) == pytest.approx(100)
        # Ninguém participa depois de sair ou ser expulso
        for e in p.eventos:
            if "jogador_id" in e:
                assert e["jogador_id"] not in expulsos | sairam
            if e["tipo"] == "cartao_vermelho":
                expulsos.add(e["jogador_id"])
            if e["tipo"] == "substituicao":
                sairam.add(e["saiu_id"])


def test_lesionado_nao_e_escalado():
    a, b = novo_time(1), novo_time(2)
    fora = [j for j in a.jogadores if j.posicao in ("ATA", "GOL")]
    for j in fora:
        j.fora_por = 2
    p = motor.simular(derivar("t", "lesao"), a, b)
    jogaram = {j["jogador_id"] for j in p.estatisticas["mandante"]["jogadores"]}
    # Sem nenhum goleiro apto, um deles joga assim mesmo
    assert len(jogaram & {j.id for j in fora}) == 1
    assert p.fora_por[fora[-1].id] == 1


def test_lesoes_dependem_da_propensao():
    def lesoes(propensao):
        a, b = novo_time(1), novo_time(2)
        for j in a.jogadores:
            j.propensao = propensao
        partidas = [motor.simular(derivar("t", n), a, b) for n in range(800)]
        return sum(e["tipo"] == "lesao" and e["lado"] == "mandante" for p in partidas for e in p.eventos)

    assert lesoes(1.2) > 2 * lesoes(-0.5)

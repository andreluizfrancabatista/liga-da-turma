"""Séries temporais e anomalias: os números do clube jogo a jogo e a carga diária medida pelo GPS."""

from datetime import date, timedelta

import numpy as np
import pandas as pd

from app.modulos import metricas
from app.modulos.base import Campo, Contexto, Dados, Gabarito, Indefinida, jogos

DIAS = ["seg", "ter", "qua", "qui", "sex", "sab", "dom"]
PADRAO = {"seg": 300, "ter": 620, "qua": 720, "qui": 560, "sex": 450, "sab": 260, "dom": 820}
INICIO = date(2026, 7, 6)  # uma segunda-feira
HISTORICO, FUTURO = 140, 21
CARGAS = {
    "leve": "Semana leve, para recuperar",
    "moderada": "Semana normal",
    "pesada": "Semana pesada, para ganhar ritmo",
}


def _carga(rng) -> tuple[pd.DataFrame, pd.DataFrame, np.ndarray, str]:
    """Série com padrão semanal, uma mudança de nível nas últimas semanas e falhas do sensor."""
    mudanca = float(rng.choice([-0.12, 0.0, 0.12]))
    dias = np.arange(HISTORICO + FUTURO)
    nivel = 1 + np.where(dias >= HISTORICO - 21, mudanca, 0.0)
    base = np.array([PADRAO[DIAS[d % 7]] for d in dias]) * nivel
    valor = np.round(base + rng.normal(0, 35, len(dias)), 1)
    falhas = rng.choice(np.arange(7, HISTORICO - 3), int(rng.integers(4, 8)), replace=False)
    for k, i in enumerate(falhas):
        valor[i] = 0.0 if k % 3 == 0 else round(valor[i] * float(rng.uniform(2.2, 3.2)), 1)
    datas = [(INICIO + timedelta(days=int(d))).isoformat() for d in dias]
    tabela = pd.DataFrame({"dia": dias + 1, "data": datas, "dia_semana": [DIAS[d % 7] for d in dias], "carga": valor})
    situacao = "leve" if mudanca > 0 else "pesada" if mudanca < 0 else "moderada"
    return tabela.iloc[:HISTORICO], tabela.iloc[HISTORICO:].drop(columns="carga"), valor[HISTORICO:], situacao


def gerar(ctx: Contexto) -> Dados:
    partidas = jogos(ctx.partidas, ctx.clube_id).sort_values(["temporada", "jornada"]).reset_index(drop=True)
    partidas.insert(0, "ordem", range(1, len(partidas) + 1))
    historico, futuro, reais, situacao = _carga(ctx.rng)
    return Dados(
        {"partidas": partidas, "carga_diaria": historico, "proximos_dias": futuro},
        {"carga_futura": reais, "situacao": situacao},
    )


def _serie(d: Dados, coluna: str) -> pd.Series:
    return d.tabelas["partidas"].sort_values("ordem")[coluna].reset_index(drop=True)


def _carga_serie(d: Dados) -> pd.Series:
    return d.tabelas["carga_diaria"]["carga"]


# ------------------------------------------------------------ t1: série de partidas
def media_movel_finalizacoes(d: Dados, rng) -> Gabarito:
    s = _serie(d, "finalizacoes")
    return Gabarito(
        round(float(s.rolling(5).mean().iloc[-1]), 4),
        erros_comuns=[
            (round(float(s.mean()), 4), "Essa é a média de todas as partidas. Use a média móvel das 5 últimas.")
        ],
    )


def tendencia_posse(d: Dados, rng) -> Gabarito:
    s = _serie(d, "posse")
    return Gabarito(round(float(np.polyfit(np.arange(1, len(s) + 1), s, 1)[0]), 5))


def maior_queda_posse(d: Dados, rng) -> Gabarito:
    s = _serie(d, "posse").diff()
    return Gabarito(
        round(float(s.min()), 4),
        erros_comuns=[(round(float(s.max()), 4), "Essa é a maior alta. A pergunta é sobre a maior queda.")],
    )


def acima_da_forma(d: Dados, rng) -> Gabarito:
    s = _serie(d, "finalizacoes")
    anterior = s.rolling(5).mean().shift(1)
    if ((s - anterior).abs() < 1e-9).any():
        raise Indefinida
    sem_deslocar = s.rolling(5).mean()
    return Gabarito(
        int((s > anterior).sum()),
        erros_comuns=[
            (int((s > sem_deslocar).sum()), "A média móvel incluiu a própria partida. Use só as 5 anteriores (shift).")
        ],
    )


# ------------------------------------------------------------ t2: anomalias
def _z(d: Dados) -> pd.Series:
    c = _carga_serie(d)
    return (c - c.mean()) / c.std()


def anomalias_zscore(d: Dados, rng) -> Gabarito:
    z = _z(d)
    if ((z.abs() - 3).abs() < 0.01).any():
        raise Indefinida
    return Gabarito(int((z.abs() > 3).sum()))


def anomalias_iqr(d: Dados, rng) -> Gabarito:
    c = _carga_serie(d)
    q1, q3 = c.quantile(0.25), c.quantile(0.75)
    return Gabarito(int(((c < q1 - 1.5 * (q3 - q1)) | (c > q3 + 1.5 * (q3 - q1))).sum()))


def maior_anomalia(d: Dados, rng) -> Gabarito:
    z = _z(d).abs()
    if z.sort_values().diff().iloc[-1] < 0.01:
        raise Indefinida
    return Gabarito(d.tabelas["carga_diaria"].loc[z.idxmax(), "data"])


def anomalias_por_dia_da_semana(d: Dados, rng) -> Gabarito:
    t = d.tabelas["carga_diaria"]
    residuo = (t["carga"] - t.groupby("dia_semana")["carga"].transform("median")).abs()
    if ((residuo - 200).abs() < 2).any():
        raise Indefinida
    return Gabarito(
        int((residuo > 200).sum()),
        erros_comuns=[
            (
                int((_z(d).abs() > 3).sum()),
                "Esse é o total pelo z-score da série inteira. Compare cada dia com a mediana do seu dia da semana.",
            )
        ],
    )


# ------------------------------------------------------------ t3: previsões
def _previsoes(d: Dados, rng, metrica: str) -> Gabarito:
    t = d.tabelas["carga_diaria"]
    recente = t[t["dia"] > HISTORICO - 42]
    mediana = recente.groupby("dia_semana")["carga"].median()
    futuro = d.tabelas["proximos_dias"]
    referencia = futuro["dia_semana"].map(mediana).to_numpy()
    baseline = np.full(len(futuro), t["carga"].mean())
    valor = metricas.gabarito(metrica, futuro["dia"], d.oculto["carga_futura"], baseline, referencia, rng)
    if not metricas.melhor(metrica, valor["referencia"]["privado"], valor["baseline"]["privado"]):
        raise Indefinida
    return Gabarito(valor, textos={"metrica": metricas.METRICAS[metrica][0]})


def prever_carga_mae(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "mae")


def prever_carga_rmse(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "rmse")


def prever_carga_r2(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "r2")


def prever_carga_medae(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "medae")


# ------------------------------------------------------------ decisão
def decisao(d: Dados) -> list[Campo]:
    """Se a carga das últimas semanas subiu, alivie; se caiu, aperte; se ficou estável, siga normal."""
    melhor = d.oculto["situacao"]
    if melhor == "moderada":
        valores = {c: 1.0 if c == melhor else 0.2 for c in CARGAS}
    else:
        valores = {c: 1.0 if c == melhor else 0.4 if c == "moderada" else 0.0 for c in CARGAS}
    return [Campo("carga", list(CARGAS.items()), valores, neutro=0.4)]

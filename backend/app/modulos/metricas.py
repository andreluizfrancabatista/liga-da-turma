"""Métricas das tarefas de previsão, no estilo Kaggle.

O teste é dividido em duas metades sorteadas. O aluno vê a métrica da metade pública; o XP sai da privada.
Assim, enviar muitas vezes e guardar a melhor nota não revela os rótulos ocultos.
"""

import numpy as np
from sklearn import metrics

# (nome para o aluno, maior é melhor, precisa de 0 e 1)
METRICAS = {
    "mae": ("erro absoluto médio (MAE)", False, False),
    "rmse": ("raiz do erro quadrático médio (RMSE)", False, False),
    "r2": ("R²", True, False),
    "medae": ("erro absoluto mediano", False, False),
    "f1": ("F1 da classe 1", True, True),
    "acuracia_balanceada": ("acurácia balanceada", True, True),
    "auc": ("área sob a curva ROC (AUC)", True, False),
    "precisao_media": ("precisão média (average precision)", True, False),
}
FRACAO_ABAIXO = 0.2
FRACAO_BASELINE = 0.4


def calcular(metrica: str, reais, previstos) -> float:
    y, p = np.asarray(reais, float), np.asarray(previstos, float)
    valor = {
        "mae": lambda: metrics.mean_absolute_error(y, p),
        "rmse": lambda: metrics.root_mean_squared_error(y, p),
        "r2": lambda: metrics.r2_score(y, p),
        "medae": lambda: metrics.median_absolute_error(y, p),
        "f1": lambda: metrics.f1_score(y, p, zero_division=0),
        "acuracia_balanceada": lambda: metrics.balanced_accuracy_score(y, p),
        "auc": lambda: metrics.roc_auc_score(y, p),
        "precisao_media": lambda: metrics.average_precision_score(y, p),
    }[metrica]()
    return float(valor)


def melhor(metrica: str, a: float, b: float) -> bool:
    """a é pelo menos tão bom quanto b?"""
    return a >= b - 1e-12 if METRICAS[metrica][1] else a <= b + 1e-12


def fracao(metrica: str, obtido: float, baseline: float, referencia: float) -> float:
    """20% abaixo do baseline, 40% ao igualá-lo e, daí, em linha reta até 100% no modelo de referência."""
    if not melhor(metrica, obtido, baseline):
        return FRACAO_ABAIXO
    if not melhor(metrica, referencia, baseline) or referencia == baseline:
        return 1.0
    avanco = (obtido - baseline) / (referencia - baseline)
    return round(FRACAO_BASELINE + (1 - FRACAO_BASELINE) * min(1.0, max(0.0, avanco)), 4)


def gabarito(metrica: str, ids, reais, baseline, referencia, rng) -> dict:
    """Valor guardado no gabarito: rótulos ocultos, metades e as notas do baseline e da referência."""
    n = len(reais)
    publico = np.zeros(n, bool)
    publico[rng.permutation(n)[: n // 2]] = True
    reais = np.asarray(reais)

    def notas(previstos) -> dict:
        previstos = np.asarray(previstos)
        return {
            "publico": calcular(metrica, reais[publico], previstos[publico]),
            "privado": calcular(metrica, reais[~publico], previstos[~publico]),
        }

    return {
        "metrica": metrica,
        "ids": [int(i) for i in ids],
        "rotulos": [r.item() if hasattr(r, "item") else r for r in reais],
        "publico": publico.tolist(),
        "baseline": notas(baseline),
        "referencia": notas(referencia),
    }

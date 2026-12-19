"""Registros do departamento médico: o problema de risco de lesão, que se repete nos módulos 7 a 10."""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from app.modulos import metricas
from app.modulos.base import Campo, Contexto, Dados, Gabarito, Indefinida, lesoes

ATRIBUTOS = ["idade", "minutos_semana", "carga", "sprints", "dias_descanso", "dor_relatada", "lesoes_anteriores"]
LIMIARES = [round(0.1 * k, 1) for k in range(1, 10)]


def gerar(ctx: Contexto) -> Dados:
    rng = ctx.rng
    historico, semana = lesoes(ctx.jogadores, rng)
    historico = (
        historico.drop(columns="nome").sample(frac=1, random_state=int(rng.integers(2**31))).reset_index(drop=True)
    )
    historico.insert(0, "registro_id", range(1, len(historico) + 1))
    corte = int(len(historico) * 0.7)
    teste = historico.iloc[corte:]

    # Triagem: outros registros, com a probabilidade estimada por um modelo do fisiologista
    outros, _ = lesoes(ctx.jogadores, rng, semanas=12)
    probabilidade = _probabilidades(outros, rng)
    triagem = pd.DataFrame(
        {"registro_id": range(1, len(outros) + 1), "lesao": outros["lesao"], "prob_lesao": probabilidade}
    )
    return Dados(
        {
            "historico_lesoes": historico.iloc[:corte],
            "teste_lesoes": teste.drop(columns="lesao"),
            "semana": semana.drop(columns="risco"),
            "triagem": triagem,
        },
        {"lesoes_teste": teste["lesao"].to_numpy(), "risco_semana": semana["risco"].to_numpy()},
    )


def _probabilidades(registros: pd.DataFrame, rng) -> np.ndarray:
    """Um modelo razoável, mas imperfeito, com probabilidades longe dos limiares redondos (0,05, 0,10...)."""
    sinal = 1.6 * registros["lesao"] + 0.25 * (registros["dor_relatada"] - 2) + 0.9 * (registros["carga"] - 1)
    p = 1 / (1 + np.exp(-(sinal - 1.9 + rng.normal(0, 1.0, len(registros)))))
    p = np.round(np.clip(p, 0.001, 0.999), 3)
    perto = np.abs(p * 20 - np.round(p * 20)) < 1e-9
    return np.round(p + perto * 0.001, 3)


def _triagem(d: Dados) -> tuple[np.ndarray, np.ndarray]:
    t = d.tabelas["triagem"]
    return t["lesao"].to_numpy(), t["prob_lesao"].to_numpy()


def _contagens(y, p, limiar: float) -> tuple[int, int, int, int]:
    previsto = p >= limiar
    return (
        int((previsto & (y == 1)).sum()),
        int((previsto & (y == 0)).sum()),
        int((~previsto & (y == 1)).sum()),
        int((~previsto & (y == 0)).sum()),
    )


def _f1(y, p, limiar: float) -> float:
    vp, fp, fn, _ = _contagens(y, p, limiar)
    return 2 * vp / (2 * vp + fp + fn) if vp else 0.0


# ------------------------------------------------------------ t1: matriz de confusão
def falsos_negativos(d: Dados, rng) -> Gabarito:
    limiar = float(rng.choice([0.3, 0.4, 0.5]))
    vp, fp, fn, vn = _contagens(*_triagem(d), limiar)
    return Gabarito(
        fn,
        textos={"limiar": str(limiar).replace(".", ",")},
        erros_comuns=[
            (
                fp,
                "Esses são os falsos positivos: poupados sem precisar. A pergunta quer as lesões que o modelo deixou passar.",
            )
        ],
    )


def precisao(d: Dados, rng) -> Gabarito:
    limiar = float(rng.choice([0.3, 0.4, 0.5]))
    vp, fp, fn, vn = _contagens(*_triagem(d), limiar)
    if vp + fp == 0:
        raise Indefinida
    return Gabarito(
        round(vp / (vp + fp), 5),
        textos={"limiar": str(limiar).replace(".", ",")},
        erros_comuns=[
            (round(vp / (vp + fn), 5), "Esse é o recall. A precisão divide pelos que o modelo marcou como lesão.")
        ],
    )


def recall(d: Dados, rng) -> Gabarito:
    limiar = float(rng.choice([0.3, 0.4, 0.5]))
    vp, fp, fn, vn = _contagens(*_triagem(d), limiar)
    if vp + fp == 0:
        raise Indefinida
    return Gabarito(
        round(vp / (vp + fn), 5),
        textos={"limiar": str(limiar).replace(".", ",")},
        erros_comuns=[(round(vp / (vp + fp), 5), "Essa é a precisão. O recall divide pelas lesões que aconteceram.")],
    )


def acuracia_sem_modelo(d: Dados, rng) -> Gabarito:
    y, _ = _triagem(d)
    return Gabarito(
        round(float((y == 0).mean()), 5),
        erros_comuns=[
            (
                round(float(y.mean()), 5),
                "Essa é a proporção de lesões. Quem diz sempre 'sem lesão' acerta todos os outros.",
            )
        ],
    )


# ------------------------------------------------------------ t2: escolher o limiar
def _unico(valores: dict[float, float], maior: bool = True) -> float:
    alvo = max(valores.values()) if maior else min(valores.values())
    vencedores = [k for k, v in valores.items() if abs(v - alvo) < 1e-9]
    if len(vencedores) > 1:
        raise Indefinida
    return vencedores[0]


def limiar_maior_f1(d: Dados, rng) -> Gabarito:
    y, p = _triagem(d)
    return Gabarito(_unico({lim: _f1(y, p, lim) for lim in LIMIARES}))


def maior_limiar_com_recall(d: Dados, rng) -> Gabarito:
    y, p = _triagem(d)
    candidatos = [round(0.05 * k, 2) for k in range(1, 20)]
    validos = []
    for lim in candidatos:
        vp, _, fn, _ = _contagens(y, p, lim)
        if vp / (vp + fn) >= 0.8:
            validos.append(lim)
    if not validos:
        raise Indefinida
    return Gabarito(max(validos))


def limiar_menor_custo(d: Dados, rng) -> Gabarito:
    y, p = _triagem(d)
    custos = {}
    for lim in LIMIARES:
        _, fp, fn, _ = _contagens(y, p, lim)
        custos[lim] = 5 * fn + fp
    return Gabarito(_unico(custos, maior=False))


def f1_no_limiar(d: Dados, rng) -> Gabarito:
    limiar = float(rng.choice([0.2, 0.3, 0.4]))
    y, p = _triagem(d)
    return Gabarito(round(_f1(y, p, limiar), 5), textos={"limiar": str(limiar).replace(".", ",")})


# ------------------------------------------------------------ t3: previsões
def modelo_de_referencia(historico: pd.DataFrame):
    x = pd.get_dummies(historico[["posicao", *ATRIBUTOS]], columns=["posicao"], dtype=int)
    modelo = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000))
    return modelo.fit(x, historico["lesao"]), list(x.columns)


def previsoes_de_lesao(d: Dados, rng, metrica: str) -> Gabarito:
    """Usado também pelos módulos 8 a 12: a referência é sempre a regressão logística, para o XP ter a mesma régua."""
    historico, teste = d.tabelas["historico_lesoes"], d.tabelas["teste_lesoes"]
    modelo, colunas = modelo_de_referencia(historico)
    x = pd.get_dummies(teste[["posicao", *ATRIBUTOS]], columns=["posicao"], dtype=int).reindex(
        columns=colunas, fill_value=0
    )
    if metrica in ("auc", "precisao_media"):
        referencia, baseline = modelo.predict_proba(x)[:, 1], np.full(len(teste), 0.5)
    else:
        referencia = modelo.predict(x)
        baseline = np.full(len(teste), 1 if metrica == "f1" else 0)
    reais = d.oculto["lesoes_teste"]
    valor = metricas.gabarito(metrica, teste["registro_id"], reais, baseline, referencia, rng)
    publico = np.array(valor["publico"])
    if min(reais[publico].sum(), reais[~publico].sum()) < 5:
        raise Indefinida
    return Gabarito(valor, textos={"metrica": metricas.METRICAS[metrica][0]})


_previsoes = previsoes_de_lesao


def prever_lesao_f1(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "f1")


def prever_lesao_balanceada(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "acuracia_balanceada")


def prever_lesao_auc(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "auc")


def prever_lesao_precisao_media(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "precisao_media")


# ------------------------------------------------------------ decisão
def poupar(d: Dados) -> Campo:
    s = d.tabelas["semana"]
    valores = {str(i): float(r) for i, r in zip(s["jogador_id"], d.oculto["risco_semana"], strict=True)}
    opcoes = [
        (str(i), f"{n} ({p})")
        for i, n, p in sorted(zip(s["jogador_id"], s["nome"], s["posicao"], strict=True), key=lambda x: x[1])
    ]
    return Campo("poupar", opcoes, valores, neutro=3 * float(np.mean(list(valores.values()))), maximo=3)


def decisao(d: Dados) -> list[Campo]:
    return [poupar(d)]

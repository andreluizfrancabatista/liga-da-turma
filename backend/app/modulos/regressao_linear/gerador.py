"""Números das partidas dos dois clubes, para regressão, e atuações para a tarefa de previsão."""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from app.modulos import metricas
from app.modulos.base import Campo, Contexto, Dados, Gabarito, Indefinida, atuacoes

DO_JOGO = ["posse", "finalizacoes", "no_alvo", "escanteios", "passes", "faltas"]
PARA_PREVER = ["posicao", "minutos", "gols", "finalizacoes", "passes", "desarmes", "distancia_km", "sprints"]
ESQUEMAS = {
    "pressao": "Pressão alta: marcar desde a saída de bola",
    "bloco": "Bloco médio: equilíbrio entre ataque e defesa",
    "retranca": "Retranca: proteger a área e sair no contra-ataque",
}


def _jogos(ctx: Contexto, rng) -> pd.DataFrame:
    vistas = {}
    for p in ctx.partidas + ctx.partidas_adversario:
        vistas[(p["temporada"], p["jornada"], p["mandante_id"])] = p
    linhas = []
    for p in vistas.values():
        for lado in ("mandante", "visitante"):
            clube = p[f"{lado}_id"]
            time = "seu clube" if clube == ctx.clube_id else "adversário" if clube == ctx.adversario_id else "outro"
            e = p["estatisticas"][lado]
            gols = sum(ev.get("resultado") == "gol" for ev in p["eventos"] if ev["lado"] == lado)
            linhas.append(
                {
                    "time": time,
                    "mando": "casa" if lado == "mandante" else "fora",
                    **{c: e[c] for c in DO_JOGO},
                    "gols": gols,
                }
            )
    tabela = pd.DataFrame(linhas)
    tabela.insert(0, "conjunto", np.where(rng.random(len(tabela)) < 0.7, "treino", "teste"))
    tabela.insert(0, "jogo_id", range(1, len(tabela) + 1))
    return tabela


def gerar(ctx: Contexto) -> Dados:
    rng = ctx.rng
    jogos = _jogos(ctx, rng)
    todas = pd.concat(
        [
            atuacoes(ctx.partidas, ctx.clube_id, ctx.nomes),
            atuacoes(ctx.partidas_adversario, ctx.adversario_id, ctx.nomes),
        ]
    )
    todas = todas[[*PARA_PREVER, "nota"]].sample(frac=1, random_state=int(rng.integers(2**31))).reset_index(drop=True)
    todas.insert(0, "atuacao_id", range(1, len(todas) + 1))
    corte = int(len(todas) * 0.7)
    teste = todas.iloc[corte:]
    return Dados(
        {"jogos": jogos, "treino_atuacoes": todas.iloc[:corte], "teste_atuacoes": teste.drop(columns="nota")},
        {"notas_teste": teste["nota"].to_numpy()},
    )


def _ajuste(df: pd.DataFrame, colunas: list[str]) -> LinearRegression:
    return LinearRegression().fit(df[colunas], df["gols"])


def _partes(d: Dados) -> tuple[pd.DataFrame, pd.DataFrame]:
    j = d.tabelas["jogos"]
    return j[j["conjunto"] == "treino"], j[j["conjunto"] == "teste"]


def _mae(real, previsto) -> float:
    return float(np.mean(np.abs(np.asarray(real) - np.asarray(previsto))))


# ------------------------------------------------------------ t1: regressão simples
def inclinacao_no_alvo(d: Dados, rng) -> Gabarito:
    j = d.tabelas["jogos"]
    invertida = LinearRegression().fit(j[["gols"]], j["no_alvo"]).coef_[0]
    return Gabarito(
        round(float(_ajuste(j, ["no_alvo"]).coef_[0]), 5),
        erros_comuns=[
            (round(float(invertida), 5), "Você inverteu os eixos. O alvo (y) é gols, e no_alvo é o atributo (X).")
        ],
    )


def intercepto_finalizacoes(d: Dados, rng) -> Gabarito:
    m = _ajuste(d.tabelas["jogos"], ["finalizacoes"])
    return Gabarito(
        round(float(m.intercept_), 5),
        erros_comuns=[(round(float(m.coef_[0]), 5), "Essa é a inclinação (coef_). O intercepto fica em intercept_.")],
    )


def previsao_com_no_alvo(d: Dados, rng) -> Gabarito:
    k = int(rng.integers(3, 8))
    m = _ajuste(d.tabelas["jogos"], ["no_alvo"])
    return Gabarito(round(float(m.intercept_ + m.coef_[0] * k), 5), textos={"k": k})


def r2_finalizacoes(d: Dados, rng) -> Gabarito:
    j = d.tabelas["jogos"]
    r = j["finalizacoes"].corr(j["gols"])
    return Gabarito(
        round(float(_ajuste(j, ["finalizacoes"]).score(j[["finalizacoes"]], j["gols"])), 5),
        erros_comuns=[(round(float(r), 5), "Essa é a correlação. Na regressão simples, o R² é o quadrado dela.")],
    )


# ------------------------------------------------------------ t2: avaliar no teste
def mae_teste(d: Dados, rng) -> Gabarito:
    treino, teste = _partes(d)
    colunas = ["no_alvo", "finalizacoes"]
    m = _ajuste(treino, colunas)
    return Gabarito(
        round(_mae(teste["gols"], m.predict(teste[colunas])), 5),
        erros_comuns=[
            (round(_mae(treino["gols"], m.predict(treino[colunas])), 5), "Esse é o erro no treino. Avalie no teste.")
        ],
    )


def rmse_teste(d: Dados, rng) -> Gabarito:
    treino, teste = _partes(d)
    colunas = ["posse", "finalizacoes", "no_alvo", "escanteios", "faltas"]
    erro = teste["gols"] - _ajuste(treino, colunas).predict(teste[colunas])
    mse = float(np.mean(erro**2))
    return Gabarito(round(mse**0.5, 5), erros_comuns=[(round(mse, 5), "Esse é o MSE. O RMSE é a raiz quadrada dele.")])


def r2_teste(d: Dados, rng) -> Gabarito:
    treino, teste = _partes(d)
    m = _ajuste(treino, ["no_alvo"])
    return Gabarito(
        round(float(m.score(teste[["no_alvo"]], teste["gols"])), 5),
        erros_comuns=[
            (round(float(m.score(treino[["no_alvo"]], treino["gols"])), 5), "Esse é o R² no treino. Avalie no teste.")
        ],
    )


def ganho_sobre_media(d: Dados, rng) -> Gabarito:
    treino, teste = _partes(d)
    colunas = ["no_alvo", "finalizacoes"]
    modelo = _mae(teste["gols"], _ajuste(treino, colunas).predict(teste[colunas]))
    ingenuo = _mae(teste["gols"], np.full(len(teste), treino["gols"].mean()))
    return Gabarito(
        round(ingenuo - modelo, 5),
        erros_comuns=[
            (round(modelo - ingenuo, 5), "O sinal está trocado: a conta é o MAE da média menos o MAE do modelo.")
        ],
    )


# ------------------------------------------------------------ t3: previsões
def _previsoes(d: Dados, rng, metrica: str) -> Gabarito:
    treino, teste = d.tabelas["treino_atuacoes"], d.tabelas["teste_atuacoes"]
    x_treino = pd.get_dummies(treino[PARA_PREVER], columns=["posicao"], dtype=int)
    x_teste = pd.get_dummies(teste[PARA_PREVER], columns=["posicao"], dtype=int).reindex(
        columns=x_treino.columns, fill_value=0
    )
    referencia = LinearRegression().fit(x_treino, treino["nota"]).predict(x_teste)
    baseline = np.full(len(teste), treino["nota"].mean())
    valor = metricas.gabarito(metrica, teste["atuacao_id"], d.oculto["notas_teste"], baseline, referencia, rng)
    if not metricas.melhor(metrica, valor["referencia"]["privado"], valor["baseline"]["privado"]):
        raise Indefinida
    return Gabarito(valor, textos={"metrica": metricas.METRICAS[metrica][0]})


def prever_nota_mae(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "mae")


def prever_nota_rmse(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "rmse")


def prever_nota_r2(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "r2")


def prever_nota_medae(d: Dados, rng) -> Gabarito:
    return _previsoes(d, rng, "medae")


# ------------------------------------------------------------ decisão
def decisao(d: Dados) -> list[Campo]:
    """Gols esperados do adversário (regressão gols ~ no_alvo) em relação à média de todos os times."""
    j = d.tabelas["jogos"]
    m = _ajuste(j, ["no_alvo"])
    media_adversario = j.loc[j["time"] == "adversário", ["no_alvo"]].mean().to_frame().T
    razao = float(m.predict(media_adversario)[0]) / float(j["gols"].mean())
    melhor = "pressao" if razao < 0.95 else "retranca" if razao > 1.05 else "bloco"
    if melhor == "bloco":
        valores = {e: 1.0 if e == melhor else 0.2 for e in ESQUEMAS}
    else:  # o vizinho (bloco) vale o mesmo que o técnico auxiliar; o oposto, menos
        valores = {e: 1.0 if e == melhor else 0.4 if e == "bloco" else 0.0 for e in ESQUEMAS}
    return [Campo("esquema", list(ESQUEMAS.items()), valores, neutro=0.4)]

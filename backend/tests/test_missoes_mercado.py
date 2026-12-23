"""Missões 2 a 14 do modo carreira: soluções escritas como um aluno escreveria, a partir do mesmo CSV que ele recebe.

Cada missão sorteia, para cada pacote, uma amostra da base de jogadores da turma. As soluções abaixo usam só o
que o aluno vê; os gabaritos das tarefas de modelo são conferidos contra a camada verdadeira, que ele não vê.
"""

import io
import warnings

import numpy as np
import pandas as pd
import pytest

from app import modulos
from app.carreira import jogadores
from app.modulos.abertura.gerador import tabela_mercado
from app.modulos.base import Contexto, Dados, Indefinida, sujar
from app.servicos import atividades, correcao
from app.simulacao.sementes import derivar, gerador

SEMENTES = range(12)
MISSOES = [
    "limpeza-1", "limpeza-2", "visualizacao", "correlacao", "atributos", "regressao-linear",
    "regressao-logistica", "knn", "arvore", "random-forest", "agrupamento", "pycaret", "extra",
]  # fmt: skip
PRONTAS = [
    m for m in MISSOES if modulos.disponivel(m) and "campos:" not in (modulos._pasta(m) / "modulo.yaml").read_text()
]
TODAS = [(m, v) for m in PRONTAS for v in modulos.carregar(m).variacoes]
SIGLAS = {"goleiro": "GOL", "zagueiro": "ZAG", "lateral": "LAT", "volante": "VOL", "meia": "MEI", "atacante": "ATA"}


@pytest.fixture(scope="module")
def base():
    return jogadores.gerar_base(derivar("teste", "missoes"))


def gerar(base, modulo_id: str, semente: int) -> Dados:
    contexto = Contexto(
        rng=gerador(derivar("teste", modulo_id, semente)), clube_id=1, adversario_id=2, jogadores=[], partidas=[],
        partidas_adversario=[], nomes={}, estilo_adversario="equilibrado", mercado=tabela_mercado(base),
        atletas=tuple(base),
    )  # fmt: skip
    return atividades._como_o_aluno_le(modulos.carregar(modulo_id).gerador.gerar(contexto))


def ler(tabela: pd.DataFrame) -> pd.DataFrame:
    return pd.read_csv(io.StringIO(tabela.to_csv(index=False)))


def em_json(r):
    """Como a biblioteca do Colab envia."""
    if isinstance(r, pd.DataFrame):
        return {"colunas": list(r.columns), "linhas": r.astype(object).where(r.notna(), None).values.tolist()}
    if isinstance(r, pd.Series):
        return r.tolist()
    if isinstance(r, np.ndarray | list):
        return np.asarray(r).tolist()
    return r.item() if isinstance(r, np.generic) else r


def sigla(texto):
    v = texto.strip().lower()
    return SIGLAS.get(v, v.upper())


# ------------------------------------------------------------ missão 2: a planilha do olheiro


def planilha_limpa(t):
    p = t["planilha"].drop_duplicates(subset="id").copy()
    p["posicao"] = p["posicao"].map(sigla)
    p["pe"] = p["pe"].str.strip().str.lower()
    return p


def da_posicao(x):
    return x["posicao"].split("(")[1].rstrip(")")


SOLUCOES = {
    "linhas_repetidas": lambda t, x: t["planilha"].duplicated().sum(),
    "ausentes_altura": lambda t, x: t["planilha"][x["coluna"]].isna().sum(),
    "coluna_mais_ausentes": lambda t, x: t["planilha"].isna().sum().idxmax(),
    "total_ausentes": lambda t, x: t["planilha"].isna().sum().sum(),
    "jogadores_distintos": lambda t, x: t["planilha"]["id"].nunique(),
    "linhas_sem_repetidas": lambda t, x: len(t["planilha"].drop_duplicates()),
    "ids_repetidos": lambda t, x: (t["planilha"]["id"].value_counts() > 1).sum(),
    "copias_com_texto_diferente": lambda t, x: len(t["planilha"].drop_duplicates()) - t["planilha"]["id"].nunique(),
    "quantos_na_posicao": lambda t, x: (planilha_limpa(t)["posicao"] == da_posicao(x)).sum(),
    "posicao_mais_comum": lambda t, x: planilha_limpa(t)["posicao"].value_counts().idxmax(),
    "altura_media_posicao": lambda t, x: round(
        planilha_limpa(t).query("posicao == @da_posicao(@x)")["altura_cm"].mean(), 1
    ),
    "quantos_canhotos": lambda t, x: (planilha_limpa(t)["pe"] == "esquerdo").sum(),
}


# ------------------------------------------------------------ missão 3: números que vieram como texto


def valor(texto):
    n = texto.replace("R$", "").strip()
    if n.endswith("mi"):
        return float(n[:-2].replace(",", ".")) * 1_000_000
    if n.endswith("mil"):
        return float(n[:-3].replace(",", ".")) * 1000
    return float(n.replace(".", ""))


def altura(texto):
    a = float(str(texto).replace(",", "."))
    return a * 100 if a < 3 else a


def contratos(t):
    c = t["contratos"].copy()
    c["valor"] = c["valor_texto"].apply(valor)
    c["altura_cm"] = c["altura"].apply(altura)
    return c


def juntas(t):
    return t["contratos"].merge(t["temporadas"], on="id")


SOLUCOES |= {
    "valor_medio_posicao": lambda t, x: round(contratos(t).query("posicao == @da_posicao(@x)")["valor"].mean()),
    "quantos_acima_milhao": lambda t, x: (contratos(t)["valor"] > 1_000_000).sum(),
    "mais_caro": lambda t, x: contratos(t).set_index("nome")["valor"].idxmax(),
    "soma_valores_posicao": lambda t, x: contratos(t).query("posicao == @da_posicao(@x)")["valor"].sum(),
    "altura_media": lambda t, x: round(contratos(t)["altura_cm"].mean(), 1),
    "quantos_190": lambda t, x: (contratos(t)["altura_cm"] >= 190).sum(),
    "mais_alto": lambda t, x: contratos(t).set_index("nome")["altura_cm"].idxmax(),
    "quantos_em_metros": lambda t, x: t["contratos"]["altura"].astype(str).str.contains(",").sum(),
    "gols_ultima_posicao": lambda t, x: juntas(t).query("posicao == @da_posicao(@x) and temporada == 3")["gols"].sum(),
    "sem_temporadas": lambda t, x: (~t["contratos"]["id"].isin(t["temporadas"]["id"])).sum(),
    "minutos_medios_atacantes": lambda t, x: round(juntas(t).query("posicao == 'ATA'")["minutos"].mean(), 1),
    "artilheiro_tres_temporadas": lambda t, x: juntas(t).groupby("nome")["gols"].sum().idxmax(),
}


# ------------------------------------------------------------ missão 4: gráficos


def faixas(texto):
    """'16 a 20, 20 a 24' -> [16, 20, 24]; 'ou mais' vira um teto grande."""
    partes = [p.split(" a ") if " a " in p else [p.split(" ou")[0], "100000"] for p in texto.split(", ")]
    return [int(partes[0][0])] + [int(b) for _, b in partes]


def contagem(serie, texto):
    return pd.cut(serie, bins=faixas(texto), right=False).value_counts()


def obs(t):
    return t["observados"]


def faixa(t, coluna, x, fator=1):
    a, b = x["faixa"].replace(" mil", "").split(" a ")
    s = obs(t)[coluna] / fator
    return ((s >= int(a)) & (s < int(b))).sum()


SOLUCOES |= {
    "barra_valor_medio": lambda t, x: obs(t).groupby("posicao")["valor"].mean().idxmax(),
    "barra_gols_medios": lambda t, x: obs(t).query("posicao != 'ATA'").groupby("posicao")["gols"].mean().idxmax(),
    "barra_idade_media": lambda t, x: getattr(
        obs(t).groupby("posicao")["idade"].mean(), "idxmax" if "alta" in x["lado"] else "idxmin"
    )(),
    "barra_pe": lambda t, x: obs(t)["pe"].value_counts()[x["pe"].strip('"')],
    "hist_idade": lambda t, x: contagem(obs(t)["idade"], x["faixas"]).max(),
    "hist_valor": lambda t, x: faixa(t, "valor", x, 1000),
    "hist_minutos": lambda t, x: contagem(obs(t)["minutos"], x["faixas"]).idxmax().left,
    "hist_altura": lambda t, x: faixa(t, "altura_cm", x),
    "disp_jovens_promessas": lambda t, x: len(
        obs(t)[(obs(t).idade < x["idade"]) & (obs(t).reputacao > x["reputacao"])]
    ),
    "disp_muito_tempo_poucos_gols": lambda t, x: len(
        obs(t).query("posicao == 'ATA' and minutos > @x['minutos'] and gols < @x['gols']")
    ),
    "disp_caros_sem_gols": lambda t, x: (
        obs(t).query("posicao == @da_posicao(@x) and gols <= @x['gols']").set_index("nome")["valor"].idxmax()
    ),
    "disp_altura_peso": lambda t, x: len(obs(t).query("altura_cm > @x['altura'] and peso_kg < @x['peso']")),
}


# ------------------------------------------------------------ missão 5: correlação


def pos(t, x):
    return obs(t)[obs(t)["posicao"] == da_posicao(x)]


SOLUCOES |= {
    "corr_par": lambda t, x: round(obs(t)[x["a"]].corr(obs(t)[x["b"]]), 2),
    "corr_par_posicao": lambda t, x: round(pos(t, x)[x["a"]].corr(pos(t, x)[x["b"]]), 2),
    "corr_idade": lambda t, x: round(obs(t)["idade"].corr(obs(t)["reputacao"]), 2),
    "corr_minimo_minutos": lambda t, x: round(
        obs(t).query("minutos >= @x['minutos']")[["minutos", "gols"]].corr().iloc[0, 1], 2
    ),
    "segue_reputacao": lambda t, x: (
        obs(t)[["minutos", "gols", "assistencias", "passes", "desarmes"]].corrwith(obs(t)["reputacao"]).idxmax()
    ),
    "segue_reputacao_posicao": lambda t, x: (
        pos(t, x)[["gols", "assistencias", "passes", "desarmes"]].corrwith(pos(t, x)["reputacao"]).idxmax()
    ),
    "segue_valor": lambda t, x: (
        obs(t)[["idade", "jogos", "minutos", "gols", "assistencias", "desarmes"]].corrwith(obs(t)["valor"]).idxmax()
    ),
    "menos_ligada": lambda t, x: (
        obs(t)[["idade", "jogos", "minutos", "gols", "assistencias", "passes", "desarmes"]]
        .corrwith(obs(t)["reputacao"])
        .abs()
        .idxmin()
    ),
    "exagero_gols": lambda t, x: round(
        obs(t).query("posicao == 'ATA'")[["reputacao", "gols", "minutos"]].corr().loc["reputacao", "gols"]
        - obs(t).query("posicao == 'ATA'")[["reputacao", "gols", "minutos"]].corr().loc["reputacao", "minutos"],
        2,
    ),
    "gols_por_jogo": lambda t, x: round(
        pos(t, x).query("jogos >= 5").eval("gols / jogos").corr(pos(t, x).query("jogos >= 5")["reputacao"]), 2
    ),
    "spearman_valor": lambda t, x: round(obs(t)["valor"].corr(obs(t)["gols"], method="spearman"), 2),
    "diferenca_spearman": lambda t, x: round(
        obs(t)["valor"].corr(obs(t)[x["b"]], method="spearman") - obs(t)["valor"].corr(obs(t)[x["b"]]), 2
    ),
}


# ------------------------------------------------------------ missão 6: atributos criados


def somados(t, so_ultima=False):
    temps = t["temporadas"].query("temporada == 3") if so_ultima else t["temporadas"]
    s = temps.groupby("id", as_index=False).sum()
    df = t["cadastro"].merge(s, on="id", how="left").fillna(0)
    for c in ("gols", "assistencias", "desarmes"):
        df[c + "_90"] = df[c] / df["minutos"] * 90
    df["taxa_passe"] = df["passes_certos"] / df["passes"]
    return df


def filtro(t, x, posicao=None):
    df = somados(t)
    df = df[df["minutos"] >= x["minutos"]]
    return df[df["posicao"] == (posicao or da_posicao(x))] if posicao or "posicao" in x else df


def mais_barato(df, por):
    return (df.set_index("nome")["valor"] / df.set_index("nome")[por]).idxmin()


SOLUCOES |= {
    "lider_gols_90": lambda t, x: filtro(t, x).set_index("nome")["gols_90"].idxmax(),
    "lider_desarmes_90": lambda t, x: filtro(t, x).set_index("nome")["desarmes_90"].idxmax(),
    "lider_assistencias_90": lambda t, x: filtro(t, x, "MEI").set_index("nome")["assistencias_90"].idxmax(),
    "media_gols_90": lambda t, x: round(filtro(t, x)["gols_90"].mean(), 2),
    "preco_por_gol": lambda t, x: mais_barato(somados(t).query("posicao == 'ATA' and gols >= @x['gols']"), "gols"),
    "preco_por_gol_medio": lambda t, x: round(
        somados(t).query("posicao == @da_posicao(@x) and gols >= @x['gols']").eval("valor / gols").median()
    ),
    "preco_por_participacao": lambda t, x: mais_barato(
        somados(t).assign(p=lambda d: d.gols + d.assistencias).query("posicao == 'MEI' and p >= @x['minimo']"), "p"
    ),
    "preco_por_gol_ultima": lambda t, x: mais_barato(somados(t, True).query("gols >= @x['gols']"), "gols"),
    "quantos_passam": lambda t, x: (somados(t)["minutos"] >= x["minutos"]).sum(),
    "lider_sem_filtro": lambda t, x: somados(t).query("minutos > 0").sort_values("gols_90").iloc[-1]["minutos"],
    "taxa_de_passe": lambda t, x: filtro(t, x).set_index("nome")["taxa_passe"].idxmax(),
    "mediana_desarmes": lambda t, x: round(
        filtro(t, x)["desarmes_90"].median()
        - somados(t).query("minutos > 0 and posicao == @da_posicao(@x)")["desarmes_90"].median(),
        2,
    ),
}


# ------------------------------------------------------------ missão 7: regressão linear

NUMEROS = ["minutos", "gols", "assistencias", "passes", "desarmes"]


def reg(df, colunas):
    from sklearn.linear_model import LinearRegression

    return LinearRegression().fit(df[colunas], df["reputacao"])


def r2(df, colunas):
    return reg(df, colunas).score(df[colunas], df["reputacao"])


def residuo(t):
    o = obs(t).copy()
    o["residuo"] = o["reputacao"] - reg(o, NUMEROS).predict(o[NUMEROS])
    return o


SOLUCOES |= {
    "coef_minutos": lambda t, x: round(reg(obs(t), ["minutos"]).coef_[0] * 1000, 2),
    "coef_gols": lambda t, x: round(reg(pos(t, x), ["gols"]).coef_[0], 2),
    "intercepto": lambda t, x: round(reg(obs(t), ["minutos", "gols"]).intercept_, 2),
    "previsao_um_jogador": lambda t, x: round(
        reg(obs(t), ["minutos", "gols"]).predict(pd.DataFrame({"minutos": [x["minutos"]], "gols": [x["gols"]]}))[0], 2
    ),
    "r2_minutos": lambda t, x: round(r2(obs(t), ["minutos"]), 2),
    "r2_completo": lambda t, x: round(r2(obs(t), NUMEROS), 2),
    "ganho_r2": lambda t, x: round(r2(obs(t), ["minutos", x["coluna"]]) - r2(obs(t), ["minutos"]), 2),
    "r2_posicao": lambda t, x: round(r2(pos(t, x), ["minutos", "gols", "assistencias"]), 2),
    "mais_subvalorizado": lambda t, x: residuo(t).set_index("nome")["residuo"].idxmin(),
    "subvalorizado_posicao": lambda t, x: (
        residuo(t).query("posicao == @da_posicao(@x)").set_index("nome")["residuo"].idxmin()
    ),
    "mais_supervalorizado": lambda t, x: residuo(t).set_index("nome")["residuo"].idxmax(),
    "quantos_baratos": lambda t, x: (residuo(t)["residuo"] < -x["limite"]).sum(),
}


# ------------------------------------------------------------ missão 8: regressão logística

LESOES = ["lesoes_t1", "lesoes_t2", "lesoes_t3"]


def colunas(x):
    return [c.strip("`") for c in x["colunas"].replace(" e ", ", ").split(", ")]


def logit(t, cols):
    from sklearn.linear_model import LogisticRegression

    h = t["historico"]
    return LogisticRegression(max_iter=1000).fit(h[cols], h["lesionou"]), h[cols], h["lesionou"]


def matriz(t, x, cols=None, limiar=None):
    from sklearn.metrics import confusion_matrix

    m, xs, y = logit(t, cols or colunas(x))
    previsto = m.predict(xs) if limiar is None else (m.predict_proba(xs)[:, 1] >= limiar).astype(int)
    return confusion_matrix(y, previsto)


def validacao(t, x):
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import train_test_split

    h = t["historico"]
    xt, xv, yt, yv = train_test_split(h[LESOES], h["lesionou"], test_size=0.3, random_state=x["semente"])
    return round(LogisticRegression(max_iter=1000).fit(xt, yt).score(xv, yv), 2)


def risco(t, probabilidade):
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    h, c = t["historico"], t["candidatos"]
    cols = [col for col in c.columns if col not in ("id", "nome", "posicao")]
    m = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000))
    m.fit(h[cols], h["lesionou"])
    return m.predict_proba(c[cols])[:, 1] if probabilidade else m.predict(c[cols])


SOLUCOES |= {
    "acuracia_treino": lambda t, x: round(logit(t, colunas(x))[0].score(*logit(t, colunas(x))[1:]), 2),
    "acuracia_validacao": validacao,
    "probabilidade_um_jogador": lambda t, x: round(
        logit(t, LESOES)[0].predict_proba(pd.DataFrame([[x["a"], x["b"], x["c"]]], columns=LESOES))[0, 1], 2
    ),
    "taxa_de_lesao": lambda t, x: round(t["historico"]["lesionou"].value_counts(normalize=True).max(), 2),
    "falsos_negativos": lambda t, x: matriz(t, x)[1, 0],
    "falsos_positivos": lambda t, x: matriz(t, x)[0, 1],
    "recall_lesao": lambda t, x: round(matriz(t, x)[1, 1] / matriz(t, x)[1].sum(), 2),
    "limiar_mais_baixo": lambda t, x: matriz(t, x, LESOES, float(x["limiar"].replace(",", ".")))[1, 0],
    "prever_acuracia_balanceada": lambda t, x: risco(t, False),
    "prever_f1": lambda t, x: risco(t, False),
    "prever_auc": lambda t, x: risco(t, True),
    "prever_precisao_media": lambda t, x: risco(t, True),
}


# ------------------------------------------------------------ missão 9: KNN

X90 = ["gols_90", "assistencias_90", "passes_90", "desarmes_90", "taxa_passe"]


def vizinhos(t, x, n, padronizar=True):
    from sklearn.neighbors import NearestNeighbors
    from sklearn.preprocessing import StandardScaler

    o = obs(t)
    m = StandardScaler().fit_transform(o[X90]) if padronizar else o[X90].to_numpy()
    i = o.index[o["id"] == x["id"]][0]
    dist, idx = NearestNeighbors(n_neighbors=n + 1).fit(m).kneighbors(m[[i]])
    return list(o["id"].iloc[idx[0][1:]]), dist[0][1:]


def mesma_posicao(t, x):
    from sklearn.preprocessing import StandardScaler

    o = obs(t)
    m = StandardScaler().fit_transform(o[X90])
    i = o.index[o["id"] == x["id"]][0]
    o = o.assign(d=np.linalg.norm(m - m[i], axis=1))
    return o[(o.posicao == o.posicao[i]) & (o.id != x["id"])].sort_values("d")["id"].iloc[0]


def classificar(t, x):
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.preprocessing import StandardScaler

    s = StandardScaler()
    m = KNeighborsClassifier(n_neighbors=x["k"]).fit(s.fit_transform(obs(t)[X90]), obs(t)["posicao"])
    return pd.Series(m.predict(s.transform(t["sem_posicao"][X90])), index=t["sem_posicao"]["id"])


def acuracia(t, semente, k, padronizar=True):
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.preprocessing import StandardScaler

    xt, xv, yt, yv = train_test_split(obs(t)[X90], obs(t)["posicao"], test_size=0.3, random_state=semente)
    if padronizar:
        s = StandardScaler()
        xt, xv = s.fit_transform(xt), s.transform(xv)
    return KNeighborsClassifier(n_neighbors=k).fit(xt, yt).score(xv, yv)


def melhor_k(t, x):
    notas = {k: acuracia(t, x["semente"], k) for k in [int(v) for v in x["ks"].split(", ")]}
    return max(notas, key=notas.get)


SOLUCOES |= {
    "mais_parecido": lambda t, x: vizinhos(t, x, 1)[0][0],
    "tres_parecidos": lambda t, x: vizinhos(t, x, 3)[0],
    "distancia_mais_parecido": lambda t, x: round(vizinhos(t, x, 1)[1][0], 2),
    "parecido_mesma_posicao": mesma_posicao,
    "posicao_prevista": lambda t, x: classificar(t, x)[x["id"]],
    "quantos_na_posicao_prevista": lambda t, x: (classificar(t, x) == da_posicao(x)).sum(),
    "acuracia_knn": lambda t, x: round(acuracia(t, x["semente"], x["k"]), 2),
    "melhor_k": melhor_k,
    "sem_padronizar_parecido": lambda t, x: vizinhos(t, x, 1, False)[0][0],
    "mudam_com_padronizacao": lambda t, x: len(set(vizinhos(t, x, 5)[0]) & set(vizinhos(t, x, 5, False)[0])),
    "ganho_padronizacao": lambda t, x: round(
        acuracia(t, x["semente"], x["k"]) - acuracia(t, x["semente"], x["k"], False), 2
    ),
    "distancia_sem_padronizar": lambda t, x: obs(t)[X90].std().idxmax(),
}


# ------------------------------------------------------------ missão 10: árvore

XA = ["idade", "reputacao", "minutos", "gols_90", "assistencias_90", "desarmes_90", "taxa_passe"]


def arvore(t, p, df=None):
    from sklearn.tree import DecisionTreeClassifier

    df = t["negocios"] if df is None else df
    return DecisionTreeClassifier(max_depth=p, random_state=0).fit(df[XA], df["bom_negocio"])


def partes(t, semente):
    from sklearn.model_selection import train_test_split

    return train_test_split(t["negocios"][XA], t["negocios"]["bom_negocio"], test_size=0.3, random_state=semente)


def arvore_partes(t, semente, p):
    from sklearn.tree import DecisionTreeClassifier

    xt, xv, yt, yv = partes(t, semente)
    m = DecisionTreeClassifier(max_depth=p, random_state=0).fit(xt, yt)
    return m.score(xt, yt), m.score(xv, yv)


def marcados(t, p=3):
    c = t["candidatos"]
    return c[arvore(t, p).predict(c[XA]) == 1]


def folhas(t, x):
    a = arvore(t, 3).tree_
    return sum(v[0][1] > v[0][0] for f, v in zip(a.children_left, a.value, strict=True) if f == -1)


def melhor_profundidade(t, x):
    notas = {p: arvore_partes(t, x["semente"], p)[1] for p in range(1, 7)}
    return max(notas, key=notas.get)


SOLUCOES |= {
    "raiz": lambda t, x: XA[arvore(t, x["profundidade"]).tree_.feature[0]],
    "limiar_raiz": lambda t, x: round(arvore(t, 2).tree_.threshold[0], 2),
    "mais_importante": lambda t, x: (
        pd.Series(arvore(t, 4).feature_importances_, index=XA).drop(x["fora"].strip("`")).idxmax()
    ),
    "folhas_bom_negocio": folhas,
    "acuracia_da_arvore": lambda t, x: round(arvore_partes(t, x["semente"], x["profundidade"])[1], 2),
    "acuracia_no_treino": lambda t, x: round(
        arvore(t, x["profundidade"]).score(t["negocios"][XA], t["negocios"]["bom_negocio"]), 2
    ),
    "decorar": lambda t, x: round(arvore_partes(t, x["semente"], None)[0] - arvore_partes(t, x["semente"], None)[1], 2),
    "melhor_profundidade": melhor_profundidade,
    "quantos_bons": lambda t, x: len(marcados(t, x["profundidade"])),
    "bom_mais_barato": lambda t, x: marcados(t).query("posicao == @da_posicao(@x)").set_index("nome")["valor"].idxmin(),
    "custo_dos_bons": lambda t, x: marcados(t).query("valor <= @valor('R$ ' + @x['teto'])")["valor"].sum(),
    "bons_por_posicao": lambda t, x: marcados(t)["posicao"].value_counts().idxmax(),
}


# ------------------------------------------------------------ missão 11: random forest

XF = ["idade", "altura_cm", "reputacao", "minutos", "gols_90", "assistencias_90", "desarmes_90", "taxa_passe"]


def floresta(t, semente=None):
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.model_selection import train_test_split

    a = t["acompanhados"]
    if semente is None:
        return RandomForestRegressor(n_estimators=100, random_state=0).fit(a[XF], a["potencial"])
    xt, xv, yt, yv = train_test_split(a[XF], a["potencial"], test_size=0.3, random_state=semente)
    return RandomForestRegressor(n_estimators=100, random_state=0).fit(xt, yt), xv, yv


def importancias(t):
    return pd.Series(floresta(t).feature_importances_, index=XF).sort_values(ascending=False)


def mae_val(t, x):
    from sklearn.metrics import mean_absolute_error

    m, xv, yv = floresta(t, x["semente"])
    return round(mean_absolute_error(yv, m.predict(xv)), 2)


def potencial_previsto(t):
    from sklearn.ensemble import RandomForestRegressor

    a = t["acompanhados"]
    return RandomForestRegressor(n_estimators=300, random_state=1).fit(a[XF], a["potencial"]).predict(t["jovens"][XF])


SOLUCOES |= {
    "r2_floresta": lambda t, x: round((lambda m, xv, yv: m.score(xv, yv))(*floresta(t, x["semente"])), 2),
    "mae_floresta": mae_val,
    "potencial_de_um": lambda t, x: round(
        pd.Series(floresta(t).predict(t["jovens"][XF]), index=t["jovens"]["id"])[x["id"]], 2
    ),
    "quantos_promissores": lambda t, x: (floresta(t).predict(t["jovens"][XF]) >= x["limite"]).sum(),
    "mais_importante_floresta": lambda t, x: importancias(t).index[0],
    "segundo_mais_importante": lambda t, x: importancias(t).index[1],
    "importancia_idade": lambda t, x: round(importancias(t)[x["coluna"]], 2),
    "importancia_somada": lambda t, x: round(
        importancias(t)[["gols_90", "assistencias_90", "desarmes_90", "taxa_passe"]].sum(), 2
    ),
    "prever_potencial_mae": lambda t, x: potencial_previsto(t),
    "prever_potencial_rmse": lambda t, x: potencial_previsto(t),
    "prever_potencial_r2": lambda t, x: potencial_previsto(t),
    "prever_potencial_medae": lambda t, x: potencial_previsto(t),
}


# ------------------------------------------------------------ missão 12: agrupamento


def kmeans(t, k):
    from sklearn.cluster import KMeans
    from sklearn.preprocessing import StandardScaler

    o = obs(t).copy()
    s = StandardScaler()
    m = KMeans(n_clusters=k, random_state=0, n_init=10).fit(s.fit_transform(o[X90]))
    o["grupo"] = m.labels_
    return o, s, m


def do_grupo_de(t, k, linha):
    o = kmeans(t, k)[0]
    return o[o["grupo"] == o.loc[linha, "grupo"]]


def faltando(t, k):
    o, s, m = kmeans(t, k)
    falta = set(range(k)) - set(m.predict(s.transform(t["elenco"][X90])))
    return o, falta


def grupo_que_falta(t, x):
    o, falta = faltando(t, x["k"])
    return o[o["grupo"] == falta.pop()]


SOLUCOES |= {
    "maior_grupo": lambda t, x: kmeans(t, x["k"])[0]["grupo"].value_counts().max(),
    "menor_grupo": lambda t, x: kmeans(t, x["k"])[0]["grupo"].value_counts().min(),
    "inercia": lambda t, x: round(kmeans(t, x["k"])[2].inertia_, 1),
    "queda_inercia": lambda t, x: round(kmeans(t, x["a"])[2].inertia_ - kmeans(t, x["b"])[2].inertia_, 1),
    "grupo_do_artilheiro": lambda t, x: len(do_grupo_de(t, x["k"], obs(t)["gols_90"].idxmax())),
    "posicao_do_grupo": lambda t, x: (
        do_grupo_de(t, x["k"], obs(t)[x["coluna"]].idxmax())["posicao"].value_counts().idxmax()
    ),
    "media_do_grupo": lambda t, x: round(
        do_grupo_de(t, x["k"], obs(t).index[obs(t)["id"] == x["id"]][0])[x["coluna"]].mean(), 2
    ),
    "grupo_de_um_jogador": lambda t, x: len(do_grupo_de(t, x["k"], obs(t).index[obs(t)["id"] == x["id"]][0])),
    "perfil_que_falta": lambda t, x: len(grupo_que_falta(t, x)),
    "posicao_que_falta": lambda t, x: grupo_que_falta(t, x)["posicao"].value_counts().idxmax(),
    "reforco_do_perfil": lambda t, x: grupo_que_falta(t, x).set_index("nome")[x["coluna"]].idxmax(),
    "grupos_que_faltam": lambda t, x: len(faltando(t, x["k"])[1]),
}


# ------------------------------------------------------------ missão 13: comparar modelos

XP_ = [
    "idade",
    "altura_cm",
    "reputacao",
    "minutos",
    "gols_90",
    "assistencias_90",
    "passes_90",
    "desarmes_90",
    "taxa_passe",
]


def modelos():
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.linear_model import LinearRegression
    from sklearn.neighbors import KNeighborsRegressor
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.tree import DecisionTreeRegressor

    return {
        "linear": LinearRegression(),
        "knn": make_pipeline(StandardScaler(), KNeighborsRegressor(n_neighbors=5)),
        "arvore": DecisionTreeRegressor(max_depth=5, random_state=0),
        "floresta": RandomForestRegressor(n_estimators=100, random_state=0),
    }


_COMPARACOES: dict = {}


def comparar(t, cols=None, scoring="r2"):
    """O aluno roda uma vez e guarda numa variável; aqui o dicionário faz esse papel."""
    from sklearn.model_selection import cross_val_score

    a = t["avaliados"]
    cols = cols or XP_
    chave = (len(a), a["rendimento"].sum(), tuple(cols), scoring)
    if chave not in _COMPARACOES:
        _COMPARACOES[chave] = {
            n: cross_val_score(m, a[cols], a["rendimento"], cv=5, scoring=scoring) for n, m in modelos().items()
        }
    return _COMPARACOES[chave]


def melhor(t, x, maior=True):
    cols = [c.strip() for c in x["colunas"].split("`, `")]
    medias = {n: v.mean() for n, v in comparar(t, cols, x.get("scoring", "r2")).items()}
    return (max if maior else min)(medias, key=medias.get)


def rendimento(t):
    from sklearn.ensemble import RandomForestRegressor

    a = t["avaliados"]
    return RandomForestRegressor(n_estimators=300, random_state=2).fit(a[XP_], a["rendimento"]).predict(t["alvos"][XP_])


SOLUCOES |= {
    "melhor_modelo_r2": lambda t, x: melhor(t, x),
    "melhor_modelo_mae": lambda t, x: melhor(t, x),
    "pior_modelo": lambda t, x: melhor(t, x, False),
    "melhor_sem_reputacao": lambda t, x: melhor(t, x),
    "r2_do_melhor": lambda t, x: round(comparar(t)[x["modelo"]].mean(), 2),
    "desvio_da_floresta": lambda t, x: round(comparar(t)[x["modelo"]].std(), 2),
    "mae_do_modelo": lambda t, x: round(-comparar(t, scoring="neg_mean_absolute_error")[x["modelo"]].mean(), 2),
    "distancia_melhor_pior": lambda t, x: round(
        max(v.mean() for v in comparar(t).values()) - min(v.mean() for v in comparar(t).values()), 2
    ),
    "prever_rendimento_mae": lambda t, x: rendimento(t),
    "prever_rendimento_rmse": lambda t, x: rendimento(t),
    "prever_rendimento_r2": lambda t, x: rendimento(t),
    "prever_rendimento_medae": lambda t, x: rendimento(t),
}


# ------------------------------------------------------------ missão 14: a janela final


def reais_(texto):
    return int(texto.replace(".", ""))


def busca(df, grupos, orcamento, coluna="rendimento_previsto"):
    valor, alvo = df["valor"].to_dict(), df[coluna].to_dict()
    melhor, escolhido = -1, None
    for combo in grupos:
        if sum(valor[i] for i in combo) <= orcamento and sum(alvo[i] for i in combo) > melhor:
            melhor, escolhido = sum(alvo[i] for i in combo), combo
    return df.loc[list(escolhido)]


def trio(t, x, coluna="rendimento_previsto"):
    from itertools import combinations

    o = t["opcoes"]
    return busca(o, combinations(o.index, 3), reais_(x["orcamento"]), coluna)


def ids(linhas):
    return sorted(linhas["id"].tolist())


def setores(t, x):
    from itertools import product

    o = t["opcoes"]
    grupos = [o.index[o.posicao == p] for p in ("ZAG", "MEI", "ATA")]
    return ids(busca(o, product(*grupos), reais_(x["orcamento"])))


def dupla(t, x):
    from itertools import combinations

    o = t["opcoes"]
    jovens = o[o.idade <= x["idade"]]
    return ids(busca(o, combinations(jovens.index, 2), reais_(x["orcamento"])))


def custo_beneficio(t, x):
    o = t["opcoes"].assign(rpm=lambda d: d.rendimento_previsto / (d.valor / 1_000_000))
    return o[o.rendimento_previsto >= x["minimo"]].set_index("nome")["rpm"].idxmax()


SOLUCOES |= {
    "melhor_trio": lambda t, x: ids(trio(t, x)),
    "melhor_trio_posicoes": setores,
    "melhor_dupla_jovem": dupla,
    "soma_do_melhor_trio": lambda t, x: round(trio(t, x)["rendimento_previsto"].sum(), 1),
    "melhor_custo_beneficio": custo_beneficio,
    "sobra_do_orcamento": lambda t, x: reais_(x["orcamento"]) - trio(t, x)["valor"].sum(),
    "baratos_e_bons": lambda t, x: len(
        t["opcoes"].query("valor <= @reais_(@x['teto']) and rendimento_previsto >= @x['minimo']")
    ),
    "melhor_por_posicao": lambda t, x: (
        t["opcoes"]
        .query("posicao == @da_posicao(@x) and valor <= @reais_(@x['orcamento'])")
        .set_index("nome")["rendimento_previsto"]
        .idxmax()
    ),
    "trio_pela_reputacao": lambda t, x: ids(trio(t, x, "reputacao")),
    "perda_sem_analise": lambda t, x: round(
        trio(t, x)["rendimento_previsto"].sum() - trio(t, x, "reputacao")["rendimento_previsto"].sum(), 1
    ),
    "em_comum": lambda t, x: len(set(ids(trio(t, x))) & set(ids(trio(t, x, "reputacao")))),
    "reputacao_engana": lambda t, x: (t["opcoes"].rendimento_previsto - t["opcoes"].reputacao >= x["margem"]).sum(),
}


# ------------------------------------------------------------ os testes


def limpar_sujeira(t: pd.DataFrame, original: pd.DataFrame) -> pd.DataFrame:
    """O que o aviso da rodada pede: espaços, maiúsculas, vírgula decimal e repetições."""
    t = t.copy()
    for c in t.columns:
        if pd.api.types.is_float_dtype(original[c]):
            t[c] = pd.to_numeric(t[c].astype(str).str.replace(",", "."))
        elif not pd.api.types.is_numeric_dtype(original[c]):
            t[c] = t[c].str.strip().str.lower()
    t = t.drop_duplicates().reset_index(drop=True)
    return t.assign(posicao=t["posicao"].str.upper()) if "posicao" in t else t


@pytest.mark.parametrize(("modulo_id", "variacao"), TODAS)
def test_solucao_do_aluno_bate_com_o_gabarito(base, modulo_id, variacao):
    modulo = modulos.carregar(modulo_id)
    v = modulo.variacoes[variacao]
    feitas = 0
    for semente in SEMENTES:
        dados = gerar(base, modulo_id, semente)
        try:
            g = getattr(modulo.gerador, variacao)(dados, gerador(derivar("v", semente)))
        except Indefinida:
            continue
        feitas += 1
        gabarito = correcao.serializar(v["tipo"], g)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            solucao = SOLUCOES.get((modulo_id, variacao), SOLUCOES[variacao])
            resposta = em_json(solucao({n: ler(t) for n, t in dados.tabelas.items()}, g.textos))
        r = correcao.corrigir(v["tipo"], gabarito, v.get("correcao", {}), resposta)
        assert r.correta, (semente, resposta, g.valor if v["tipo"] != "previsoes" else "", g.aceitos, r.mensagem)
        if v["tipo"] == "previsoes":
            assert r.fracao >= 0.9, r.mensagem  # uma solução comum chega perto do modelo de referência
        if modulo.aceita_sujeira and not modulo.ja_vem_sujo:  # a opção de sujeira do modo campeonato
            rng = gerador(derivar("sujeira", semente))
            sujas = {
                n: ler(t) if modulo.tabelas[n].get("limpa") else limpar_sujeira(ler(sujar(t, rng)), t)
                for n, t in dados.tabelas.items()
            }
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                resposta = em_json(solucao(sujas, g.textos))
            r = correcao.corrigir(v["tipo"], gabarito, v.get("correcao", {}), resposta)
            assert r.correta, ("com sujeira", semente, r.mensagem, g.aceitos)
    assert feitas >= 8


@pytest.mark.parametrize("modulo_id", PRONTAS)
def test_dados_da_missao(base, modulo_id):
    """Amostra própria por pacote e nenhuma coluna da camada verdadeira à vista."""
    a, b = gerar(base, modulo_id, 1), gerar(base, modulo_id, 2)
    assert any(not a.tabelas[n].equals(b.tabelas[n]) for n in a.tabelas)
    for nome, tabela in a.tabelas.items():
        rotulo = {"potencial"} if nome == "acompanhados" else set()  # o rótulo do treino, de outros jogadores
        assert not {"nota", "potencial", "propensao"} - rotulo & set(tabela.columns)

"""Gera os notebooks-modelo, um por módulo. Uso: python notebooks/gerar.py

Os notebooks não têm enunciados nem dados: tudo vem do servidor pela biblioteca `liga`. Assim, dá para
mudar tarefas sem mexer neles. Um teste confere se os arquivos .ipynb correspondem a este script.
"""

import json
from pathlib import Path

PASTA = Path(__file__).parent
INSTALAR = """\
%pip install -q --no-index --no-deps --upgrade --find-links https://andrebatista.dev.br/liga-da-turma/cliente/ liga-da-turma

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import liga

liga.conectar()"""

MODULOS = {
    "01-limpeza-1.ipynb": {
        "titulo": "Primeiro contato e Limpeza I",
        "lembretes": """\
| Para | Use |
|---|---|
| Ver o tamanho, os tipos e os ausentes | `df.shape`, `df.info()`, `df.isna().sum()` |
| Encontrar e tirar repetições | `df.duplicated()`, `df.drop_duplicates(subset=...)` |
| Ver as formas de escrever um valor | `df["coluna"].value_counts(dropna=False)` |
| Padronizar textos | `df["coluna"].str.strip().str.lower()`, `.replace({...})` |
| Trocar vírgula por ponto e converter | `.str.replace(",", ".").astype(float)` |
| Preencher ou descartar ausentes | `.fillna(valor)`, `df.dropna(subset=...)` |""",
        "explorar": "df = liga.dados('cadastro')\ndf.info()\ndf.head()",
        "tarefas": ["t1", "t2", "t3"],
    },
    "02-limpeza-2.ipynb": {
        "titulo": "Limpeza II e Estatística descritiva",
        "lembretes": """\
| Para | Use |
|---|---|
| Resumir uma coluna | `df["coluna"].describe()` |
| Quartis e intervalo interquartil | `.quantile(0.25)`, `.quantile(0.75)` |
| Juntar tabelas | `a.merge(b, on="chave", how="left")` |
| Calcular por grupo | `df.groupby("grupo")["coluna"].agg(["mean", "size"])` |
| Filtrar com duas condições | `df[(df["a"] == 1) & (df["b"] > 2)]` |
| Medidas de forma | `.std()`, `.skew()`, `.kurt()`, `.mode()` |""",
        "explorar": "cobrancas = liga.dados('cobrancas')\njogadores = liga.dados('jogadores')\ncobrancas.describe()",
        "tarefas": ["t1", "t2", "t3"],
    },
    "03-visualizacao.ipynb": {
        "titulo": "Visualização",
        "lembretes": """\
| Para | Use |
|---|---|
| Histograma | `df["coluna"].plot.hist(bins=...)` |
| Barras de uma contagem | `df["coluna"].value_counts().plot.bar()` |
| Boxplot | `df["coluna"].plot.box()` ou `df.boxplot(column=..., by=...)` |
| Separar em faixas | `pd.cut(df["coluna"], limites, labels=[...])` |
| Títulos e eixos | `plt.title(...)`, `plt.xlabel(...)`, `plt.ylabel(...)` |
| Salvar a figura, para o relatório | `plt.savefig("grafico.png", dpi=150, bbox_inches="tight")` |""",
        "explorar": "finalizacoes = liga.dados('finalizacoes')\nfinalizacoes.head()",
        "tarefas": ["t1", "t2", "t3"],
        "grafico": True,
    },
    "04-correlacao.ipynb": {
        "titulo": "Correlação e relações",
        "lembretes": """\
| Para | Use |
|---|---|
| Correlação entre duas colunas | `df["a"].corr(df["b"])`, ou `method="spearman"` |
| Várias colunas contra uma | `df[colunas].corrwith(df["alvo"])` |
| Matriz de correlação | `df[colunas].corr()` |
| Heatmap | `plt.imshow(m, cmap="coolwarm", vmin=-1, vmax=1)` e `plt.colorbar()` |
| Dispersão | `df.plot.scatter(x="a", y="b")` |
| Todos contra todos | `pd.plotting.scatter_matrix(df[colunas])` |""",
        "explorar": "atuacoes = liga.dados('atuacoes')\npartidas = liga.dados('partidas')\natuacoes.describe()",
        "tarefas": ["t1", "t2", "t3"],
        "grafico": True,
    },
    "05-atributos.ipynb": {
        "titulo": "Engenharia de atributos",
        "lembretes": """\
| Para | Use |
|---|---|
| Somar por grupo | `df.groupby("nome")[["gols", "minutos"]].sum()` |
| Taxa por 90 minutos | `soma["gols"] / soma["minutos"] * 90` |
| Ordenar no tempo | `df.sort_values(["temporada", "jornada"])` |
| Média móvel | `serie.rolling(5).mean()` |
| One-hot encoding | `pd.get_dummies(df["coluna"], prefix="x", dtype=int)` |
| Normalizar e padronizar | `(x - x.min()) / (x.max() - x.min())`, `(x - x.mean()) / x.std()` |
| Faixas | `pd.cut(x, limites, labels=[...])` |""",
        "explorar": "atuacoes = liga.dados('atuacoes')\njogadores = liga.dados('jogadores')\natuacoes.head()",
        "tarefas": ["t1", "t2", "t3"],
    },
    "06-regressao-linear.ipynb": {
        "titulo": "Regressão linear",
        "lembretes": """\
| Para | Use |
|---|---|
| Ajustar | `from sklearn.linear_model import LinearRegression`; `modelo = LinearRegression().fit(X, y)` |
| X e y | `X = df[["a", "b"]]` (colchetes duplos) e `y = df["alvo"]` |
| Coeficientes | `modelo.coef_`, `modelo.intercept_` |
| Prever | `modelo.predict(X_novo)` |
| Métricas | `from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score` |
| Separar treino e teste | `from sklearn.model_selection import train_test_split` |
| Texto em números | `pd.get_dummies(df, columns=["posicao"], dtype=int)` |""",
        "explorar": "jogos = liga.dados('jogos')\ntreino = liga.dados('treino_atuacoes')\nteste = liga.dados('teste_atuacoes')\njogos.head()",
        "tarefas": ["t1", "t2", "t3"],
        "grafico": True,
    },
    "07-regressao-logistica.ipynb": {
        "titulo": "Regressão logística",
        "lembretes": """\
| Para | Use |
|---|---|
| Ajustar | `from sklearn.linear_model import LogisticRegression` |
| Padronizar e ajustar juntos | `from sklearn.pipeline import make_pipeline`; `make_pipeline(StandardScaler(), LogisticRegression())` |
| Classes desbalanceadas | `LogisticRegression(class_weight="balanced")` |
| Classe ou probabilidade | `modelo.predict(X)`, `modelo.predict_proba(X)[:, 1]` |
| Matriz de confusão | `from sklearn.metrics import confusion_matrix`, ou `pd.crosstab(real, previsto)` |
| Métricas | `precision_score`, `recall_score`, `f1_score`, `roc_auc_score`, de `sklearn.metrics` |""",
        "explorar": "historico = liga.dados('historico_lesoes')\nteste = liga.dados('teste_lesoes')\nsemana = liga.dados('semana')\ntriagem = liga.dados('triagem')\nhistorico['lesao'].value_counts(normalize=True)",
        "tarefas": ["t1", "t2", "t3"],
    },
}


def montar(modulo: dict) -> dict:
    celulas = []

    def texto(conteudo: str) -> None:
        celulas.append({"cell_type": "markdown", "metadata": {}, "source": conteudo})

    def codigo(conteudo: str) -> None:
        celulas.append(
            {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": conteudo}
        )

    texto(
        f"# Liga da turma: {modulo['titulo']}\n\n"
        "Antes de começar, salve uma cópia sua em **Arquivo > Salvar uma cópia no Drive**.\n\n"
        "Rode a célula abaixo. Ela instala a biblioteca do jogo e pede o seu token, que está na aba **Rodada** do "
        "jogo. O token é pessoal: não escreva ele numa célula."
    )
    codigo(INSTALAR)
    texto("## A rodada\n\nVeja as tarefas e as tabelas que o seu clube recebeu.")
    codigo("liga.tarefas()")
    codigo("liga.tabelas()")
    codigo(modulo["explorar"])
    texto(f"### Para lembrar\n\n{modulo['lembretes']}")
    texto(
        "## Aquecimento\n\nUma tarefa curta de revisão de um módulo que a turma já fez. Se for a primeira rodada da "
        "liga, não há aquecimento: siga para a próxima."
    )
    for tarefa in ["aq", *modulo["tarefas"]]:
        if tarefa != "aq":
            texto(f"## Tarefa {tarefa}")
        codigo(f'liga.enunciado("{tarefa}")')
        codigo("# Seu código\n\nresposta = ...")
        codigo(f'# liga.dica("{tarefa}")  # tire o # do começo se precisar de ajuda\nliga.enviar("{tarefa}", resposta)')
    fim = (
        "## Para terminar\n\nVolte ao jogo, na aba **Rodada**:\n\n1. tome a **decisão do clube** com base no que você "
        "descobriu;\n2. escreva o **relatório ao técnico**, em poucas linhas e sem jargão. Se quiser, anexe um gráfico."
    )
    if modulo.get("grafico"):
        fim += "\n\nPara baixar um gráfico, salve a figura e use a pasta de arquivos, à esquerda no Colab."
    texto(fim)
    codigo("liga.tarefas()")
    for n, celula in enumerate(celulas, 1):
        celula["id"] = f"celula-{n:02d}"
        celula["source"] = celula["source"].splitlines(keepends=True)
    return {
        "cells": celulas,
        "metadata": {
            "colab": {"provenance": []},
            "kernelspec": {"display_name": "Python 3", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def gerar() -> dict[str, str]:
    return {nome: json.dumps(montar(m), ensure_ascii=False, indent=1) + "\n" for nome, m in MODULOS.items()}


if __name__ == "__main__":
    for nome, conteudo in gerar().items():
        (PASTA / nome).write_text(conteudo, encoding="utf-8")
        print(nome)

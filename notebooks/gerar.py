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
    "08-knn.ipynb": {
        "titulo": "KNN",
        "lembretes": """\\
| Para | Use |
|---|---|
| KNN | `from sklearn.neighbors import KNeighborsClassifier, NearestNeighbors` |
| Padronizar e ajustar juntos | `make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=5))` |
| Distância entre duas linhas | `np.linalg.norm(a - b)` |
| Validação cruzada | `from sklearn.model_selection import cross_val_score`; `cross_val_score(modelo, X, y, cv=5, scoring="f1").mean()` |
| Vizinhos mais próximos | `NearestNeighbors(n_neighbors=2).fit(X).kneighbors(X_linha)` |""",
        "explorar": "historico = liga.dados('historico_lesoes')\nteste = liga.dados('teste_lesoes')\nsemana = liga.dados('semana')\nATRIBUTOS = ['idade', 'minutos_semana', 'carga', 'sprints', 'dias_descanso', 'dor_relatada', 'lesoes_anteriores']\nhistorico.head()\nperfil = liga.dados('perfil')",
        "tarefas": ["t1", "t2", "t3"],
    },
    "09-arvore.ipynb": {
        "titulo": "Árvore de decisão",
        "lembretes": """\\
| Para | Use |
|---|---|
| Árvore | `from sklearn.tree import DecisionTreeClassifier, plot_tree, export_text` |
| Limitar o tamanho | `max_depth=3`, `min_samples_leaf=10` |
| Desenhar | `plot_tree(modelo, feature_names=ATRIBUTOS, class_names=["ok", "lesão"], filled=True)` |
| Regras em texto | `print(export_text(modelo, feature_names=ATRIBUTOS))` |
| Importância | `pd.Series(modelo.feature_importances_, index=ATRIBUTOS)` |
| Treino e validação | `from sklearn.model_selection import cross_validate` |""",
        "explorar": "historico = liga.dados('historico_lesoes')\nteste = liga.dados('teste_lesoes')\nsemana = liga.dados('semana')\nATRIBUTOS = ['idade', 'minutos_semana', 'carga', 'sprints', 'dias_descanso', 'dor_relatada', 'lesoes_anteriores']\nhistorico.head()",
        "tarefas": ["t1", "t2", "t3"],
        "grafico": True,
    },
    "10-random-forest.ipynb": {
        "titulo": "Random Forest",
        "lembretes": """\\
| Para | Use |
|---|---|
| Floresta | `from sklearn.ensemble import RandomForestClassifier` |
| Configuração | `RandomForestClassifier(n_estimators=50, min_samples_leaf=5, class_weight="balanced", random_state=0)` |
| Importância | `pd.Series(modelo.feature_importances_, index=ATRIBUTOS).sort_values().plot.barh()` |
| Comparar modelos | um dicionário de modelos e um laço com `cross_val_score(..., cv=5, scoring="f1")` |""",
        "explorar": "historico = liga.dados('historico_lesoes')\nteste = liga.dados('teste_lesoes')\nsemana = liga.dados('semana')\nATRIBUTOS = ['idade', 'minutos_semana', 'carga', 'sprints', 'dias_descanso', 'dor_relatada', 'lesoes_anteriores']\nhistorico.head()",
        "tarefas": ["t1", "t2", "t3"],
        "grafico": True,
    },
    "11-agrupamento.ipynb": {
        "titulo": "Agrupamento",
        "lembretes": """\\
| Para | Use |
|---|---|
| K-means | `from sklearn.cluster import KMeans`; `KMeans(n_clusters=4, n_init=10, random_state=0).fit(X)` |
| Padronizar | `X = StandardScaler().fit_transform(df[colunas])` |
| Grupo de cada linha | `modelo.labels_` |
| Centros e inércia | `modelo.cluster_centers_`, `modelo.inertia_` |
| Silhueta | `from sklearn.metrics import silhouette_score`; `silhouette_score(X, modelo.labels_)` |
| Perfil dos grupos | `df.assign(grupo=modelo.labels_).groupby("grupo")[colunas].mean()` |""",
        "explorar": "times = liga.dados('times')\nATRIBUTOS = ['posse', 'precisao_passe', 'faltas', 'desarmes', 'bola_parada']\ntimes.head()",
        "tarefas": ["t1", "t2", "t3"],
        "grafico": True,
    },
    "12-pycaret.ipynb": {
        "titulo": "PyCaret",
        "pycaret": True,
        "lembretes": """\\
| Para | Use |
|---|---|
| Preparar | `from pycaret.classification import ClassificationExperiment` |
| Configurar e ajustar | `exp = ClassificationExperiment(target="lesao", session_id=1, fold=5)`; `exp.fit(treino)` |
| Comparar modelos | `resultado = exp.compare_models(sort="F1")`; `resultado.leaderboard` |
| Melhor modelo | `resultado.best` |
| Prever | `exp.predict_model(resultado.best, teste).predictions["prediction_label"]` |
| Regressão | `from pycaret.regression import RegressionExperiment` |""",
        "explorar": "historico = liga.dados('historico_lesoes')\nteste = liga.dados('teste_lesoes')\nsemana = liga.dados('semana')\nATRIBUTOS = ['idade', 'minutos_semana', 'carga', 'sprints', 'dias_descanso', 'dor_relatada', 'lesoes_anteriores']\nhistorico.head()\ntreino_atuacoes = liga.dados('treino_atuacoes')\nteste_atuacoes = liga.dados('teste_atuacoes')",
        "tarefas": ["t1", "t2", "t3"],
    },
    "13-extra.ipynb": {
        "titulo": "Séries temporais e anomalias",
        "lembretes": """\\
| Para | Use |
|---|---|
| Média móvel | `serie.rolling(5).mean()`; só as anteriores: `.shift(1)` |
| Diferença entre seguidas | `serie.diff()` |
| Tendência linear | `np.polyfit(x, y, 1)` |
| Z-score | `(c - c.mean()) / c.std()` |
| Comparar com o mesmo dia da semana | `df.groupby("dia_semana")["carga"].transform("median")` |
| Desenhar a série | `df.plot(x="dia", y="carga")` |""",
        "explorar": "partidas = liga.dados('partidas')\ncarga = liga.dados('carga_diaria')\nproximos = liga.dados('proximos_dias')\ncarga.plot(x='dia', y='carga', figsize=(12, 3))",
        "tarefas": ["t1", "t2", "t3"],
        "grafico": True,
    },
}


def montar(modulo: dict, missao: int | None = None) -> dict:
    celulas = []

    def texto(conteudo: str) -> None:
        celulas.append({"cell_type": "markdown", "metadata": {}, "source": conteudo})

    def codigo(conteudo: str) -> None:
        celulas.append(
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": conteudo,
            }
        )

    texto(
        f"# Liga da turma: {modulo['titulo']}\n\n"
        "Antes de começar, salve uma cópia sua em **Arquivo > Salvar uma cópia no Drive**.\n\n"
        "Rode a célula abaixo. Ela instala a biblioteca do jogo e pede o seu token, que está na aba **Rodada** do "
        "jogo. O token é pessoal: não escreva ele numa célula."
    )
    codigo(_instalar(missao))
    if modulo.get("pycaret"):
        texto(
            "Instale também o PyCaret. Leva um ou dois minutos. Se o Colab pedir para reiniciar a sessão, reinicie e rode "
            "as células de novo, de cima para baixo."
        )
        codigo('%pip install -q --pre "pycaret==4.0.0a8"')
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
        codigo(
            f'# liga.dica("{tarefa}")  # tire o # do começo se precisar de ajuda\nliga.enviar("{tarefa}", resposta)'
        )
    fim = (
        "## Para terminar\n\nVolte ao jogo, na aba **Rodada**:\n\n1. tome a **decisão do clube** com base no que você "
        "descobriu;\n2. escreva o **relatório ao técnico**, em poucas linhas e sem jargão. Se quiser, anexe um gráfico."
    )
    if modulo.get("grafico"):
        fim += "\n\nPara baixar um gráfico, salve a figura e use a pasta de arquivos, à esquerda no Colab."
    texto(fim)
    codigo("liga.tarefas()")
    return _notebook(celulas)


def _instalar(missao: int | None) -> str:
    """No modo carreira, cada notebook conecta direto na sua missão."""
    return (
        INSTALAR
        if missao is None
        else INSTALAR.replace("liga.conectar()", f"liga.conectar(missao={missao})")
    )


def montar_abertura() -> dict:
    """Missão 1 do modo carreira: o primeiro contato com o mercado e o primeiro relatório de scouting."""
    celulas = []

    def texto(conteudo: str) -> None:
        celulas.append({"cell_type": "markdown", "metadata": {}, "source": conteudo})

    def codigo(conteudo: str) -> None:
        celulas.append(
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": conteudo,
            }
        )

    texto(
        "# Liga da turma: Missão 1, o mercado\n\n"
        "Antes de começar, salve uma cópia sua em **Arquivo > Salvar uma cópia no Drive**.\n\n"
        "O seu clube é pequeno e o caixa é curto. Nesta primeira missão você conhece a base de jogadores do "
        "mercado e envia o seu primeiro relatório de scouting. Rode a célula abaixo: ela instala a biblioteca do "
        "jogo e pede o seu token (ele fica na aba **Rodada** do jogo)."
    )
    codigo(_instalar(1))
    texto("## As tarefas")
    codigo("liga.tarefas()")
    codigo("mercado = liga.dados('mercado')\nmercado.head()")
    texto("## Tarefa 1")
    codigo("liga.enunciado('t1')")
    codigo("# Seu código\n\nresposta = None\nliga.enviar('t1', resposta)")
    texto("## Tarefa 2")
    codigo("liga.enunciado('t2')")
    codigo("# Seu código\n\nresposta = None\nliga.enviar('t2', resposta)")
    texto("## Tarefa 3")
    codigo("liga.enunciado('t3')")
    codigo("# Seu código\n\nresposta = None\nliga.enviar('t3', resposta)")
    texto(
        "## O primeiro relatório de scouting\n\n"
        "Escolha de 1 a 10 jogadores que reforçariam o seu elenco e explique por quê. A tarefa `sc` se completa "
        "sozinha quando o relatório chega. Depois, use o notebook de scouting antes de cada missão."
    )
    codigo("liga.meu_elenco()")
    codigo(
        "alvos = mercado.sort_values('gols', ascending=False)['id'].head(3)\n"
        'justificativa = "Escreva aqui, em poucas linhas, por que estes jogadores."\n'
        "liga.scouting(alvos, justificativa)"
    )
    codigo("liga.tarefas()")
    return _notebook(celulas)


def _notebook(celulas: list[dict]) -> dict:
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


def montar_scouting() -> dict:
    """O notebook do departamento de scouting: rodado antes de cada missão, no modo carreira."""
    celulas = []

    def texto(conteudo: str) -> None:
        celulas.append({"cell_type": "markdown", "metadata": {}, "source": conteudo})

    def codigo(conteudo: str) -> None:
        celulas.append(
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": conteudo,
            }
        )

    texto(
        "# Liga da turma: Departamento de scouting\n\n"
        "Este notebook é a automação do seu scouting. Salve uma cópia sua em **Arquivo > Salvar uma cópia no "
        "Drive** e rode tudo **antes de cada missão**: cada relatório enviado entre uma missão e outra rende "
        "R$ 100 mil, e três seguidos melhoram os dados que o olheiro entrega.\n\n"
        "Contratações acima de R$ 500 mil só são liberadas para jogadores que estejam entre os alvos de um "
        "relatório seu. Nenhuma contratação importante acontece sem análise de dados."
    )
    codigo(INSTALAR)
    texto("## O seu clube")
    codigo("liga.carreira()\nelenco = liga.meu_elenco()\nelenco")
    texto(
        "## A base de jogadores\n\n"
        "`mercado` tem um jogador por linha; `temporadas`, um jogador por temporada. Junte as duas pela coluna "
        "`id`. As colunas dependem do nível do seu scouting, e os números do olheiro têm erro: quanto maior o "
        "nível, menor o erro."
    )
    codigo("base = liga.mercado()\ntemps = liga.temporadas()\nbase.head()")
    texto(
        "## Indicadores\n\n"
        "A reputação (e o preço) exagera os gols e a juventude e ignora os minutos jogados. Compare por 90 "
        "minutos e desconfie de quem jogou pouco."
    )
    codigo(
        "por_jogador = temps.groupby('id')[['minutos', 'gols', 'assistencias']].sum().reset_index()\n"
        "dados = base.merge(por_jogador, on='id')\n"
        "dados = dados[dados['minutos'] >= 900].copy()\n"
        "dados['gols_90'] = dados['gols'] / dados['minutos'] * 90\n"
        "dados['valor_mi'] = dados['valor'] / 1e6\n"
        "dados.sort_values('gols_90', ascending=False).head(10)"
    )
    texto(
        "## A sua análise\n\n"
        "Escolha uma posição que o seu elenco precisa reforçar, crie os indicadores que fazem sentido para ela "
        "e encontre jogadores bons e baratos. Use o que aprendeu nos módulos: limpeza, gráficos, correlação, "
        "modelos."
    )
    codigo(
        "# Seu código\n\ncandidatos = dados[dados['posicao'] == 'ATA']\ncandidatos.head()"
    )
    texto(
        "## O relatório\n\n"
        "Informe os `id` dos jogadores analisados (até 10) e explique, em poucas linhas, por que eles. Depois, "
        "contrate pelo jogo, na aba **Mercado**."
    )
    codigo(
        "alvos = candidatos['id'].head(3)\n"
        'justificativa = "Escreva aqui, em poucas linhas, por que estes jogadores."\n'
        "liga.scouting(alvos, justificativa)"
    )
    return _notebook(celulas)


def gerar() -> dict[str, str]:
    # No modo carreira, o notebook do módulo n da lista é a missão n + 1 (a missão 1 é a abertura)
    notebooks = {
        nome: montar(m, missao=k + 2) for k, (nome, m) in enumerate(MODULOS.items())
    }
    notebooks |= {
        "00-abertura.ipynb": montar_abertura(),
        "14-scouting.ipynb": montar_scouting(),
    }
    return {
        nome: json.dumps(n, ensure_ascii=False, indent=1) + "\n"
        for nome, n in notebooks.items()
    }


if __name__ == "__main__":
    for nome, conteudo in gerar().items():
        (PASTA / nome).write_text(conteudo, encoding="utf-8")
        print(nome)

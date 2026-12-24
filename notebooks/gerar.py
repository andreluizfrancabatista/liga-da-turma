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
        "titulo": "A planilha do olheiro (Limpeza I)",
        "lembretes": """\
| Para | Use |
|---|---|
| Ver o tamanho, os tipos e os ausentes | `df.shape`, `df.info()`, `df.isna().sum()` |
| Encontrar e tirar repetições | `df.duplicated()`, `df.drop_duplicates()`, `df.drop_duplicates(subset="id")` |
| Contar valores diferentes | `df["coluna"].nunique()`, `df["coluna"].value_counts()` |
| Padronizar textos | `df["coluna"].str.strip().str.lower()`, `.replace({...})` |
| Filtrar e contar | `(df["coluna"] == valor).sum()` |""",
        "explorar": "planilha = liga.dados('planilha')\nplanilha.info()\nplanilha.head(10)",
        "tarefas": ["t1", "t2", "t3"],
    },
    "02-limpeza-2.ipynb": {
        "titulo": "Números que vieram como texto (Limpeza II)",
        "lembretes": """\
| Para | Use |
|---|---|
| Aplicar uma função a cada valor | `df["coluna"].apply(funcao)` |
| Trocar partes de um texto | `texto.replace("R$", "").strip()`, `texto.endswith("mi")` |
| Converter texto em número | `float(texto.replace(",", "."))` |
| Juntar tabelas | `a.merge(b, on="id")`, `how="left"` para manter todos de `a` |
| Quem está numa lista | `df["id"].isin(outra["id"])` |
| Somar por grupo | `df.groupby("nome")["gols"].sum()` |""",
        "explorar": "contratos = liga.dados('contratos')\ntemporadas = liga.dados('temporadas')\ncontratos.head(10)",
        "tarefas": ["t1", "t2", "t3"],
    },
    "03-visualizacao.ipynb": {
        "titulo": "Gráficos do mercado (Visualização)",
        "lembretes": """\
| Para | Use |
|---|---|
| Barras de uma média por grupo | `df.groupby("posicao")["valor"].mean().plot.bar()` |
| Barras de uma contagem | `df["coluna"].value_counts().plot.bar()` |
| Histograma com faixas escolhidas | `df["coluna"].plot.hist(bins=[16, 20, 24, 28])` |
| Contar por faixa | `pd.cut(df["coluna"], bins=[...], right=False).value_counts()` |
| Dispersão | `df.plot.scatter(x="idade", y="reputacao")` |
| Títulos e eixos | `plt.title(...)`, `plt.xlabel(...)`, `plt.ylabel(...)` |""",
        "explorar": "observados = liga.dados('observados')\nobservados.plot.scatter(x='idade', y='reputacao')",
        "tarefas": ["t1", "t2", "t3"],
        "grafico": True,
    },
    "04-correlacao.ipynb": {
        "titulo": "O que acompanha a reputação (Correlação)",
        "lembretes": """\
| Para | Use |
|---|---|
| Correlação entre duas colunas | `df["a"].corr(df["b"])` |
| Correlação de várias com uma | `df[["a", "b", "c"]].corrwith(df["alvo"])` |
| Matriz de correlação | `df[["a", "b", "c"]].corr()` |
| Correlação de postos | `df["a"].corr(df["b"], method="spearman")` |
| Valor absoluto | `.abs()` |""",
        "explorar": "observados = liga.dados('observados')\nobservados.select_dtypes('number').corr().round(2)",
        "tarefas": ["t1", "t2", "t3"],
    },
    "05-atributos.ipynb": {
        "titulo": "Indicadores do olheiro (Criação de atributos)",
        "lembretes": """\
| Para | Use |
|---|---|
| Somar as temporadas de cada jogador | `temporadas.groupby("id", as_index=False).sum()` |
| Juntar com o cadastro | `cadastro.merge(somas, on="id", how="left")` |
| Indicador por 90 minutos | `df["gols"] / df["minutos"] * 90` |
| Preço por gol | `df["valor"] / df["gols"]` (filtre antes quem tem gol) |
| Mínimo de minutos | `df[df["minutos"] >= 900]` |
| Mediana | `.median()` |""",
        "explorar": "cadastro = liga.dados('cadastro')\ntemporadas = liga.dados('temporadas')\ntemporadas.head(9)",
        "tarefas": ["t1", "t2", "t3"],
    },
    "06-regressao-linear.ipynb": {
        "titulo": "A reputação que os números justificam (Regressão linear)",
        "lembretes": """\
| Para | Use |
|---|---|
| Treinar | `from sklearn.linear_model import LinearRegression`; `modelo = LinearRegression().fit(X, y)` |
| Coeficientes e intercepto | `modelo.coef_`, `modelo.intercept_` |
| R² | `modelo.score(X, y)` |
| Prever | `modelo.predict(X)` |
| Resíduo | `y - modelo.predict(X)` |""",
        "explorar": "from sklearn.linear_model import LinearRegression\n\nobservados = liga.dados('observados')\nobservados.plot.scatter(x='minutos', y='reputacao')",
        "tarefas": ["t1", "t2", "t3"],
    },
    "07-regressao-logistica.ipynb": {
        "titulo": "Quem vai se lesionar (Regressão logística)",
        "lembretes": """\
| Para | Use |
|---|---|
| Treinar | `from sklearn.linear_model import LogisticRegression`; `LogisticRegression(max_iter=1000).fit(X, y)` |
| Acurácia | `modelo.score(X, y)` |
| Probabilidades | `modelo.predict_proba(X)[:, 1]` |
| Matriz de confusão | `from sklearn.metrics import confusion_matrix`; `confusion_matrix(y, previsto)` |
| Recall | `from sklearn.metrics import recall_score` |
| Separar treino e validação | `from sklearn.model_selection import train_test_split` |
| Padronizar | `from sklearn.preprocessing import StandardScaler`; `make_pipeline(StandardScaler(), modelo)` |""",
        "explorar": "historico = liga.dados('historico')\ncandidatos = liga.dados('candidatos')\nhistorico['lesionou'].value_counts()",
        "tarefas": ["t1", "t2", "t3"],
    },
    "08-knn.ipynb": {
        "titulo": "O substituto mais parecido (KNN)",
        "lembretes": """\
| Para | Use |
|---|---|
| Padronizar | `from sklearn.preprocessing import StandardScaler`; `scaler.fit_transform(X)`, `scaler.transform(outro)` |
| Vizinhos mais próximos | `from sklearn.neighbors import NearestNeighbors`; `.fit(X).kneighbors(X[[i]])` |
| Classificar pelos vizinhos | `from sklearn.neighbors import KNeighborsClassifier` |
| Distância até um jogador | `np.linalg.norm(X - X[i], axis=1)` |
| Separar treino e validação | `from sklearn.model_selection import train_test_split` |""",
        "explorar": "observados = liga.dados('observados')\nsem_posicao = liga.dados('sem_posicao')\nobservados.describe()",
        "tarefas": ["t1", "t2", "t3"],
    },
    "09-arvore.ipynb": {
        "titulo": "Bons negócios (Árvore de decisão)",
        "lembretes": """\
| Para | Use |
|---|---|
| Treinar | `from sklearn.tree import DecisionTreeClassifier`; `DecisionTreeClassifier(max_depth=3, random_state=0)` |
| Desenhar a árvore | `from sklearn.tree import plot_tree`; `plot_tree(modelo, feature_names=colunas, filled=True)` |
| Atributo e corte da raiz | `modelo.tree_.feature[0]`, `modelo.tree_.threshold[0]` |
| Importâncias | `pd.Series(modelo.feature_importances_, index=colunas)` |
| Separar treino e validação | `from sklearn.model_selection import train_test_split` |""",
        "explorar": "negocios = liga.dados('negocios')\ncandidatos = liga.dados('candidatos')\nnegocios['bom_negocio'].value_counts()",
        "tarefas": ["t1", "t2", "t3"],
        "grafico": True,
    },
    "10-random-forest.ipynb": {
        "titulo": "Até onde ele vai chegar (Random forest)",
        "lembretes": """\
| Para | Use |
|---|---|
| Treinar | `from sklearn.ensemble import RandomForestRegressor`; `RandomForestRegressor(n_estimators=100, random_state=0)` |
| R² e erro médio | `modelo.score(X, y)`; `from sklearn.metrics import mean_absolute_error` |
| Importâncias | `pd.Series(modelo.feature_importances_, index=colunas).sort_values()` |
| Separar treino e validação | `from sklearn.model_selection import train_test_split` |""",
        "explorar": "acompanhados = liga.dados('acompanhados')\njovens = liga.dados('jovens')\nacompanhados.plot.scatter(x='idade', y='potencial')",
        "tarefas": ["t1", "t2", "t3"],
    },
    "11-agrupamento.ipynb": {
        "titulo": "Perfis de jogador (Agrupamento)",
        "lembretes": """\
| Para | Use |
|---|---|
| Padronizar | `from sklearn.preprocessing import StandardScaler` |
| Agrupar | `from sklearn.cluster import KMeans`; `KMeans(n_clusters=4, random_state=0, n_init=10)` |
| Grupo de cada linha | `modelo.fit_predict(X)` ou `modelo.labels_` |
| Inércia | `modelo.inertia_` |
| Colocar outros jogadores nos grupos | `modelo.predict(scaler.transform(outros))` |
| Perfil de cada grupo | `df.groupby("grupo")[colunas].mean()` |""",
        "explorar": "observados = liga.dados('observados')\nelenco = liga.dados('elenco')\nelenco",
        "tarefas": ["t1", "t2", "t3"],
    },
    "12-pycaret.ipynb": {
        "titulo": "Comparar modelos (PyCaret)",
        "lembretes": """\
| Para | Use |
|---|---|
| Validação cruzada | `from sklearn.model_selection import cross_val_score`; `cross_val_score(modelo, X, y, cv=5, scoring="r2")` |
| Média e desvio das dobras | `.mean()`, `.std()` |
| Preparar no PyCaret | `from pycaret.regression import *`; `setup(df, target="rendimento", ignore_features=["id", "nome"])` |
| Comparar no PyCaret | `melhor = compare_models()` |
| Prever no PyCaret | `predict_model(melhor, data=alvos)["prediction_label"]` |""",
        "explorar": "avaliados = liga.dados('avaliados')\nalvos = liga.dados('alvos')\navaliados.describe()",
        "tarefas": ["t1", "t2", "t3"],
        "pycaret": True,
    },
    "13-extra.ipynb": {
        "titulo": "A janela final",
        "lembretes": """\
| Para | Use |
|---|---|
| Todos os trios de uma lista | `from itertools import combinations`; `combinations(df.index, 3)` |
| Um de cada grupo | `from itertools import product`; `product(a.index, b.index, c.index)` |
| Somar linhas escolhidas | `df.loc[list(trio), "valor"].sum()` |
| Custo-benefício | `df["rendimento_previsto"] / (df["valor"] / 1_000_000)` |""",
        "explorar": "opcoes = liga.dados('opcoes')\nopcoes.sort_values('rendimento_previsto', ascending=False).head(10)",
        "tarefas": ["t1", "t2", "t3"],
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
    texto(
        "## A missão\n\nVeja as tarefas e as tabelas que você recebeu. Os dados são só seus: cada aluno recebe outra amostra do mercado."
    )
    codigo("liga.tarefas()")
    codigo("liga.tabelas()")
    codigo(modulo["explorar"])
    texto(f"### Para lembrar\n\n{modulo['lembretes']}")
    for tarefa in modulo["tarefas"]:
        texto(f"## Tarefa {tarefa}")
        codigo(f'liga.enunciado("{tarefa}")')
        codigo("# Seu código\n\nresposta = ...")
        codigo(f'# liga.dica("{tarefa}")  # tire o # do começo se precisar de ajuda\nliga.enviar("{tarefa}", resposta)')
    fim = (
        "## Para terminar\n\nVolte ao jogo, na aba **Missões**, e escreva o **relatório ao técnico**: o que os dados "
        "mostram e que contratação você faria, em poucas linhas e sem jargão. Se quiser, anexe um gráfico. Quando o "
        "professor corrigir o relatório, o seu estadual joga as próximas rodadas, com o XP da missão completo."
    )
    if modulo.get("grafico"):
        fim += "\n\nPara baixar um gráfico, salve a figura e use a pasta de arquivos, à esquerda no Colab."
    texto(fim)
    codigo("liga.tarefas()")
    return _notebook(celulas)


def _instalar(missao: int | None) -> str:
    """No modo carreira, cada notebook conecta direto na sua missão."""
    return INSTALAR if missao is None else INSTALAR.replace("liga.conectar()", f"liga.conectar(missao={missao})")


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
        "Veja o seu elenco, descubra a posição mais fraca e procure na tabela `mercado` de 1 a 10 jogadores que "
        "reforçariam o time. Use o que fez nas tarefas: filtrar, ordenar, comparar preço e gols.\n\n"
        "Os jogadores que você listar ficam **analisados**: no jogo, na aba **Mercado**, eles ganham essa marca. "
        "Só dá para contratar alguém que vale mais de R$ 500 mil se ele foi analisado. A tarefa `sc` se completa "
        "sozinha quando o relatório chega. Depois, use o notebook de scouting antes de cada missão."
    )
    codigo("liga.meu_elenco()")
    codigo("# Seu código: encontre os jogadores e anote os ids\n\nmercado.head()")
    codigo(
        "alvos = []  # escreva os ids que você escolheu, separados por vírgula, por exemplo: [154, 872, 1203]\n"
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
    codigo("# Seu código\n\ncandidatos = dados[dados['posicao'] == 'ATA']\ncandidatos.head()")
    texto(
        "## O relatório\n\n"
        "Informe os `id` dos jogadores que você analisou (até 10) e explique, em poucas linhas, por que eles. Eles "
        "ficam marcados como **analisados** na aba **Mercado** do jogo, onde você pode contratá-los (acima de "
        "R$ 500 mil, só jogador analisado)."
    )
    codigo(
        "alvos = []  # escreva os ids que você escolheu, separados por vírgula, por exemplo: [154, 872, 1203]\n"
        'justificativa = "Escreva aqui, em poucas linhas, por que estes jogadores."\n'
        "liga.scouting(alvos, justificativa)"
    )
    return _notebook(celulas)


def gerar() -> dict[str, str]:
    # No modo carreira, o notebook do módulo n da lista é a missão n + 1 (a missão 1 é a abertura)
    notebooks = {nome: montar(m, missao=k + 2) for k, (nome, m) in enumerate(MODULOS.items())}
    notebooks |= {
        "00-abertura.ipynb": montar_abertura(),
        "14-scouting.ipynb": montar_scouting(),
    }
    return {nome: json.dumps(n, ensure_ascii=False, indent=1) + "\n" for nome, n in notebooks.items()}


if __name__ == "__main__":
    for nome, conteudo in gerar().items():
        (PASTA / nome).write_text(conteudo, encoding="utf-8")
        print(nome)

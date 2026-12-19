"""Confere os gabaritos com soluções escritas como um aluno escreveria, a partir do mesmo CSV que ele recebe."""

import io

import numpy as np
import pandas as pd
import pytest

from app import modulos
from app.modulos.base import Contexto, Dados, Indefinida, sujar
from app.servicos import atividades, correcao
from app.simulacao import calendario, elenco, motor
from app.simulacao.sementes import derivar, gerador

SEMENTES = range(12)
CORTES = [0, 15, 30, 45, 60, 75, 90]
FAIXAS = ["1-15", "16-30", "31-45", "46-60", "61-75", "76-90"]
COM_CONTEUDO = [m for m in modulos.MODULOS if modulos.disponivel(m)]
TODAS = [(m, v) for m in COM_CONTEUDO for v in modulos.carregar(m).variacoes]


@pytest.fixture(scope="module")
def temporada():
    rng = gerador(derivar("teste", "temporada"))
    times = []
    for i in range(1, 7):
        t = elenco.Time(id=i, jogadores=elenco.gerar_jogadores(rng), **elenco.gerar_perfil(rng))
        for j in t.jogadores:
            j.id += 100 * i
        times.append(t)
    partidas = []
    for jornada in range(1, 31):
        for a, b in calendario.confrontos(6, jornada):
            p = motor.simular(derivar("teste", jornada, a), times[a], times[b])
            partidas.append(
                {"temporada": 0, "jornada": jornada, "mandante_id": times[a].id, "visitante_id": times[b].id,
                 "estatisticas": p.estatisticas, "eventos": p.eventos}
            )  # fmt: skip
    return times, partidas


def gerar(temporada, modulo_id: str, semente: int) -> Dados:
    times, partidas = temporada
    clube, rival = times[semente % 6], times[(semente + 1) % 6]

    def de(i):
        return [p for p in partidas if i in (p["mandante_id"], p["visitante_id"])]

    contexto = Contexto(
        rng=gerador(derivar("teste", modulo_id, semente)), clube_id=clube.id, adversario_id=rival.id,
        jogadores=clube.jogadores, partidas=de(clube.id), partidas_adversario=de(rival.id),
        nomes={j.id: j.nome for t in (clube, rival) for j in t.jogadores},
    )  # fmt: skip
    return atividades._como_o_aluno_le(modulos.carregar(modulo_id).gerador.gerar(contexto))


def ler(tabela: pd.DataFrame) -> pd.DataFrame:
    return pd.read_csv(io.StringIO(tabela.to_csv(index=False)))


# ------------------------------------------------------------ soluções
SIGLAS = {"goleiro": "GOL", "zagueiro": "ZAG", "lateral": "LAT", "volante": "VOL", "meia": "MEI", "atacante": "ATA"}


def cadastro_limpo(t):
    df = t["cadastro"].drop_duplicates("registro").copy()
    df["posicao"] = df["posicao"].str.strip().str.lower().replace(SIGLAS).str.upper()
    df["pe"] = df["pe"].str.strip().str.lower()
    altura = df["altura"].astype(str).str.replace(",", ".").astype(float)
    df["altura_cm"] = altura.where(altura > 3, altura * 100)
    return df


def tres_primeiros(t, x):
    j = t["cobrancas"].merge(t["jogadores"], on="jogador_id")
    g = j[j.tipo == "penalti"].groupby("nome").convertida.agg(["mean", "size"])
    return g[g["size"] >= 10].sort_values("mean", ascending=False).index[:3].tolist()


def sem_erros_do_radar(t):
    v = t["cobrancas"].velocidade_kmh
    q1, q3 = np.percentile(v, [25, 75])
    return v, (v >= q1 - 1.5 * (q3 - q1)) & (v <= q3 + 1.5 * (q3 - q1))


def rival(t, x):
    df = t["atuacoes_adversario"]
    return df[(df.posicao == x["sigla"]) & (df.minutos >= 60)]


def melhor_posicao(t, x):
    j = t["cobrancas"].merge(t["jogadores"], on="jogador_id")
    g = j[j.tipo == x["valor"]].groupby("posicao").convertida.agg(["mean", "size"])
    return g[g["size"] >= x["minimo"]]["mean"].idxmax()


def aproveitamento(t, x):
    j = t["cobrancas"].merge(t["jogadores"], on="jogador_id")
    return j[j.posicao == x["sigla"]].convertida.mean() * 100


def por_faixa(minutos):
    return pd.cut(minutos, CORTES, labels=FAIXAS).value_counts(sort=False)


def chutes(t, sentido, tabela="finalizacoes"):
    return t[tabela][t[tabela].sentido == sentido]


def bigode(t):
    xg = chutes(t, "a favor").xg
    q1, q3 = np.percentile(xg, [25, 75])
    return xg, q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)


def limpa(t, x, *colunas, peso=None, exame=False):
    df = cadastro_limpo(t)
    if exame:
        df = df[df.exame_medico.notna()]
    if peso == "geral":
        df["peso_kg"] = df.peso_kg.fillna(df.peso_kg.median())
    if peso == "posicao":
        df["peso_kg"] = df.peso_kg.fillna(df.groupby("posicao").peso_kg.transform("median"))
    df["pe"] = df.pe.fillna("não informado")
    return df[["registro", "posicao", "altura_cm", *colunas]].sample(frac=1, random_state=1)


SOLUCOES = {
    "linhas_repetidas": lambda t, x: t["cadastro"].duplicated().sum(),
    "atletas_distintos": lambda t, x: t["cadastro"].registro.nunique(),
    "total_ausentes": lambda t, x: t["cadastro"].isnull().values.sum(),
    "coluna_com_mais_ausentes": lambda t, x: t["cadastro"].isna().sum().idxmax(),
    "altura_media": lambda t, x: cadastro_limpo(t).groupby("categoria").altura_cm.mean()[x["categoria"]],
    "total_na_posicao": lambda t, x: (cadastro_limpo(t).posicao == SIGLAS[x["posicao"]]).sum(),
    "total_por_pe": lambda t, x: (cadastro_limpo(t).pe == x["pe"]).sum(),
    "mais_alto": lambda t, x: (
        cadastro_limpo(t).query(f"categoria == '{x['categoria']}'").sort_values("altura_cm").nome.iloc[-1]
    ),
    "limpa_mediana_geral": lambda t, x: limpa(t, x, "peso_kg", peso="geral"),
    "limpa_mediana_posicao": lambda t, x: limpa(t, x, "peso_kg", peso="posicao"),
    "limpa_com_exame": lambda t, x: limpa(t, x, exame=True),
    "limpa_pe": lambda t, x: limpa(t, x, "pe"),
    "outliers_iqr": lambda t, x: (~sem_erros_do_radar(t)[1]).sum(),
    "media_sem_outliers": lambda t, x: np.mean(sem_erros_do_radar(t)[0][sem_erros_do_radar(t)[1]]),
    "media_menos_mediana": lambda t, x: t["cobrancas"].velocidade_kmh.agg(["mean", "median"]).diff().iloc[-1] * -1,
    "outliers_zscore": lambda t, x: (
        np.abs(t["cobrancas"].velocidade_kmh - t["cobrancas"].velocidade_kmh.mean())
        > 3 * np.std(t["cobrancas"].velocidade_kmh, ddof=1)
    ).sum(),
    "sem_cadastro": lambda t, x: (
        t["cobrancas"].merge(t["jogadores"], on="jogador_id", how="left").nome.isna().sum()
    ),
    "melhor_posicao": melhor_posicao,
    "aproveitamento_posicao": aproveitamento,
    "tres_melhores": tres_primeiros,
    "desvio_padrao": lambda t, x: round(rival(t, x).distancia_km.std(), 3),
    "coeficiente_variacao": lambda t, x: round(rival(t, x).passes.std() / rival(t, x).passes.mean() * 100, 1),
    "assimetria": lambda t, x: round(rival(t, x).desarmes.skew(), 2),
    "curtose": lambda t, x: round(rival(t, x).passes.kurt(), 2),
    "moda": lambda t, x: rival(t, x).sprints.mode()[0],
    "faixa_sofridas": lambda t, x: por_faixa(chutes(t, "contra").minuto).idxmax(),
    "faixa_sofridas_fora": lambda t, x: (
        por_faixa(chutes(t, "contra")[chutes(t, "contra").mando == "fora"].minuto).idxmax()
    ),
    "faixa_adversario": lambda t, x: por_faixa(chutes(t, "contra", "finalizacoes_adversario").minuto).idxmax(),
    "contagem_por_faixa": lambda t, x: np.histogram(chutes(t, "contra").minuto, bins=[c + 0.5 for c in CORTES])[0],
    "terceiro_quartil": lambda t, x: round(np.percentile(chutes(t, "a favor").distancia_m, 75), 1),
    "altura_da_caixa": lambda t, x: round(np.subtract(*np.percentile(chutes(t, "a favor").distancia_m, [75, 25])), 1),
    "limite_do_bigode": lambda t, x: round(bigode(t)[2], 3),
    "pontos_fora_da_caixa": lambda t, x: ((bigode(t)[0] < bigode(t)[1]) | (bigode(t)[0] > bigode(t)[2])).sum(),
    "origem_dos_gols": lambda t, x: (
        chutes(t, "a favor").query("resultado == 'gol' and origem != 'jogada'").origem.value_counts().index[0]
    ),
    "tres_que_mais_finalizam": lambda t, x: chutes(t, "a favor").jogador.value_counts().index[:3].tolist(),
    "posicao_mais_perigosa": lambda t, x: (
        chutes(t, "a favor").groupby("posicao").filter(lambda g: len(g) >= x["minimo"]).groupby("posicao").xg.mean()
    ).idxmax(),
    "percentual_no_alvo": lambda t, x: round(
        100 * chutes(t, "a favor")
        .query(f"mando == '{x['mando'].removeprefix('em ').removesuffix(' de casa')}'")
        .resultado.isin(["gol", "defendida"]).mean(), 1),
}  # fmt: skip


# ------------------------------------------------------------ módulos 4 a 7
from sklearn.linear_model import LinearRegression, LogisticRegression  # noqa: E402
from sklearn.metrics import (  # noqa: E402
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    root_mean_squared_error,
)
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import MinMaxScaler, StandardScaler  # noqa: E402

TODAS_METRICAS = ["minutos", "gols", "finalizacoes", "passes", "desarmes", "distancia_km", "sprints", "nota"]
CINCO = ["finalizacoes", "passes", "desarmes", "distancia_km", "sprints"]
DO_JOGO = ["posse", "finalizacoes", "no_alvo", "escanteios", "passes", "faltas"]


def por_90(t, coluna):
    s = t["atuacoes"].groupby("nome")[[coluna, "minutos"]].sum()
    s = s[s.minutos >= 900]
    return s[coluna] / s.minutos * 90


def em_ordem(t):
    return t["atuacoes"].sort_values(["temporada", "jornada"])


def de(df, nome):
    return df[df.nome.str.lower() == nome.lower()]


def jogos(t, conjunto=None):
    j = t["jogos"]
    return j if conjunto is None else j[j.conjunto == conjunto]


def treinar(t, colunas, conjunto=None):
    return LinearRegression().fit(jogos(t, conjunto)[colunas], jogos(t, conjunto).gols)


def nota_prevista(t, x):
    alvo = t["treino_atuacoes"].nota
    treino = pd.get_dummies(t["treino_atuacoes"].drop(columns=["atuacao_id", "nota"]), dtype=int)
    teste = pd.get_dummies(t["teste_atuacoes"].drop(columns=["atuacao_id"]), dtype=int)[treino.columns]
    return LinearRegression().fit(treino, alvo).predict(teste)


def limiar(x):
    return float(x["limiar"].replace(",", "."))


def triagem(t, lim):
    return t["triagem"].lesao, (t["triagem"].prob_lesao >= lim).astype(int)


def lesao_prevista(t, probabilidade):
    treino = pd.get_dummies(t["historico_lesoes"].drop(columns=["registro_id", "jogador_id", "lesao"]), dtype=int)
    teste = pd.get_dummies(t["teste_lesoes"].drop(columns=["registro_id", "jogador_id"]), dtype=int)[treino.columns]
    modelo = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000))
    modelo.fit(treino, t["historico_lesoes"].lesao)
    return modelo.predict_proba(teste)[:, 1] if probabilidade else modelo.predict(teste)


LIMIARES = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]

SOLUCOES |= {
    "correlacao_com_nota": lambda t, x: round(t["atuacoes"][x["metrica"]].corr(t["atuacoes"].nota), 2),
    "metrica_mais_ligada_a_nota": lambda t, x: t["atuacoes"][CINCO].corrwith(t["atuacoes"].nota).idxmax(),
    "spearman_com_nota": lambda t, x: round(t["atuacoes"][[x["metrica"], "nota"]].corr("spearman").iloc[0, 1], 2),
    "pares_fortes": lambda t, x: int(np.triu(t["atuacoes"][TODAS_METRICAS].corr().abs().to_numpy() > 0.5, k=1).sum()),
    "estatistica_ligada_aos_gols": lambda t, x: t["partidas"][DO_JOGO].corrwith(t["partidas"].gols_pro).idxmax(),
    "correlacao_posse_pontos": lambda t, x: round(t["partidas"].posse.corr(t["partidas"].pontos), 2),
    "tres_ligadas_aos_pontos": lambda t, x: (
        t["partidas"][[*DO_JOGO, "gols_pro"]].corrwith(t["partidas"].pontos).nlargest(3).index.tolist()
    ),
    "correlacao_com_gols_sofridos": lambda t, x: round(t["partidas"][x["metrica"]].corr(t["partidas"].gols_contra), 2),
    "correlacao_na_posicao": lambda t, x: round(
        t["atuacoes"].query(f"posicao == '{x['sigla']}'")[[x["x"], x["y"]]].corr().iloc[0, 1], 2
    ),
    "posicao_com_maior_correlacao": lambda t, x: max(
        ((g[x["metrica"]].corr(g.nota), p) for p, g in t["atuacoes"].groupby("posicao") if p != "GOL")
    )[1],
    "distancia_em_jogo_inteiro": lambda t, x: round(
        t["atuacoes"].query("minutos >= 85")[["distancia_km", "nota"]].corr().iloc[0, 1], 2
    ),
    "distancia_por_minuto": lambda t, x: round(
        t["atuacoes"].query("minutos >= 30").eval("distancia_km / minutos").corr(t["atuacoes"].query("minutos >= 30").nota), 2
    ),
    "artilheiro_por_90": lambda t, x: por_90(t, "gols").idxmax(),
    "gols_por_90_de": lambda t, x: round(por_90(t, "gols")[lambda s: s.index.str.lower() == x["nome"].lower()].iloc[0], 2),
    "finalizadores": lambda t, x: (por_90(t, "finalizacoes") > 1.5).sum(),
    "tres_desarmadores": lambda t, x: por_90(t, "desarmes").nlargest(3).index.tolist(),
    "forma_de": lambda t, x: round(de(em_ordem(t), x["nome"]).nota.rolling(5).mean().iloc[-1], 2),
    "mais_em_forma": lambda t, x: (
        em_ordem(t).groupby("nome").nota.apply(lambda s: s.tail(5).mean())[em_ordem(t).groupby("nome").size() >= 10].idxmax()
    ),
    "forma_do_time": lambda t, x: round(em_ordem(t).groupby(["temporada", "jornada"]).nota.mean().rolling(5).mean().iloc[-1], 2),
    "jogos_acima_de": lambda t, x: (de(em_ordem(t), x["nome"]).nota.rolling(3).mean() > 7).sum(),
    "one_hot": lambda t, x: pd.concat([t["jogadores"][["jogador_id"]], pd.get_dummies(t["jogadores"].posicao, prefix="pos")], axis=1),
    "min_max": lambda t, x: t["jogadores"][["jogador_id"]].assign(
        altura_norm=MinMaxScaler().fit_transform(t["jogadores"][["altura_cm"]])[:, 0]
    ),
    "z_score": lambda t, x: t["jogadores"].assign(peso_z=lambda d: (d.peso_kg - d.peso_kg.mean()) / d.peso_kg.std())[
        ["jogador_id", "peso_z"]
    ],
    "faixas_de_idade": lambda t, x: t["jogadores"].assign(
        faixa=pd.cut(t["jogadores"].idade, [0, 23, 29, 99], labels=["jovem", "auge", "veterano"])
    )[["jogador_id", "faixa"]],
    "inclinacao_no_alvo": lambda t, x: round(treinar(t, ["no_alvo"]).coef_[0], 3),
    "intercepto_finalizacoes": lambda t, x: round(treinar(t, ["finalizacoes"]).intercept_, 3),
    "previsao_com_no_alvo": lambda t, x: round(treinar(t, ["no_alvo"]).predict(pd.DataFrame({"no_alvo": [x["k"]]}))[0], 3),
    "r2_finalizacoes": lambda t, x: round(treinar(t, ["finalizacoes"]).score(jogos(t)[["finalizacoes"]], jogos(t).gols), 3),
    "mae_teste": lambda t, x: round(
        mean_absolute_error(
            jogos(t, "teste").gols, treinar(t, ["no_alvo", "finalizacoes"], "treino").predict(jogos(t, "teste")[["no_alvo", "finalizacoes"]])
        ), 3,
    ),
    "rmse_teste": lambda t, x: round(
        root_mean_squared_error(
            jogos(t, "teste").gols,
            treinar(t, ["posse", "finalizacoes", "no_alvo", "escanteios", "faltas"], "treino").predict(
                jogos(t, "teste")[["posse", "finalizacoes", "no_alvo", "escanteios", "faltas"]]
            ),
        ), 3,
    ),
    "r2_teste": lambda t, x: round(
        r2_score(jogos(t, "teste").gols, treinar(t, ["no_alvo"], "treino").predict(jogos(t, "teste")[["no_alvo"]])), 3
    ),
    "ganho_sobre_media": lambda t, x: round(
        mean_absolute_error(jogos(t, "teste").gols, [jogos(t, "treino").gols.mean()] * len(jogos(t, "teste")))
        - mean_absolute_error(
            jogos(t, "teste").gols, treinar(t, ["no_alvo", "finalizacoes"], "treino").predict(jogos(t, "teste")[["no_alvo", "finalizacoes"]])
        ), 3,
    ),
    "prever_nota_mae": nota_prevista,
    "prever_nota_rmse": nota_prevista,
    "prever_nota_r2": nota_prevista,
    "prever_nota_medae": nota_prevista,
    "falsos_negativos": lambda t, x: confusion_matrix(*triagem(t, limiar(x)))[1, 0],
    "precisao": lambda t, x: round(precision_score(*triagem(t, limiar(x))), 3),
    "recall": lambda t, x: round(recall_score(*triagem(t, limiar(x))), 3),
    "acuracia_sem_modelo": lambda t, x: round(accuracy_score(t["triagem"].lesao, np.zeros(len(t["triagem"]))), 3),
    "limiar_maior_f1": lambda t, x: max(LIMIARES, key=lambda lim: f1_score(*triagem(t, lim))),
    "maior_limiar_com_recall": lambda t, x: max(
        lim for lim in np.arange(0.05, 1, 0.05).round(2) if recall_score(*triagem(t, lim)) >= 0.8
    ),
    "limiar_menor_custo": lambda t, x: min(
        LIMIARES, key=lambda lim: 5 * confusion_matrix(*triagem(t, lim))[1, 0] + confusion_matrix(*triagem(t, lim))[0, 1]
    ),
    "f1_no_limiar": lambda t, x: round(f1_score(*triagem(t, limiar(x))), 3),
    "prever_lesao_f1": lambda t, x: lesao_prevista(t, False),
    "prever_lesao_balanceada": lambda t, x: lesao_prevista(t, False),
    "prever_lesao_auc": lambda t, x: lesao_prevista(t, True),
    "prever_lesao_precisao_media": lambda t, x: lesao_prevista(t, True),
}  # fmt: skip


def em_json(r):
    """Como a biblioteca do Colab envia."""
    if isinstance(r, pd.DataFrame):
        return {"colunas": list(r.columns), "linhas": r.astype(object).where(r.notna(), None).values.tolist()}
    if isinstance(r, np.ndarray | list):
        return np.asarray(r).tolist()
    return r.item() if isinstance(r, np.generic) else r


def limpar_sujeira(t: pd.DataFrame, original: pd.DataFrame) -> pd.DataFrame:
    """O que o aviso da rodada pede: espaços, maiúsculas, vírgula decimal e repetições."""
    t = t.copy()
    for c in t.columns:
        if pd.api.types.is_float_dtype(original[c]):
            t[c] = pd.to_numeric(t[c].astype(str).str.replace(",", "."))
        elif not pd.api.types.is_numeric_dtype(original[c]):
            t[c] = t[c].str.strip().str.lower()
    t = t.drop_duplicates()
    return t.assign(posicao=t["posicao"].str.upper()) if "posicao" in t else t


@pytest.mark.parametrize(("modulo_id", "variacao"), TODAS)
def test_solucao_do_aluno_bate_com_o_gabarito(temporada, modulo_id, variacao):
    modulo = modulos.carregar(modulo_id)
    v = modulo.variacoes[variacao]
    feitas = 0
    for semente in SEMENTES:
        dados = gerar(temporada, modulo_id, semente)
        try:
            g = getattr(modulo.gerador, variacao)(dados, gerador(derivar("v", semente)))
        except Indefinida:
            continue
        feitas += 1
        gabarito = correcao.serializar(v["tipo"], g)
        resposta = em_json(SOLUCOES[variacao]({n: ler(t) for n, t in dados.tabelas.items()}, g.textos))
        r = correcao.corrigir(v["tipo"], gabarito, v.get("correcao", {}), resposta)
        assert r.correta, (semente, resposta, g.valor if v["tipo"] != "previsoes" else "", g.aceitos, r.mensagem)
        if v["tipo"] == "previsoes":
            assert r.fracao >= 0.95, r.mensagem  # uma solução comum chega ao modelo de referência
        if not modulo.ja_vem_sujo:
            rng = gerador(derivar("sujeira", semente))
            sujas = {
                n: t if modulo.tabelas[n].get("limpa") else limpar_sujeira(ler(sujar(t, rng)), t)
                for n, t in dados.tabelas.items()
            }
            resposta = em_json(SOLUCOES[variacao](sujas, g.textos))
            r = correcao.corrigir(v["tipo"], gabarito, v.get("correcao", {}), resposta)
            assert r.correta, ("com sujeira", semente, r.mensagem, g.aceitos)
    assert feitas >= 4  # a maioria dos clubes consegue receber esta variação


@pytest.mark.parametrize("modulo_id", COM_CONTEUDO)
def test_modulo_bem_formado(temporada, modulo_id):
    modulo = modulos.carregar(modulo_id)
    dados = gerar(temporada, modulo_id, 1)
    assert set(dados.tabelas) == set(modulo.tabelas)
    for nome, tabela in dados.tabelas.items():
        assert list(tabela.columns) == list(modulo.tabelas[nome]["colunas"]), nome
    for codigo in modulo.tarefas:
        assert len(modulo.da_tarefa(codigo)) >= 4
    assert set(modulo.decisao["precisa"]) <= set(modulo.tarefas)
    for nome, v in modulo.variacoes.items():
        assert v["dicas"] and set(v["tabelas"]) <= set(modulo.tabelas), nome
        assert all(f"[[{t}]]" in v["enunciado"] for t in v["tabelas"]), nome
        assert "—" not in v["enunciado"] and "–" not in v["enunciado"]


@pytest.mark.parametrize("modulo_id", COM_CONTEUDO)
def test_decisao_recompensa_a_analise(temporada, modulo_id):
    from dataclasses import asdict

    modulo = modulos.carregar(modulo_id)
    for semente in SEMENTES:
        campos = [asdict(c) for c in modulo.gerador.decisao(gerar(temporada, modulo_id, semente))]
        assert {c["id"] for c in campos} == set(modulo.decisao["campos"])
        for c in campos:
            assert {o for o, _ in c["opcoes"]} == set(c["valores"])

        def escolher(campos=campos, *, melhor):
            return {c["id"]: sorted(c["valores"], key=c["valores"].get, reverse=melhor)[: c["maximo"]] for c in campos}

        assert atividades.avaliar_escolha(campos, escolher(melhor=True)) == 1
        assert atividades.avaliar_escolha(campos, escolher(melhor=False)) < 0


def test_decisao_do_modulo_2_desconfia_de_amostra_pequena(temporada):
    modulo = modulos.carregar("limpeza-2")
    for semente in SEMENTES:
        dados = gerar(temporada, "limpeza-2", semente)
        penalti = modulo.gerador.decisao(dados)[0]
        c = dados.tabelas["cobrancas"]
        vezes = c[c.tipo == "penalti"].jogador_id.value_counts()
        assert vezes[int(max(penalti.valores, key=penalti.valores.get))] >= 10


# ------------------------------------------------------------ correção
TABELA = {"valor": {"colunas": ["id", "x"], "linhas": [["a", 1.0], ["b", 2.0]]}, "aceitos": None, "erros_comuns": []}


@pytest.mark.parametrize(
    ("resposta", "trecho"),
    [
        ("texto", "espera um DataFrame"),
        ({"colunas": ["id"], "linhas": [["a"], ["b"]]}, "Faltam colunas: x"),
        ({"colunas": ["id", "x", "y"], "linhas": []}, "colunas a mais: y"),
        ({"colunas": ["id", "x"], "linhas": [["a", 1], ["a", 1]]}, "repetições"),
        ({"colunas": ["id", "x"], "linhas": [["a", 1]]}, "linhas a menos"),
        ({"colunas": ["id", "x"], "linhas": [["a", 1], ["c", 2]]}, "não deveriam"),
        ({"colunas": ["id", "x"], "linhas": [["a", 1], ["b", None]]}, "ausentes na coluna x"),
        ({"colunas": ["id", "x"], "linhas": [["a", 1], ["b", "2"]]}, "precisa ser numérica"),
        ({"colunas": ["id", "x"], "linhas": [["a", 1], ["b", 9]]}, "1 de 2 valores"),
        ({"colunas": ["id", "x"], "linhas": [["a", 1], ["b"]]}, "incompletas"),
        ({"colunas": ["id", "x"], "linhas": [[["a"], 1], ["b", 2]]}, "outro tipo"),
        ({"colunas": 3}, "Não consegui ler"),
    ],
)
def test_mensagens_da_tabela(resposta, trecho):
    r = correcao.corrigir("tabela", TABELA, {"chave": "id", "tolerancia": 0.01}, resposta)
    assert not r.correta and trecho in r.mensagem


def test_numero_lista_e_categoria():
    def com(tipo, resposta, valor=None, aceitos=None, erros=(), **config):
        g = {"valor": valor, "aceitos": aceitos, "erros_comuns": erros}
        return correcao.corrigir(tipo, g, config, resposta)

    assert com("numero", 1.24, 1.25, tolerancia=0.01).correta
    assert not com("numero", 1.2, 1.25, tolerancia=0.01).correta
    assert "espera um número" in com("numero", "1.25", 1.25).mensagem
    assert not com("numero", True, 1).correta
    assert com("numero", 100, 1, erros=[[100, "está em centímetros"]]).mensagem == "está em centímetros"
    assert com("categoria", " Mediá ", aceitos=["x", "MEDIA"]).correta
    assert com("lista", ["a", "B"], ["A", "b"]).correta
    assert "ordem" in com("lista", ["b", "a"], ["a", "b"]).mensagem
    assert "2 itens" in com("lista", ["a"], ["a", "b"]).mensagem
    assert "1 de 2" in com("lista", ["a", None], ["a", "b"]).mensagem


# ------------------------------------------------------------ previsões
def gabarito_de_previsoes(metrica="mae"):
    from app.modulos import metricas

    if metrica == "mae":
        reais = np.arange(40) % 4
        baseline, referencia = np.full(40, reais.mean()), reais + np.where(np.arange(40) % 2, 0.2, -0.2)
    else:
        reais = (np.arange(40) % 4 > 1).astype(int)
        baseline, referencia = np.ones(40), reais
    valor = metricas.gabarito(metrica, range(100, 140), reais, baseline, referencia, gerador("1" * 8))
    return {"valor": valor, "aceitos": None, "erros_comuns": []}, valor


def test_previsoes_valem_xp_proporcional():
    g, valor = gabarito_de_previsoes()
    config = {"chave": "atuacao_id"}
    perfeita = correcao.corrigir("previsoes", g, config, list(map(float, valor["rotulos"])))
    assert (perfeita.correta, perfeita.fracao) == (True, 1.0) and "100% do XP" in perfeita.mensagem
    media = correcao.corrigir("previsoes", g, config, [1.5] * 40)
    assert (media.correta, media.fracao) == (True, 0.4)
    ruim = correcao.corrigir("previsoes", g, config, [9] * 40)
    assert (ruim.correta, ruim.fracao) == (False, 0.2)
    ids = valor["ids"][::-1]
    tabela = {"colunas": ["atuacao_id", "nota"], "linhas": [[i, float(valor["rotulos"][i - 100])] for i in ids]}
    assert correcao.corrigir("previsoes", g, config, tabela).fracao == 1.0


@pytest.mark.parametrize(
    ("resposta", "trecho"),
    [
        ([1] * 39, "40 linhas"),
        ([1] * 39 + [None], "não são números"),
        ({"colunas": ["x", "y"], "linhas": []}, "um DataFrame com atuacao_id"),
        ({"colunas": ["atuacao_id", "y"], "linhas": [[1, 1]]}, "exatamente as linhas do teste"),
        ("texto", "espera uma lista de previsões"),
    ],
)
def test_previsoes_recusadas(resposta, trecho):
    g, _ = gabarito_de_previsoes()
    r = correcao.corrigir("previsoes", g, {"chave": "atuacao_id"}, resposta)
    assert not r.correta and r.fracao == 0 and trecho in r.mensagem


def test_previsoes_binarias():
    g, _ = gabarito_de_previsoes("f1")
    r = correcao.corrigir("previsoes", g, {"chave": "registro_id"}, [0.7] * 40)
    assert "Envie 0 ou 1" in r.mensagem
    g, _ = gabarito_de_previsoes("auc")
    assert "predict_proba" in correcao.corrigir("previsoes", g, {"chave": "registro_id"}, [1, 0] * 20).mensagem

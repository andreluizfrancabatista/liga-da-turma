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
        assert r.correta, (semente, resposta, g.valor, g.aceitos, r.mensagem)
        if not modulo.ja_vem_sujo:
            rng = gerador(derivar("sujeira", semente))
            sujas = {n: limpar_sujeira(ler(sujar(t, rng)), t) for n, t in dados.tabelas.items()}
            resposta = em_json(SOLUCOES[variacao](sujas, g.textos))
            r = correcao.corrigir(v["tipo"], gabarito, v.get("correcao", {}), resposta)
            assert r.correta, ("com sujeira", semente, resposta, g.valor, g.aceitos)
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
        assert atividades.avaliar_escolha(campos, escolher(melhor=False)) == -0.33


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

"""Treinos de bola parada (com erros do radar) e atuações do adversário."""

import numpy as np
import pandas as pd

from app.modulos.base import Campo, Contexto, Dados, Gabarito, Indefinida, atuacoes, mais_altos

POSICOES = {"GOL": "goleiro", "ZAG": "zagueiro", "LAT": "lateral", "VOL": "volante", "MEI": "meia", "ATA": "atacante"}
MINIMO_COBRANCAS = 10


def gerar(ctx: Contexto) -> Dados:
    rng = ctx.rng
    jogadores = pd.DataFrame(
        [
            {"jogador_id": j.id, "nome": j.nome, "posicao": j.posicao, "idade": j.idade, "pe": j.pe}
            for j in ctx.jogadores
        ]
    )
    linha = [j for j in ctx.jogadores if j.posicao != "GOL"]
    linha.sort(key=lambda j: -j.atributos["finalizacao"] + rng.normal(0, 8))
    cobradores = linha[:12]
    # Um jogador com poucas cobranças e 100% de acerto: a armadilha da amostra pequena
    sortudo = cobradores[int(rng.integers(6, 12))].id
    linhas = []

    def cobrar(jogador_id: int, tipo: str, quantidade: int, chance: float, forca: float) -> None:
        for _ in range(quantidade):
            linhas.append(
                {
                    "jogador_id": jogador_id,
                    "tipo": tipo,
                    "distancia_m": 11.0 if tipo == "penalti" else round(float(rng.uniform(17, 32)), 1),
                    "velocidade_kmh": round(float(rng.normal(forca, 7)), 1),
                    "convertida": int(rng.random() < chance),
                }
            )

    for j in cobradores:
        habilidade = (j.atributos["finalizacao"] - 62) / 100
        forca = float(rng.normal(96, 5))
        cobrar(
            j.id,
            "falta",
            int(rng.integers(8, 22)),
            float(np.clip(0.18 + habilidade + rng.normal(0, 0.07), 0.03, 0.5)),
            forca,
        )
        if j.id == sortudo:
            cobrar(j.id, "penalti", 3, 1.0, forca)
        else:
            cobrar(
                j.id,
                "penalti",
                int(rng.integers(11, 24)),
                float(np.clip(0.72 + habilidade + rng.normal(0, 0.1), 0.35, 0.95)),
                forca,
            )
    for k in range(3):  # atletas em teste, sem cadastro
        cobrar(900001 + k, str(rng.choice(["penalti", "falta"])), int(rng.integers(4, 9)), 0.5, 92)
    cobrancas = pd.DataFrame(linhas).sample(frac=1, random_state=int(rng.integers(2**31))).reset_index(drop=True)
    cobrancas.insert(0, "cobranca_id", range(1, len(cobrancas) + 1))
    falhas = rng.choice(len(cobrancas), int(rng.integers(7, 13)), replace=False)
    for n, i in enumerate(falhas):
        valor = rng.uniform(0, 12) if n % 3 == 0 else rng.uniform(240, 990)
        cobrancas.loc[i, "velocidade_kmh"] = round(float(valor), 1)
    colunas = [
        "atuacao_id",
        "jornada",
        "nome",
        "posicao",
        "minutos",
        "passes",
        "desarmes",
        "distancia_km",
        "sprints",
        "nota",
    ]
    adversario = atuacoes(ctx.partidas_adversario, ctx.adversario_id, ctx.nomes)[colunas]
    return Dados(
        {"cobrancas": cobrancas, "jogadores": jogadores, "atuacoes_adversario": adversario},
        {"cobradores": [(j.id, j.nome) for j in cobradores]},
    )  # fmt: skip


# ------------------------------------------------------------ t1: outliers
def _limites(s: pd.Series) -> tuple[float, float]:
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    return q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)


def outliers_iqr(d: Dados, rng) -> Gabarito:
    v = d.tabelas["cobrancas"]["velocidade_kmh"]
    baixo, alto = _limites(v)
    return Gabarito(
        int(((v < baixo) | (v > alto)).sum()),
        erros_comuns=[(int((v > alto).sum()), "Você contou só os altos demais. O radar também falha para baixo.")],
    )


def media_sem_outliers(d: Dados, rng) -> Gabarito:
    v = d.tabelas["cobrancas"]["velocidade_kmh"]
    baixo, alto = _limites(v)
    return Gabarito(
        round(float(v[v.between(baixo, alto)].mean()), 4),
        erros_comuns=[
            (round(float(v.mean()), 4), "Essa é a média com os erros do radar. Tire os outliers antes."),
            (round(float(v[v <= alto].mean()), 4), "Faltou tirar os valores baixos demais."),
        ],
    )


def media_menos_mediana(d: Dados, rng) -> Gabarito:
    v = d.tabelas["cobrancas"]["velocidade_kmh"]
    diferenca = float(v.mean() - v.median())
    return Gabarito(
        round(diferenca, 4),
        erros_comuns=[(round(-diferenca, 4), "O sinal está trocado: a conta é média menos mediana.")],
    )


def outliers_zscore(d: Dados, rng) -> Gabarito:
    v = d.tabelas["cobrancas"]["velocidade_kmh"]
    z = (v - v.mean()) / v.std()
    baixo, alto = _limites(v)
    return Gabarito(
        int((z.abs() > 3).sum()),
        erros_comuns=[
            (int(((v < baixo) | (v > alto)).sum()), "Esse é o total pela regra do intervalo interquartil. Use o z-score."),
            (int((z.abs() > 2).sum()), "O corte aqui é 3 desvios, não 2."),
        ],
    )  # fmt: skip


# ------------------------------------------------------------ t2: junção e agrupamento
def _juntas(d: Dados) -> pd.DataFrame:
    return d.tabelas["cobrancas"].merge(d.tabelas["jogadores"], on="jogador_id")


def sem_cadastro(d: Dados, rng) -> Gabarito:
    c = d.tabelas["cobrancas"]
    fora = ~c["jogador_id"].isin(d.tabelas["jogadores"]["jogador_id"])
    return Gabarito(
        int(fora.sum()),
        erros_comuns=[
            (int(c.loc[fora, "jogador_id"].nunique()), "Esse é o total de atletas. Conte as cobranças deles.")
        ],
    )


def melhor_posicao(d: Dados, rng) -> Gabarito:
    tipo = str(rng.choice(["penalti", "falta"]))
    j = _juntas(d)
    grupos = j[j["tipo"] == tipo].groupby("posicao")["convertida"].agg(["mean", "sum", "size"])
    validos = grupos[grupos["size"] >= MINIMO_COBRANCAS]
    if len(validos) < 2:
        raise Indefinida
    certos = mais_altos(validos["mean"])
    total = [p for p in mais_altos(validos["sum"]) if p not in certos]
    return Gabarito(
        aceitos=certos,
        textos={"tipo": {"penalti": "pênaltis", "falta": "faltas"}[tipo], "valor": tipo, "minimo": MINIMO_COBRANCAS},
        erros_comuns=[(p, "Essa posição tem mais cobranças convertidas, mas também cobrou mais. Compare a taxa.") for p in total],
    )  # fmt: skip


def aproveitamento_posicao(d: Dados, rng) -> Gabarito:
    j = _juntas(d)
    posicao = str(rng.choice(sorted(j["posicao"].unique())))
    grupo = j[j["posicao"] == posicao]
    taxa = float(grupo["convertida"].mean() * 100)
    return Gabarito(
        round(taxa, 4),
        textos={"posicao": POSICOES[posicao], "sigla": posicao},
        erros_comuns=[(round(taxa / 100, 4), "O valor está entre 0 e 1. A pergunta pede em porcentagem.")],
    )


def tres_melhores(d: Dados, rng) -> Gabarito:
    j = _juntas(d)
    grupos = j[j["tipo"] == "penalti"].groupby("nome")["convertida"].agg(["mean", "size"])
    validos = grupos[grupos["size"] >= MINIMO_COBRANCAS]["mean"].sort_values(ascending=False)
    if validos.iloc[:4].round(9).duplicated().any():
        raise Indefinida
    sem_minimo = grupos["mean"].sort_values(ascending=False, kind="stable").index[:3]
    return Gabarito(
        list(validos.index[:3]),
        textos={"minimo": MINIMO_COBRANCAS},
        erros_comuns=[
            (list(sem_minimo), f"Confira o filtro: só vale quem cobrou {MINIMO_COBRANCAS} ou mais pênaltis.")
        ],
    )


# ------------------------------------------------------------ t3: descritiva do adversário
def _do_adversario(d: Dados, rng) -> tuple[pd.DataFrame, dict]:
    posicao = str(rng.choice(["ZAG", "LAT", "MEI", "ATA"]))
    df = d.tabelas["atuacoes_adversario"]
    return df[(df["posicao"] == posicao) & (df["minutos"] >= 60)], {"posicao": POSICOES[posicao], "sigla": posicao}


def desvio_padrao(d: Dados, rng) -> Gabarito:
    df, textos = _do_adversario(d, rng)
    s = df["distancia_km"]
    return Gabarito(
        round(float(s.std()), 5),
        textos=textos,
        erros_comuns=[
            (round(float(s.std(ddof=0)), 5), "Esse é o desvio-padrão populacional. Use o amostral (divide por n - 1)."),
            (round(float(s.var()), 5), "Essa é a variância. O desvio-padrão é a raiz quadrada dela."),
        ],
    )


def coeficiente_variacao(d: Dados, rng) -> Gabarito:
    df, textos = _do_adversario(d, rng)
    s = df["passes"]
    cv = float(s.std() / s.mean() * 100)
    return Gabarito(
        round(cv, 4),
        textos=textos,
        erros_comuns=[(round(cv / 100, 4), "O valor está entre 0 e 1. A pergunta pede em porcentagem.")],
    )


def assimetria(d: Dados, rng) -> Gabarito:
    df, textos = _do_adversario(d, rng)
    return Gabarito(round(float(df["desarmes"].skew()), 5), textos=textos)


def curtose(d: Dados, rng) -> Gabarito:
    df, textos = _do_adversario(d, rng)
    k = float(df["passes"].kurt())
    return Gabarito(
        round(k, 5),
        textos=textos,
        erros_comuns=[(round(k + 3, 5), "Essa é a curtose sem descontar 3. O pandas devolve o excesso de curtose.")],
    )


def moda(d: Dados, rng) -> Gabarito:
    df, textos = _do_adversario(d, rng)
    return Gabarito(
        aceitos=[int(v) for v in df["sprints"].mode()],
        textos=textos,
        erros_comuns=[
            (int(df["sprints"].value_counts().max()), "Essa é a frequência da moda. Envie o valor que se repete.")
        ],
    )


# ------------------------------------------------------------ decisão
def decisao(d: Dados) -> list[Campo]:
    """O valor de cada cobrador é a taxa de acerto puxada para a média do grupo, como se todos tivessem 8 cobranças
    médias a mais. Assim, 3 acertos em 3 não valem mais do que 18 em 20."""
    c = d.tabelas["cobrancas"]
    campos = []
    for tipo, peso in (("penalti", 0.6), ("falta", 0.4)):
        do_tipo = c[(c["tipo"] == tipo) & c["jogador_id"].isin([i for i, _ in d.oculto["cobradores"]])]
        media = do_tipo["convertida"].mean()
        grupos = do_tipo.groupby("jogador_id")["convertida"].agg(["sum", "size"])
        taxa = (grupos["sum"] + 8 * media) / (grupos["size"] + 8)
        valores = {str(i): float(v) for i, v in taxa.items()}
        opcoes = [(str(i), nome) for i, nome in sorted(d.oculto["cobradores"], key=lambda o: o[1])]
        campos.append(Campo(tipo, opcoes, valores, neutro=float(taxa.mean()), peso=peso))
    return campos

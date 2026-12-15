"""Cadastro de atletas com problemas típicos. As funções têm o nome da variação em modulo.yaml."""

import numpy as np
import pandas as pd

from app.modulos.base import Campo, Contexto, Dados, Gabarito, mais_altos
from app.simulacao import elenco

ROTULOS = {
    "GOL": ["Goleiro", "goleiro", "GOL", " Goleiro"],
    "ZAG": ["Zagueiro", "zagueiro", "ZAG", "Zagueiro "],
    "LAT": ["Lateral", "lateral", "LAT", " lateral"],
    "VOL": ["Volante", "volante", "VOL", "Volante "],
    "MEI": ["Meia", "meia", "MEI", " Meia"],
    "ATA": ["Atacante", "atacante", "ATA", "ATACANTE"],
}
VAGAS_REGULARIZAR = 5


def gerar(ctx: Contexto) -> Dados:
    rng = ctx.rng
    jogos = {j.id: 0 for j in ctx.jogadores}
    for p in ctx.partidas:
        lado = "mandante" if p["mandante_id"] == ctx.clube_id else "visitante"
        for linha in p["estatisticas"][lado]["jogadores"]:
            if linha["jogador_id"] in jogos:
                jogos[linha["jogador_id"]] += 1
    nomes = {j.nome for j in ctx.jogadores}
    base = [j for _ in range(2) for j in elenco.gerar_jogadores(rng)]
    base = [j for j in {j.nome: j for j in base}.values() if j.nome not in nomes][:36]
    pessoas = [(j, "profissional", jogos[j.id]) for j in ctx.jogadores]
    pessoas += [(j, "base", int(rng.integers(0, 9))) for j in base]
    registros = rng.choice(np.arange(1000, 9999), len(pessoas), replace=False)

    limpo = pd.DataFrame(
        {
            "registro": [f"R{r}" for r in registros],
            "nome": [j.nome for j, _, _ in pessoas],
            "categoria": [c for _, c, _ in pessoas],
            "posicao": [j.posicao for j, _, _ in pessoas],
            "idade": [j.idade if c == "profissional" else int(rng.integers(16, 21)) for j, c, _ in pessoas],
            "altura_cm": [j.altura_cm for j, _, _ in pessoas],
            "peso_kg": [float(j.peso_kg) for j, _, _ in pessoas],
            "pe": [j.pe for j, _, _ in pessoas],
            "exame_medico": [f"{rng.integers(1, 29):02d}/{rng.integers(7, 13):02d}/2026" for _ in pessoas],
            "jogos": [n for _, _, n in pessoas],
        }
    )
    total = len(limpo)
    profissionais = np.arange(len(ctx.jogadores))
    faltam = {
        # Sempre há profissionais suficientes com problema para a decisão ter o que escolher
        "peso_kg": np.union1d(rng.choice(profissionais, 5, replace=False), rng.choice(total, 5, replace=False)),
        "exame_medico": np.union1d(rng.choice(profissionais, 6, replace=False), rng.choice(total, 8, replace=False)),
        "pe": rng.choice(total, int(rng.integers(3, 6)), replace=False),
    }
    for coluna, linhas in faltam.items():
        limpo.loc[linhas, coluna] = np.nan

    sujo = limpo.rename(columns={"altura_cm": "altura"})
    sujo["posicao"] = [str(rng.choice(ROTULOS[p])) for p in sujo["posicao"]]
    sujo["altura"] = [f"{a / 100:.2f}".replace(".", ",") if rng.random() < 0.4 else str(a) for a in sujo["altura"]]
    sujo["pe"] = [p if pd.isna(p) else str(rng.choice([p, p.upper(), p.capitalize(), f"{p} "])) for p in sujo["pe"]]
    quase = sujo.sample(int(rng.integers(3, 6)), random_state=int(rng.integers(2**31))).copy()
    quase["nome"] = quase["nome"].str.upper()
    iguais = sujo.sample(int(rng.integers(3, 7)), random_state=int(rng.integers(2**31)))
    sujo = pd.concat([sujo, quase, iguais]).sample(frac=1, random_state=int(rng.integers(2**31)))
    return Dados({"cadastro": sujo.reset_index(drop=True)}, {"limpo": limpo})


# ------------------------------------------------------------ t1: diagnóstico
def linhas_repetidas(d: Dados, rng) -> Gabarito:
    df = d.tabelas["cadastro"]
    por_registro = int(df.duplicated("registro").sum())
    return Gabarito(
        int(df.duplicated().sum()),
        erros_comuns=[
            (por_registro, "Esse é o total de registros repetidos, mesmo quando o texto muda. Conte só linhas idênticas."),
            (int(df.duplicated(keep=False).sum()), "Você contou também a primeira ocorrência de cada linha repetida."),
        ],
    )  # fmt: skip


def atletas_distintos(d: Dados, rng) -> Gabarito:
    df = d.tabelas["cadastro"]
    return Gabarito(
        int(df["registro"].nunique()),
        erros_comuns=[
            (len(df), "Esse é o total de linhas. Há atletas que aparecem mais de uma vez."),
            (len(df.drop_duplicates()), "Você tirou só as linhas idênticas. Há repetições com o nome escrito diferente."),
            (int(df["nome"].nunique()), "O mesmo nome aparece com maiúsculas diferentes. Há uma coluna mais confiável."),
        ],
    )  # fmt: skip


def total_ausentes(d: Dados, rng) -> Gabarito:
    df = d.tabelas["cadastro"]
    return Gabarito(
        int(df.isna().sum().sum()),
        erros_comuns=[
            (int(df.isna().any(axis=1).sum()), "Esse é o total de linhas com algum valor ausente. Conte as células."),
            (int(df.isna().any().sum()), "Esse é o total de colunas com ausentes. Conte as células."),
            (int(df.drop_duplicates().isna().sum().sum()), "Aqui a contagem é na tabela como veio, com as repetidas."),
        ],
    )


def coluna_com_mais_ausentes(d: Dados, rng) -> Gabarito:
    return Gabarito(aceitos=mais_altos(d.tabelas["cadastro"].isna().sum()))


# ------------------------------------------------------------ t2: padronização
def _com_repetidos(d: Dados) -> pd.DataFrame:
    """A tabela padronizada, mas sem tirar as repetições: o erro mais comum."""
    return d.tabelas["cadastro"][["registro"]].merge(d.oculto["limpo"], on="registro")


REPETIDOS = "Parece que você não tirou os atletas repetidos antes de calcular."


def altura_media(d: Dados, rng) -> Gabarito:
    categoria = str(rng.choice(["profissional", "base"]))

    def media(df):
        return float(df.loc[df["categoria"] == categoria, "altura_cm"].mean())

    certa = media(d.oculto["limpo"])
    return Gabarito(
        round(certa, 4),
        textos={"categoria": categoria},
        erros_comuns=[
            (round(certa / 100, 4), "O valor está em metros. A pergunta pede centímetros."),
            (round(media(_com_repetidos(d)), 4), REPETIDOS),
            (round(float(d.oculto["limpo"]["altura_cm"].mean()), 4), f"Considere só a categoria {categoria}."),
        ],
    )


def total_na_posicao(d: Dados, rng) -> Gabarito:
    posicao = str(rng.choice(["ZAG", "LAT", "MEI", "ATA"]))
    bruto = d.tabelas["cadastro"]["posicao"]
    return Gabarito(
        int((d.oculto["limpo"]["posicao"] == posicao).sum()),
        textos={"posicao": ROTULOS[posicao][0].lower()},
        erros_comuns=[
            (int((_com_repetidos(d)["posicao"] == posicao).sum()), REPETIDOS),
            (
                int(bruto.isin([ROTULOS[posicao][0], posicao]).sum()),
                "Ainda há formas diferentes de escrever a posição.",
            ),
        ],
    )


def total_por_pe(d: Dados, rng) -> Gabarito:
    pe = str(rng.choice(["direito", "esquerdo"]))
    return Gabarito(
        int((d.oculto["limpo"]["pe"] == pe).sum()),
        textos={"pe": pe},
        erros_comuns=[
            (int((_com_repetidos(d)["pe"] == pe).sum()), REPETIDOS),
            (int((d.tabelas["cadastro"]["pe"] == pe).sum()), "O pé aparece escrito de várias formas. Padronize antes."),
        ],
    )


def mais_alto(d: Dados, rng) -> Gabarito:
    categoria = str(rng.choice(["profissional", "base"]))
    limpo = d.oculto["limpo"]
    alturas = limpo[limpo["categoria"] == categoria].set_index("nome")["altura_cm"]
    return Gabarito(aceitos=mais_altos(alturas), textos={"categoria": categoria})


# ------------------------------------------------------------ t3: tabela limpa
def _tabela(df: pd.DataFrame, *colunas: str) -> Gabarito:
    return Gabarito(df[list(colunas)].reset_index(drop=True))


def limpa_mediana_geral(d: Dados, rng) -> Gabarito:
    df = d.oculto["limpo"].copy()
    df["peso_kg"] = df["peso_kg"].fillna(df["peso_kg"].median())
    return _tabela(df, "registro", "posicao", "altura_cm", "peso_kg")


def limpa_mediana_posicao(d: Dados, rng) -> Gabarito:
    df = d.oculto["limpo"].copy()
    df["peso_kg"] = df["peso_kg"].fillna(df.groupby("posicao")["peso_kg"].transform("median"))
    return _tabela(df, "registro", "posicao", "altura_cm", "peso_kg")


def limpa_com_exame(d: Dados, rng) -> Gabarito:
    return _tabela(d.oculto["limpo"].dropna(subset="exame_medico"), "registro", "posicao", "altura_cm")


def limpa_pe(d: Dados, rng) -> Gabarito:
    df = d.oculto["limpo"].copy()
    df["pe"] = df["pe"].fillna("não informado")
    return _tabela(df, "registro", "posicao", "altura_cm", "pe")


# ------------------------------------------------------------ decisão
def decisao(d: Dados) -> list[Campo]:
    df = d.oculto["limpo"]
    df = df[df["categoria"] == "profissional"]
    irregular = df["peso_kg"].isna() | df["exame_medico"].isna()
    valores = dict(zip(df["registro"], (df["jogos"] * irregular).astype(float), strict=True))
    otimo = sum(sorted(valores.values(), reverse=True)[:VAGAS_REGULARIZAR])
    opcoes = [(r, f"{n} ({r})") for n, r in sorted(zip(df["nome"], df["registro"], strict=True))]
    return [Campo("cadastros", opcoes, valores, neutro=0.4 * otimo, maximo=VAGAS_REGULARIZAR)]

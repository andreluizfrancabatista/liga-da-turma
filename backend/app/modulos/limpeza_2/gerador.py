"""Missão 3: números que vieram como texto (valores e alturas) e a junção de duas tabelas."""

import pandas as pd

from app.modulos import mercado
from app.modulos.base import Contexto, Dados, Gabarito


def _valor_texto(rng, valor: int) -> str:
    if valor >= 1_000_000 and rng.random() < 0.8:
        return f"R$ {valor / 1e6:.2f} mi".replace(".", ",")
    if valor >= 10_000 and rng.random() < 0.6:
        return f"R$ {round(valor / 1000)} mil"
    return f"R$ {valor:,}".replace(",", ".")


def converter_valor(texto: str) -> float:
    numero = texto.replace("R$", "").strip()
    if numero.endswith("mi"):
        return round(float(numero[:-2].strip().replace(",", ".")) * 1_000_000)
    if numero.endswith("mil"):
        return round(float(numero[:-3].strip().replace(",", ".")) * 1000)
    return float(numero.replace(".", ""))


def converter_altura(texto: str) -> float:
    valor = float(str(texto).replace(",", "."))
    return valor * 100 if valor < 3 else valor


def gerar(ctx: Contexto) -> Dados:
    rng = ctx.rng
    cadastro, temporadas, _ = mercado.amostra(ctx)
    base = cadastro.sample(int(rng.integers(150, 201)), random_state=int(rng.integers(2**31))).sort_values("id")
    contratos = pd.DataFrame(
        {
            "id": base["id"],
            "nome": base["nome"],
            "posicao": base["posicao"],
            "valor_texto": [_valor_texto(rng, int(v)) for v in base["valor"]],
            "altura": [
                f"{a / 100:.2f}".replace(".", ",") if rng.random() < 0.4 else str(int(a)) for a in base["altura_cm"]
            ],
        }
    )
    estreantes = set(base["id"].sample(max(5, len(base) // 12), random_state=int(rng.integers(2**31))))
    temps = temporadas[temporadas["id"].isin(set(base["id"]) - estreantes)]
    temps = temps[["id", "temporada", "jogos", "minutos", "gols", "assistencias"]]
    return Dados({"contratos": contratos.reset_index(drop=True), "temporadas": temps.reset_index(drop=True)})


def decisao(dados: Dados) -> list:
    return []


def _valores(d: Dados) -> pd.DataFrame:
    t = d.tabelas["contratos"].copy()
    t["valor"] = t["valor_texto"].map(converter_valor)
    t["altura_cm"] = t["altura"].map(converter_altura)
    return t


def _posicao(rng) -> str:
    return str(rng.choice(mercado.POSICOES))


def valor_medio_posicao(d: Dados, rng) -> Gabarito:
    p, t = _posicao(rng), _valores(d)
    return Gabarito(round(float(t.loc[t["posicao"] == p, "valor"].mean())), textos={"posicao": mercado.nome_posicao(p)})


def quantos_acima_milhao(d: Dados, rng) -> Gabarito:
    t = _valores(d)
    so_mi = int(t["valor_texto"].str.endswith("mi").sum())
    certo = int((t["valor"] > 1_000_000).sum())
    comuns = [(so_mi, "Você contou só os textos em milhões. Há valores acima de 1 milhão escritos de outro jeito.")]
    return Gabarito(certo, erros_comuns=[c for c in comuns if c[0] != certo])


def mais_caro(d: Dados, rng) -> Gabarito:
    t = _valores(d).set_index("nome")
    certos = mercado.empates(t["valor"])
    texto = t["valor_texto"].sort_values().index[-1]
    comuns = [(texto, "Esse é o último na ordem alfabética do texto. Converta para número antes de comparar.")]
    return Gabarito(certos[0], aceitos=certos, erros_comuns=[c for c in comuns if c[0] not in certos])


def soma_valores_posicao(d: Dados, rng) -> Gabarito:
    p, t = _posicao(rng), _valores(d)
    return Gabarito(round(float(t.loc[t["posicao"] == p, "valor"].sum())), textos={"posicao": mercado.nome_posicao(p)})


def altura_media(d: Dados, rng) -> Gabarito:
    return Gabarito(round(float(_valores(d)["altura_cm"].mean()), 1))


def quantos_190(d: Dados, rng) -> Gabarito:
    t = _valores(d)
    return Gabarito(int((t["altura_cm"] >= 190).sum()))


def mais_alto(d: Dados, rng) -> Gabarito:
    certos = mercado.empates(_valores(d).set_index("nome")["altura_cm"])
    return Gabarito(certos[0], aceitos=certos)


def quantos_em_metros(d: Dados, rng) -> Gabarito:
    return Gabarito(int(d.tabelas["contratos"]["altura"].astype(str).str.contains(",").sum()))


def _juntas(d: Dados) -> pd.DataFrame:
    return d.tabelas["contratos"].merge(d.tabelas["temporadas"], on="id")


def gols_ultima_posicao(d: Dados, rng) -> Gabarito:
    p, t = _posicao(rng), _juntas(d)
    certo = int(t.loc[(t["posicao"] == p) & (t["temporada"] == 3), "gols"].sum())
    todas = int(t.loc[t["posicao"] == p, "gols"].sum())
    comuns = [(todas, "Esse é o total das três temporadas. Filtre a temporada 3.")]
    return Gabarito(
        certo, textos={"posicao": mercado.nome_posicao(p)}, erros_comuns=[c for c in comuns if c[0] != certo]
    )


def sem_temporadas(d: Dados, rng) -> Gabarito:
    c, t = d.tabelas["contratos"], d.tabelas["temporadas"]
    return Gabarito(int((~c["id"].isin(t["id"])).sum()))


def minutos_medios_atacantes(d: Dados, rng) -> Gabarito:
    t = _juntas(d)
    return Gabarito(round(float(t.loc[t["posicao"] == "ATA", "minutos"].mean()), 1))


def artilheiro_tres_temporadas(d: Dados, rng) -> Gabarito:
    certos = mercado.empates(_juntas(d).groupby("nome")["gols"].sum())
    return Gabarito(certos[0], aceitos=certos)

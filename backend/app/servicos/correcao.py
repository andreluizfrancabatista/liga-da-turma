"""Compara a resposta do aluno com o gabarito. Nunca executa nada que o aluno enviou: só lê JSON.

Tipos: numero, categoria, lista e tabela. O tipo "previsoes" entra com os módulos de modelagem.
As mensagens apontam o problema sem entregar a resposta.
"""

import math
from dataclasses import dataclass

from app.modulos import metricas
from app.modulos.base import Gabarito
from app.servicos.nomes import sem_acentos

MAX_LINHAS = 5000
NOMES_TIPO = {
    "numero": "um número",
    "categoria": "um texto",
    "lista": "uma lista",
    "tabela": "um DataFrame",
    "previsoes": "uma lista de previsões",
}
GENERICA = {
    "numero": "Ainda não. Confira os filtros e a conta, ou peça uma dica.",
    "categoria": "Ainda não. Confira os filtros e a contagem, ou peça uma dica.",
}


@dataclass
class Correcao:
    correta: bool
    mensagem: str
    fracao: float | None = None  # parte do XP da tarefa; sem valor, 1 se correta e 0 se não

    def __post_init__(self):
        if self.fracao is None:
            self.fracao = 1.0 if self.correta else 0.0


# ------------------------------------------------------------ gabarito guardado em JSON
def _python(v):
    """Números do numpy viram int e float comuns: é assim que o JSON da resposta chega."""
    if hasattr(v, "item") and not isinstance(v, list | dict | str):
        return v.item()
    if isinstance(v, list | tuple):
        return [_python(i) for i in v]
    if isinstance(v, dict):
        return {k: _python(i) for k, i in v.items()}
    return v


def serializar(tipo: str, g: Gabarito) -> dict:
    valor = g.valor
    if tipo == "tabela":
        valor = {
            "colunas": list(valor.columns),
            "linhas": valor.astype(object).where(valor.notna(), None).values.tolist(),
        }
    return _python({"valor": valor, "aceitos": g.aceitos, "erros_comuns": [list(e) for e in g.erros_comuns]})


# ------------------------------------------------------------ comparações
def _numero(v) -> bool:
    return isinstance(v, int | float) and not isinstance(v, bool) and math.isfinite(v)


def _texto(v) -> str:
    return " ".join(sem_acentos(str(v)).split())


def _igual(a, b, tolerancia: float) -> bool:
    if _numero(a) and _numero(b):
        return abs(a - b) <= tolerancia + 1e-9
    if _numero(a) or _numero(b) or a is None or b is None:
        return a is None and b is None
    return _texto(a) == _texto(b)


def _descrever(v) -> str:
    if v is None:
        return "um valor vazio"
    if isinstance(v, bool):
        return "True ou False"
    if isinstance(v, str):
        return "um texto"
    if isinstance(v, list):
        return "uma lista"
    return "um DataFrame" if isinstance(v, dict) else "um número"


def corrigir(tipo: str, gabarito: dict, config: dict, resposta) -> Correcao:
    esperado = {
        "numero": _numero(resposta),
        "categoria": isinstance(resposta, str),
        "lista": isinstance(resposta, list),
        "tabela": isinstance(resposta, dict),
        "previsoes": isinstance(resposta, list | dict),
    }[tipo]
    if not esperado:
        return Correcao(False, f"Esta tarefa espera {NOMES_TIPO[tipo]}, mas recebeu {_descrever(resposta)}.")
    if tipo == "tabela":
        return _corrigir_tabela(gabarito["valor"], config, resposta)
    if tipo == "previsoes":
        return _corrigir_previsoes(gabarito["valor"], config, resposta)

    tolerancia = config.get("tolerancia", 0)
    aceitos = gabarito["aceitos"] if gabarito["aceitos"] is not None else [gabarito["valor"]]

    def bate(valor) -> bool:
        if tipo != "lista":
            return _igual(resposta, valor, tolerancia)
        return len(resposta) == len(valor) and all(
            _igual(a, b, tolerancia) for a, b in zip(resposta, valor, strict=True)
        )

    if any(bate(valor) for valor in aceitos):
        return Correcao(True, "Correto!")
    for errado, explicacao in gabarito["erros_comuns"]:
        if bate(errado):
            return Correcao(False, explicacao)
    if tipo == "lista":
        return _explicar_lista(gabarito["valor"], resposta, tolerancia)
    return Correcao(False, GENERICA[tipo])


def _explicar_lista(valor: list, resposta: list, tolerancia: float) -> Correcao:
    if len(resposta) != len(valor):
        return Correcao(False, f"A lista precisa ter {len(valor)} itens, e a sua tem {len(resposta)}.")
    if sorted(map(_texto, resposta)) == sorted(map(_texto, valor)):
        return Correcao(False, "Os itens estão certos, mas a ordem não.")
    certos = sum(_igual(a, b, tolerancia) for a, b in zip(resposta, valor, strict=True))
    return Correcao(False, f"Itens certos na posição certa: {certos} de {len(valor)}.")


def _corrigir_tabela(valor: dict, config: dict, resposta: dict) -> Correcao:
    colunas, linhas = resposta.get("colunas"), resposta.get("linhas")
    if not (isinstance(colunas, list) and isinstance(linhas, list) and all(isinstance(c, str) for c in colunas)):
        return Correcao(False, "Não consegui ler o DataFrame. Confira se os nomes das colunas são textos.")
    if len(linhas) > MAX_LINHAS or any(not isinstance(i, list) or len(i) != len(colunas) for i in linhas):
        return Correcao(False, "O DataFrame tem linhas demais ou incompletas.")
    certas = valor["colunas"]
    if faltam := [c for c in certas if c not in colunas]:
        return Correcao(False, f"Faltam colunas: {', '.join(faltam)}. Confira os nomes no enunciado.")
    if sobram := [c for c in colunas if c not in certas]:
        return Correcao(False, f"Há colunas a mais: {', '.join(map(str, sobram[:5]))}. Envie só as pedidas.")
    if len(set(colunas)) != len(colunas):
        return Correcao(False, "Há colunas com o mesmo nome.")

    chave = config["chave"]
    gabarito = {linha[certas.index(chave)]: dict(zip(certas, linha, strict=True)) for linha in valor["linhas"]}
    enviadas: dict = {}
    for linha in linhas:
        registro = dict(zip(colunas, linha, strict=True))
        k = registro[chave]
        if not isinstance(k, str | int):
            return Correcao(False, f"A coluna {chave} tem valores vazios ou de outro tipo.")
        if k in enviadas:
            return Correcao(False, f"Ainda há repetições na coluna {chave}.")
        enviadas[k] = registro
    if len(enviadas) != len(gabarito):
        lado = "a mais" if len(enviadas) > len(gabarito) else "a menos"
        return Correcao(False, f"As colunas estão certas, mas há linhas {lado}.")
    if set(enviadas) != set(gabarito):
        return Correcao(False, f"O total de linhas está certo, mas há valores de {chave} que não deveriam estar aí.")

    for coluna in [c for c in certas if c != chave]:
        pares = [(enviadas[k][coluna], gabarito[k][coluna]) for k in gabarito]
        if any(a is None and b is not None for a, b in pares):
            return Correcao(False, f"Ainda há valores ausentes na coluna {coluna}.")
        # get_dummies devolve True e False: valem como 1 e 0
        pares = [(int(a) if isinstance(a, bool) else a, b) for a, b in pares]
        if any(_numero(b) and not _numero(a) for a, b in pares):
            return Correcao(False, f"A coluna {coluna} precisa ser numérica, mas chegou como texto.")
        # Textos padronizados são o objetivo da tarefa: aqui maiúsculas e espaços contam
        erradas = sum(a != b if isinstance(b, str) else not _igual(a, b, config.get("tolerancia", 0)) for a, b in pares)
        if erradas:
            return Correcao(False, f"A coluna {coluna} tem {erradas} de {len(pares)} valores diferentes do esperado.")
    return Correcao(True, "Correto! A tabela está limpa.")


def _formatar(valor: float) -> str:
    return f"{valor:.3f}".replace(".", ",")


def _corrigir_previsoes(valor: dict, config: dict, resposta) -> Correcao:
    ids, n = valor["ids"], len(valor["ids"])
    chave = config["chave"]
    if isinstance(resposta, dict):
        colunas, linhas = resposta.get("colunas"), resposta.get("linhas")
        if not (isinstance(colunas, list) and isinstance(linhas, list) and len(colunas) == 2 and chave in colunas):
            return Correcao(
                False, f"Envie uma lista com as previsões ou um DataFrame com {chave} e uma coluna de previsões."
            )
        k = colunas.index(chave)
        if any(not isinstance(i, list) or len(i) != 2 for i in linhas):
            return Correcao(False, "O DataFrame tem linhas incompletas.")
        por_id = {i[k]: i[1 - k] for i in linhas}
        if len(por_id) != len(linhas) or set(por_id) != set(ids):
            return Correcao(False, f"A coluna {chave} precisa ter exatamente as linhas do teste, uma vez cada.")
        resposta = [por_id[i] for i in ids]
    if len(resposta) != n:
        return Correcao(False, f"O teste tem {n} linhas, e você enviou {len(resposta)} previsões.")
    previstos = [int(v) if isinstance(v, bool) else v for v in resposta]
    if not all(_numero(v) for v in previstos):
        return Correcao(False, "Há previsões vazias ou que não são números.")
    metrica = valor["metrica"]
    nome, _, binaria = metricas.METRICAS[metrica]
    if binaria and not set(previstos) <= {0, 1}:
        return Correcao(False, "Envie 0 ou 1 para cada linha. Se usou predict_proba, troque por predict.")
    if metrica in ("auc", "precisao_media") and set(previstos) <= {0, 1}:
        aviso = " Dica: com probabilidades (predict_proba) no lugar de 0 e 1, esta métrica costuma melhorar."
    else:
        aviso = ""

    publico = [bool(p) for p in valor["publico"]]

    def parte(lista, lado: bool) -> list:
        return [v for v, p in zip(lista, publico, strict=True) if p == lado]

    rotulos = valor["rotulos"]
    if binaria or metrica in ("auc", "precisao_media"):
        if len(set(parte(rotulos, True))) < 2:  # proteção: o sorteio garante as duas classes
            return Correcao(False, "Não foi possível calcular a métrica. Avise o professor.")
    obtido = metricas.calcular(metrica, parte(rotulos, True), parte(previstos, True))
    privado = metricas.calcular(metrica, parte(rotulos, False), parte(previstos, False))
    fracao = metricas.fracao(metrica, privado, valor["baseline"]["privado"], valor["referencia"]["privado"])
    base = (
        "prever a média do treino para todos"
        if metrica in ("mae", "rmse", "r2", "medae")
        else ("prever lesão para todos" if metrica == "f1" else "prever o mesmo valor para todos")
    )
    mensagem = (
        f"{nome[0].upper() + nome[1:]} na parte pública do teste: {_formatar(obtido)}. Para comparar: {base} dá "
        f"{_formatar(valor['baseline']['publico'])} e o modelo de referência do servidor, "
        f"{_formatar(valor['referencia']['publico'])}. Esta entrega vale {round(fracao * 100)}% do XP da tarefa,"
        " calculado na outra metade do teste." + aviso
    )
    return Correcao(fracao >= metricas.FRACAO_BASELINE, mensagem, fracao)


def resumir(resposta) -> str:
    """Resposta em uma linha, para a tela da decisão."""
    if isinstance(resposta, dict):
        return f"DataFrame com {len(resposta.get('linhas') or [])} linhas"
    if isinstance(resposta, list) and len(resposta) > 12:
        return f"lista com {len(resposta)} valores"
    if isinstance(resposta, list):
        return ", ".join(map(str, resposta))[:200]
    if isinstance(resposta, float):
        return f"{resposta:.4f}".rstrip("0").rstrip(".").replace(".", ",")
    return str(resposta)[:200]

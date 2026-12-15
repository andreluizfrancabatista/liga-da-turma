"""Transforma a resposta do aluno em JSON simples."""

import math
from datetime import date, datetime

import numpy as np
import pandas as pd

from liga._api import ErroLiga

MAX_LINHAS = 5000


def _valor(v):
    if isinstance(v, np.generic):
        v = v.item()
    if v is None or v is pd.NA or v is pd.NaT:
        return None
    if isinstance(v, bool | int | str):
        return v
    if isinstance(v, float):
        if math.isnan(v):
            return None
        if math.isinf(v):
            raise ErroLiga("A resposta tem um valor infinito. Houve divisão por zero?")
        return v
    if isinstance(v, pd.Interval):
        raise ErroLiga("A resposta é um intervalo do pd.cut. Envie a faixa como texto, por exemplo '1-15'.")
    if isinstance(v, date | datetime | pd.Timestamp):
        return v.isoformat()
    raise ErroLiga(f"Não sei enviar um valor do tipo {type(v).__name__}. Converta para número ou texto.")


def converter(resposta):
    if resposta is Ellipsis:
        raise ErroLiga("Troque os três pontos (...) pela sua resposta antes de enviar.")
    if isinstance(resposta, pd.DataFrame):
        if len(resposta) > MAX_LINHAS:
            raise ErroLiga(f"O DataFrame tem {len(resposta)} linhas. Confira se é mesmo o resultado final.")
        if resposta.columns.nlevels > 1:
            raise ErroLiga("O DataFrame tem colunas em mais de um nível. Simplifique os nomes antes de enviar.")
        linhas = [[_valor(v) for v in linha] for linha in resposta.itertuples(index=False, name=None)]
        return {"colunas": [str(c) for c in resposta.columns], "linhas": linhas}
    if isinstance(resposta, pd.Series | pd.Index | np.ndarray):
        resposta = resposta.tolist()
        if not isinstance(resposta, list):  # array do numpy sem dimensão
            return _valor(resposta)
    if isinstance(resposta, set):
        raise ErroLiga("Um conjunto (set) não tem ordem. Envie uma lista.")
    if isinstance(resposta, list | tuple):
        return [_valor(v) for v in resposta]
    return _valor(resposta)

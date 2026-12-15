import hashlib
import hmac

import numpy as np


def derivar(segredo: str, *partes: object) -> str:
    """Semente de uma parte do jogo. Sem o segredo da liga, ninguém a recalcula a partir do código público."""
    texto = "\x1f".join(str(p) for p in partes)
    return hmac.new(segredo.encode(), texto.encode(), hashlib.sha256).hexdigest()


def gerador(semente: str) -> np.random.Generator:
    return np.random.Generator(np.random.PCG64(int(semente, 16)))

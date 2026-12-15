import secrets

from app.erros import ErroApi


def obvio(pin: str) -> bool:
    diferencas = {int(b) - int(a) for a, b in zip(pin, pin[1:], strict=False)}
    return len(diferencas) == 1 and diferencas <= {0, 1, -1}


def validar(pin: str) -> str:
    if not (pin.isascii() and pin.isdigit() and 6 <= len(pin) <= 8):
        raise ErroApi("pin_invalido")
    if obvio(pin):
        raise ErroApi("pin_obvio")
    return pin


def sortear() -> str:
    while True:
        pin = f"{secrets.randbelow(10**6):06d}"
        if not obvio(pin):
            return pin

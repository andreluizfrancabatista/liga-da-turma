"""Imagens anexadas aos relatórios. O arquivo do aluno nunca é guardado nem servido como veio."""

import io
import warnings

from PIL import Image, ImageOps, UnidentifiedImageError

from app.erros import ErroApi

MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 40_000_000
LADO_MAXIMO = 1600


def converter(conteudo: bytes) -> bytes:
    """Confere se é PNG ou JPG de verdade, reduz e regrava em WebP. Regravar também descarta os metadados
    (local e aparelho, nas fotos de celular)."""
    if len(conteudo) > MAX_BYTES:
        raise ErroApi("imagem_grande")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            imagem = Image.open(io.BytesIO(conteudo), formats=["PNG", "JPEG"])
            if imagem.width * imagem.height > MAX_PIXELS:
                raise ErroApi("imagem_grande")
            imagem = ImageOps.exif_transpose(imagem)
            imagem.thumbnail((LADO_MAXIMO, LADO_MAXIMO))
            fundo = Image.new("RGB", imagem.size, "white")
            rgba = imagem.convert("RGBA")
            fundo.paste(rgba, mask=rgba.getchannel("A"))
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombWarning) as erro:
        raise ErroApi("imagem_invalida") from erro
    except Image.DecompressionBombError as erro:
        raise ErroApi("imagem_grande") from erro
    saida = io.BytesIO()
    fundo.save(saida, "WEBP", quality=85)
    return saida.getvalue()

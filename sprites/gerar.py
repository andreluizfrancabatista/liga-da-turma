"""Gera os placeholders da arte e o SPRITES.md a partir de lista.py.

Uso, na raiz do repositório (precisa do Pillow: pip install pillow):

    python sprites/gerar.py

Só cria placeholders que faltam ou que ainda são placeholders. Um arquivo de arte de verdade nunca é
sobrescrito: o placeholder leva uma marca interna, e o script só mexe em arquivos com essa marca.
"""

from pathlib import Path

from lista import ITENS
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

RAIZ = Path(__file__).resolve().parents[1]
ARTE = RAIZ / "frontend" / "public" / "arte"
MARCA = "liga-da-turma-placeholder"
FONTE = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")


def fonte(tamanho: int):
    return (
        ImageFont.truetype(str(FONTE), tamanho)
        if FONTE.exists()
        else ImageFont.load_default(tamanho)
    )


def desenhar(nome: str, largura: int, altura: int, simbolo: bool) -> Image.Image:
    """Retângulo com o nome do arquivo e as dimensões. Nos símbolos do escudo, branco com o texto vazado,
    porque o jogo usa a imagem como máscara e pinta o branco com a cor escolhida."""
    if simbolo:
        imagem = Image.new("RGBA", (largura, altura), (255, 255, 255, 255))
    else:
        imagem = Image.new("RGBA", (largura, altura), (27, 35, 51, 255))
        tracos = ImageDraw.Draw(imagem)
        for x in range(-altura, largura, 48):
            tracos.line(
                [(x, altura), (x + altura, 0)], fill=(38, 48, 71, 255), width=10
            )
        tracos.rectangle(
            [0, 0, largura - 1, altura - 1],
            outline=(255, 212, 0, 255),
            width=max(2, largura // 160),
        )
    linhas = [nome, f"{largura} x {altura}"]
    tamanho = max(9, min(largura // max(len(nome), 8) * 1.6, altura // 6))
    desenho = ImageDraw.Draw(imagem)
    letra = fonte(int(tamanho))
    alturas = [desenho.textbbox((0, 0), linha, font=letra) for linha in linhas]
    total = sum(b[3] - b[1] for b in alturas) + int(tamanho * 0.4)
    y = (altura - total) / 2
    for linha, caixa in zip(linhas, alturas, strict=True):
        x = (largura - (caixa[2] - caixa[0])) / 2
        cor = (0, 0, 0, 0) if simbolo else (244, 247, 251, 255)
        desenho.text((x, y - caixa[1]), linha, font=letra, fill=cor)
        y += caixa[3] - caixa[1] + int(tamanho * 0.4)
    return imagem


def salvar(imagem: Image.Image, destino: Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.suffix == ".webp":
        exif = Image.Exif()
        exif[0x010E] = MARCA  # ImageDescription
        imagem.convert("RGB").save(destino, "WEBP", quality=80, method=6, exif=exif)
    else:
        info = PngImagePlugin.PngInfo()
        info.add_text("Description", MARCA)
        imagem.save(destino, "PNG", pnginfo=info, optimize=True)


def e_placeholder(arquivo: Path) -> bool:
    return MARCA.encode() in arquivo.read_bytes()


def gerar_placeholders() -> tuple[int, int]:
    criados = mantidos = 0
    for arquivo, largura, altura, *_ in ITENS:
        destino = (ARTE / arquivo).resolve()
        if destino.exists() and not e_placeholder(destino):
            mantidos += 1  # arte de verdade: não mexe
            continue
        salvar(
            desenhar(destino.name, largura, altura, "escudo/simbolos/" in arquivo),
            destino,
        )
        criados += 1
    return criados, mantidos


def caminho_no_repositorio(arquivo: str) -> str:
    return (ARTE / arquivo).resolve().relative_to(RAIZ).as_posix()


def tabela() -> str:
    linhas = [
        "| Arquivo | Caminho | Dimensões | Formato | Onde aparece | Prompt |",
        "|---|---|---|---|---|---|",
    ]
    for arquivo, largura, altura, onde, explicacao, prompt in ITENS:
        caminho = caminho_no_repositorio(arquivo)
        nome = Path(caminho).name
        formato = (
            "WebP, sem transparência"
            if nome.endswith(".webp")
            else "PNG com transparência"
        )
        linhas.append(
            f"| `{nome}` | `{Path(caminho).parent.as_posix()}/` | {largura} x {altura} | {formato} | {onde} "
            f"| *{explicacao}*<br>{prompt} |"
        )
    return "\n".join(linhas)


def resumo() -> str:
    return "\n".join(
        f"- `{caminho_no_repositorio(a)}`: {w} x {h}" for a, w, h, *_ in ITENS
    )


def escrever_sprites_md() -> None:
    modelo = (Path(__file__).parent / "SPRITES.modelo.md").read_text(encoding="utf-8")
    texto = modelo.replace("{{TABELA}}", tabela()).replace("{{TOTAL}}", str(len(ITENS)))
    (RAIZ / "SPRITES.md").write_text(
        texto.replace("{{RESUMO}}", resumo()), encoding="utf-8"
    )


if __name__ == "__main__":
    criados, mantidos = gerar_placeholders()
    escrever_sprites_md()
    print(
        f"{criados} placeholders gerados, {mantidos} artes mantidas. SPRITES.md atualizado."
    )

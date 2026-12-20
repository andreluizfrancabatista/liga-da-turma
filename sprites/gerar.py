"""Prepara a arte do jogo e gera o SPRITES.md a partir de lista.py.

Uso, na raiz do repositório (precisa do Pillow: pip install pillow):

    python sprites/gerar.py

1. Arte nova: coloque a imagem gerada na pasta certa com o nome da lista, em qualquer formato (PNG, JPEG ou WebP),
   por exemplo cenarios/estadio-dia.jpeg. O script converte para o formato e as dimensões finais e apaga a cópia
   no formato antigo. Imagens com transparência são aparadas e centralizadas sem cortar nada; as outras são
   recortadas no centro para a proporção certa.
2. O que ainda falta ganha um placeholder. Arte de verdade nunca é trocada por placeholder: o placeholder leva uma
   marca interna, e o script só sobrescreve arquivos com essa marca.
3. O SPRITES.md é refeito, com o controle do que já foi gerado e do que falta.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

from lista import ITENS

RAIZ = Path(__file__).resolve().parents[1]
ARTE = RAIZ / "frontend" / "public" / "arte"
MARCA = "liga-da-turma-placeholder"
FONTE = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")


def fonte(tamanho: int):
    return ImageFont.truetype(str(FONTE), tamanho) if FONTE.exists() else ImageFont.load_default(tamanho)


def desenhar(nome: str, largura: int, altura: int, simbolo: bool) -> Image.Image:
    """Retângulo com o nome do arquivo e as dimensões. Nos símbolos do escudo, branco com o texto vazado,
    porque o jogo usa a imagem como máscara e pinta o branco com a cor escolhida."""
    if simbolo:
        imagem = Image.new("RGBA", (largura, altura), (255, 255, 255, 255))
    else:
        imagem = Image.new("RGBA", (largura, altura), (27, 35, 51, 255))
        tracos = ImageDraw.Draw(imagem)
        for x in range(-altura, largura, 48):
            tracos.line([(x, altura), (x + altura, 0)], fill=(38, 48, 71, 255), width=10)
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


EXTENSOES = (".png", ".jpg", ".jpeg", ".webp")


def caminho_no_repositorio(arquivo: str) -> str:
    return (ARTE / arquivo).resolve().relative_to(RAIZ).as_posix()


def e_referencia(destino: Path) -> bool:
    return "referencia" in destino.parts


def versoes(destino: Path) -> list[Path]:
    """Arquivos de arte de verdade com o mesmo nome do destino, em qualquer extensão."""
    candidatos = [destino.with_suffix(e) for e in EXTENSOES]
    return [c for c in candidatos if c.exists() and not e_placeholder(c)]


def pronta(destino: Path, largura: int, altura: int) -> bool:
    if e_referencia(destino):
        return bool(versoes(destino))
    if not destino.exists() or e_placeholder(destino):
        return False
    with Image.open(destino) as imagem:
        formato = "WEBP" if destino.suffix == ".webp" else "PNG"
        return imagem.size == (largura, altura) and imagem.format == formato


def ajustar(origem: Path, largura: int, altura: int, transparente: bool) -> Image.Image:
    imagem = Image.open(origem)
    alvo = largura / altura
    if transparente:
        imagem = imagem.convert("RGBA")
        if abs(imagem.width / imagem.height - alvo) <= 0.02:
            return imagem.resize((largura, altura), Image.LANCZOS)
        # Apara a sobra transparente e centraliza no tamanho final, sem cortar o desenho
        caixa = imagem.getchannel("A").point(lambda a: 255 if a > 16 else 0).getbbox()
        if caixa:
            imagem = imagem.crop(caixa)
        escala = min(largura / imagem.width, altura / imagem.height)
        tamanho = (round(imagem.width * escala), round(imagem.height * escala))
        imagem = imagem.resize(tamanho, Image.LANCZOS)
        tela = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
        posicao = ((largura - imagem.width) // 2, (altura - imagem.height) // 2)
        tela.alpha_composite(imagem, posicao)
        return tela
    imagem = imagem.convert("RGB")
    # Recorte no centro, na proporção final
    if imagem.width / imagem.height > alvo:
        nova = round(imagem.height * alvo)
        x = (imagem.width - nova) // 2
        imagem = imagem.crop((x, 0, x + nova, imagem.height))
    else:
        nova = round(imagem.width / alvo)
        y = (imagem.height - nova) // 2
        imagem = imagem.crop((0, y, imagem.width, y + nova))
    return imagem.resize((largura, altura), Image.LANCZOS)


def salvar_png(imagem: Image.Image, destino: Path) -> None:
    """PNG com paleta de 256 cores: uns 5 vezes menor, diferença quase invisível nesse estilo de ilustração."""
    paleta = imagem.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
    paleta.save(destino, "PNG", optimize=True)


def preparar() -> tuple[list[str], int]:
    """Converte a arte nova e cria os placeholders que faltam."""
    convertidos, placeholders = [], 0
    for arquivo, largura, altura, *_ in ITENS:
        destino = (ARTE / arquivo).resolve()
        if pronta(destino, largura, altura) or e_referencia(destino):
            continue  # folha de referência fica como veio: não vai para o jogo
        origens = versoes(destino)
        if not origens:
            if destino.exists():
                continue  # o placeholder já está lá
            simbolo = "escudo/simbolos/" in arquivo
            salvar(desenhar(destino.name, largura, altura, simbolo), destino)
            placeholders += 1
            continue
        # Mais de uma versão: vale a modificada por último
        origem = max(origens, key=lambda c: c.stat().st_mtime)
        imagem = ajustar(origem, largura, altura, destino.suffix == ".png")
        if destino.suffix == ".webp":
            imagem.save(destino, "WEBP", quality=82, method=6)
        else:
            salvar_png(imagem, destino)
        for velha in destino.parent.glob(destino.stem + ".*"):
            if velha != destino and velha.suffix.lower() in EXTENSOES:
                velha.unlink()
        convertidos.append(f"{caminho_no_repositorio(arquivo)} (de {origem.name})")
    return convertidos, placeholders


def formato_de(nome: str, referencia: bool) -> str:
    if referencia:
        return "PNG ou JPEG"
    return "WebP, sem transparência" if nome.endswith(".webp") else "PNG com transparência"


def gerada(arquivo: str, largura: int, altura: int) -> bool:
    return pronta((ARTE / arquivo).resolve(), largura, altura)


def tabela() -> str:
    linhas = [
        "| Situação | Arquivo | Caminho | Dimensões | Formato | Onde aparece | Prompt |",
        "|---|---|---|---|---|---|---|",
    ]
    for arquivo, largura, altura, onde, explicacao, prompt in ITENS:
        caminho = Path(caminho_no_repositorio(arquivo))
        referencia = e_referencia(caminho)
        nome = caminho.stem + ".*" if referencia else caminho.name
        feita = "✅ gerada" if gerada(arquivo, largura, altura) else "⬜ falta"
        linhas.append(
            f"| {feita} | `{nome}` | `{caminho.parent.as_posix()}/` | {largura} x {altura} "
            f"| {formato_de(nome, referencia)} | {onde} | *{explicacao}*<br>{prompt} |"
        )
    return "\n".join(linhas)


def controle() -> str:
    feitas = [a for a, w, h, *_ in ITENS if gerada(a, w, h)]
    faltam = [(a, w, h) for a, w, h, *_ in ITENS if not gerada(a, w, h)]
    texto = [f"**{len(feitas)} de {len(ITENS)} geradas, {len(faltam)} faltando.**", ""]
    if faltam:
        texto += ["Faltam:", ""]
        texto += [f"- [ ] `{caminho_no_repositorio(a)}`: {w} x {h}" for a, w, h in faltam]
        texto.append("")
    if feitas:
        texto += ["Já geradas:", ""]
        texto += [f"- [x] `{caminho_no_repositorio(a)}`" for a in feitas]
    return "\n".join(texto)


def escrever_sprites_md() -> None:
    modelo = (Path(__file__).parent / "SPRITES.modelo.md").read_text(encoding="utf-8")
    texto = modelo.replace("{{TABELA}}", tabela()).replace("{{TOTAL}}", str(len(ITENS)))
    texto = texto.replace("{{CONTROLE}}", controle())
    (RAIZ / "SPRITES.md").write_text(texto, encoding="utf-8")


if __name__ == "__main__":
    convertidos, placeholders = preparar()
    escrever_sprites_md()
    for linha in convertidos:
        print("convertida:", linha)
    print(f"{len(convertidos)} convertidas, {placeholders} placeholders criados. SPRITES.md atualizado.")

# Arte da Liga da turma

O jogo já funciona com placeholders: cada arte é um retângulo com o nome do arquivo e as dimensões. Para a arte
aparecer, **substitua o arquivo por outro com o mesmo nome, as mesmas dimensões e o mesmo formato** e publique como
qualquer mudança (commit, push e, na VPS, `git pull` e `docker compose up -d --build`).

São {{TOTAL}} arquivos, listados na seção C. Esta página é gerada por `sprites/gerar.py` a partir de
`sprites/lista.py`: para mudar um prompt ou acrescentar uma arte, edite a lista e rode `python sprites/gerar.py`.
O script recria só os placeholders que faltam e nunca sobrescreve uma arte de verdade.

## A. Guia de estilo

Cole este bloco **antes de todo prompt**, nas gerações de todas as imagens:

```text
STYLE GUIDE (apply to everything below):
- Look: modern TV sports broadcast graphics, as in a premium football channel. Clean, bold, energetic, high contrast.
- Palette (use only these as main colors):
  #0A0E1A night navy (backgrounds, outlines), #102A5C broadcast blue, #1F6FFF electric blue (accents, rim light),
  #FFD400 scoreboard yellow (highlights), #E5243B live red (rare alerts), #19A974 pitch green, #F4F7FB ice white.
- Lighting: dark scene with strong electric blue rim light and a warm yellow key light; soft studio glow; no harsh
  black crushing.
- Rendering: clean vector-like shading for characters and icons; photorealistic with a slightly stylized finish
  for stadiums and rooms.
- Everything is fictional.
- DO NOT include: any text, letters, numbers or words inside the image; real brands, logos, sponsors or watermarks;
  real football clubs, crests, kits or league marks; real people's faces, real players, coaches or TV hosts;
  national flags; violence or blood.
```

Paleta para conferir:

| Cor | Hex | Uso |
|---|---|---|
| Azul noite | `#0A0E1A` | fundos, contornos |
| Azul transmissão | `#102A5C` | faixas, painéis |
| Azul elétrico | `#1F6FFF` | destaques, luz de contorno |
| Amarelo placar | `#FFD400` | destaque principal |
| Vermelho ao vivo | `#E5243B` | alertas, raramente |
| Verde gramado | `#19A974` | gramado, sucesso |
| Branco gelo | `#F4F7FB` | textos e brilhos |

## B. Consistência entre as imagens

**Personagens recorrentes.** O narrador (Tonico Lance), a comentarista (Dra. Mediana) e o técnico aparecem em
várias poses. Gere primeiro a **folha de referência** de cada um (arquivos em `sprites/referencia/`, que não vão
para o jogo). Depois, em cada pose, anexe a folha na conversa e mantenha a frase do prompt que pede o mesmo rosto,
cabelo e roupa. Se uma pose sair diferente, gere de novo anexando a folha e a melhor pose já aprovada.

**Fundo transparente.** Os arquivos PNG precisam de transparência. Peça no prompt (já está em cada um). Se a
ferramenta não entregar transparência, ela gera fundo verde liso `#00B140`; remova o fundo em qualquer removedor
de fundo e confira as bordas sobre um fundo escuro, porque o jogo é escuro.

**Símbolos do escudo.** São silhuetas **brancas** com fundo transparente. O jogo usa o branco como máscara e pinta
o símbolo com a cor que o aluno escolher. Partes que não forem brancas e opacas somem.

**Dimensões finais.**

1. Gere na proporção certa (quadrado para 1:1, 16:9 para os cenários, retrato 4:5 para técnico e troféu, cerca de
   1,9:1 para o card).
2. Se a imagem vier em outra proporção, recorte mantendo o assunto centralizado.
3. Reduza para as dimensões da tabela (nunca amplie uma imagem pequena).
4. Exporte no formato da tabela: PNG com transparência, ou WebP com qualidade perto de 85 para os cenários e o card.
5. Mantenha o nome exato do arquivo, em minúsculas.

**Antes de trocar o arquivo.** Confira: sem texto, sem marca, sem escudo ou uniforme real, sem rosto de pessoa
real, cores da paleta, fundo certo, dimensões certas.

## C. Lista completa

Cada linha traz, em itálico, o que é a imagem em português e, depois, o prompt em inglês para colar logo abaixo
do guia de estilo.

{{TABELA}}

## Lista resumida

{{RESUMO}}

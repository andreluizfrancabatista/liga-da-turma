"""Lista completa da arte do jogo. Fonte única do SPRITES.md e dos placeholders (rode gerar.py depois de mudar).

Cada item: (arquivo, largura, altura, onde aparece, explicação em português, prompt em inglês).
O caminho é relativo a frontend/public/arte/, exceto as folhas de referência (sprites/referencia/), que não vão
para o jogo: servem só para anexar nas gerações seguintes.
"""

FUNDO_TRANSPARENTE = (
    "Isolated subject on a fully transparent background (PNG with alpha). If transparency is not available, use a "
    "flat solid #00B140 chroma green background with no shadows on it, for removal later."
)
FUNDO_SIMBOLO = (
    "Pure white (#FFFFFF) flat silhouette, no outlines, no inner details in other colors, no gradients, no shadows, "
    "on a fully transparent background. If transparency is not available, white on flat solid black (#000000)."
)

NARRADOR = (
    "the fictional TV football narrator 'Tonico Lance': a cheerful Brazilian man in his 50s, medium-brown skin, "
    "short salt-and-pepper hair, thick black mustache, navy blue blazer over a white shirt, a small yellow lapel pin "
    "shaped like a crescent moon, broadcast headset with a slim microphone"
)
COMENTARISTA = (
    "the fictional TV data commentator 'Dra. Mediana': a confident Brazilian woman in her late 30s, dark brown skin, "
    "natural curly black hair in a high puff, round black glasses, electric blue (#1F6FFF) blazer over a black top, "
    "holding a slim tablet that shows abstract bar charts (no readable text)"
)
TECNICO = (
    "a generic fictional football head coach: a stocky man in his 40s, light-brown skin, short black hair with gray "
    "temples, neatly trimmed beard, plain navy tracksuit jacket with a yellow stripe on the sleeves (no logos), "
    "a clipboard under one arm"
)
JOGADOR = (
    "a stylized generic footballer, gender-neutral athletic body, face turned away or in shadow so no facial "
    "features are visible, plain kit in placeholder colors (white shirt with a single electric blue #1F6FFF diagonal "
    "band, navy shorts), no numbers, no logos, no crest"
)


def personagem(descricao: str, pose: str) -> str:
    return (
        f"Half-body portrait of {descricao}, {pose}. Same character as in the attached reference sheet: keep face, "
        "hair, clothes and proportions identical. Modern sports broadcast illustration, clean vector-like shading, "
        f"soft studio rim light in electric blue. Square composition, subject centered. {FUNDO_TRANSPARENTE}"
    )


def folha(descricao: str) -> str:
    return (
        f"Character reference sheet of {descricao}. Show the same character in four views side by side: front, "
        "three-quarter, profile and back, full body, neutral standing pose, plus three head close-ups with neutral, "
        "excited and surprised expressions. Modern sports broadcast illustration, clean vector-like shading, even "
        "studio lighting. Plain light gray (#E6E9EF) background, no text, no labels, no color swatches."
    )


def jogador(pose: str) -> str:
    return (
        f"Full-body dynamic illustration of {JOGADOR}, {pose}. Modern sports broadcast graphic style, bold shapes, "
        f"electric blue rim light, slight motion blur streaks behind the body. {FUNDO_TRANSPARENTE}"
    )


def cenario(descricao: str) -> str:
    return (
        f"{descricao} Wide 16:9 cinematic shot, modern sports broadcast look, photorealistic with a slightly "
        "stylized finish, deep navy shadows and electric blue accents. Leave the central and lower areas calm and "
        "slightly darker, because interface panels and text will be placed on top. No people in focus, no text, no "
        "signage, no logos, no flags, no advertising boards with words."
    )


def icone(assunto: str) -> str:
    return (
        f"Flat sports broadcast UI icon of {assunto}. Bold rounded shapes, 2 to 3 colors from this palette only: "
        "#FFD400, #1F6FFF, #F4F7FB, #E5243B, #0A0E1A. Thick consistent outline in #0A0E1A, centered, filling about "
        f"80% of the canvas, readable at 32 pixels. {FUNDO_TRANSPARENTE}"
    )


def simbolo(assunto: str) -> str:
    return (
        f"Bold heraldic silhouette of {assunto} for a fictional football club crest, strong simple shape readable at "
        f"24 pixels, centered, filling about 85% of the square canvas, symmetric when possible. {FUNDO_SIMBOLO}"
    )


def nivel(numero: int, assunto: str) -> str:
    return (
        f"Round achievement badge for level {numero} of 5 in a data science game: {assunto}. Sports broadcast "
        "medal style, metallic rim, palette #FFD400, #1F6FFF, #0A0E1A, #F4F7FB. Each level looks more prestigious "
        f"than the previous one. No numbers, no text. {FUNDO_TRANSPARENTE}"
    )


ITENS = [
    # ---------------------------------------------------------------- marcas
    (
        "marca/logo-jogo.png",
        512,
        512,
        "Topo de todas as telas, tela inicial e vinheta do telão",
        "Símbolo do jogo. O nome Liga da turma é escrito pelo próprio jogo ao lado, por isso a imagem não tem texto.",
        (
            "Logo symbol for a fictional football-themed data science game: a stylized football whose seams turn into a "
            "rising bar chart, inside a dynamic angled shield shape, sports broadcast graphic style, colors #FFD400, "
            f"#1F6FFF and #F4F7FB with #0A0E1A accents. Square, centered. Do not write any letters. {FUNDO_TRANSPARENTE}"
        ),
    ),
    (
        "marca/logo-emissora.png",
        512,
        512,
        "Canto do telão, vinheta de rodada e tarjas",
        "Símbolo da emissora fictícia Rede Meia-Lua (a meia-lua da grande área). O nome é escrito pelo jogo.",
        (
            "Broadcast network logo symbol for a fictional sports TV channel inspired by the penalty arc of a football "
            "pitch: a bold crescent shape combined with a play-button triangle, glossy modern TV graphics look, colors "
            f"#FFD400 and #1F6FFF with a thin #F4F7FB highlight. Square, centered. No letters, no words. {FUNDO_TRANSPARENTE}"
        ),
    ),
    (
        "card/liga-da-turma.webp",
        1200,
        630,
        "Imagem de compartilhamento (Open Graph) e card do site pessoal",
        "Capa do jogo para o card do site e para links compartilhados.",
        cenario(
            "Key art for a football data science game: a night stadium seen from a TV camera position, giant "
            "floating holographic charts (bar chart, scatter plot, heatmap) above the pitch, a stylized generic "
            "footballer silhouette in the foreground striking a ball that leaves a trail of data points. Leave "
            "the left third darker for a title to be added later."
        ),
    ),
    # ---------------------------------------------------------------- personagens
    (
        "../../../sprites/referencia/narrador.png",
        2048,
        1024,
        "Não aparece no jogo: anexe nas gerações do narrador",
        "Folha de referência do narrador Tonico Lance.",
        folha(NARRADOR),
    ),
    (
        "personagens/narrador-neutro.png",
        600,
        600,
        "Tarja do telão durante as partidas",
        "Narrador ao microfone, falando.",
        personagem(
            NARRADOR,
            "talking into the headset microphone, friendly smile, one hand raised as if describing a play",
        ),
    ),
    (
        "personagens/narrador-gol.png",
        600,
        600,
        "Tarja do telão no momento do gol",
        "Narrador gritando gol.",
        personagem(
            NARRADOR,
            "shouting a goal with huge excitement, mouth wide open, both fists up",
        ),
    ),
    (
        "personagens/narrador-surpresa.png",
        600,
        600,
        "Tarja do telão: bola na trave, grande defesa, expulsão e lesão",
        "Narrador surpreso.",
        personagem(NARRADOR, "surprised, hands on his head, eyebrows raised"),
    ),
    (
        "../../../sprites/referencia/comentarista.png",
        2048,
        1024,
        "Não aparece no jogo: anexe nas gerações da comentarista",
        "Folha de referência da comentarista Dra. Mediana.",
        folha(COMENTARISTA),
    ),
    (
        "personagens/comentarista-neutra.png",
        600,
        600,
        "Tarja do telão no fim de cada jornada (números da partida)",
        "Comentarista apresentando números.",
        personagem(
            COMENTARISTA, "pointing at the tablet with a calm, explanatory expression"
        ),
    ),
    (
        "personagens/comentarista-analise.png",
        600,
        600,
        "Tabela final do telão e bloco de tarefas do aluno",
        "Comentarista analisando, pensativa.",
        personagem(
            COMENTARISTA, "thoughtful, one hand on the chin, looking at the tablet"
        ),
    ),
    (
        "../../../sprites/referencia/tecnico.png",
        2048,
        1024,
        "Não aparece no jogo: anexe nas gerações do técnico",
        "Folha de referência do técnico genérico.",
        folha(TECNICO),
    ),
    (
        "personagens/tecnico.png",
        800,
        1000,
        "Blocos de decisão e de relatório ao técnico, na tela do aluno",
        "Técnico esperando a decisão do cientista de dados.",
        (
            f"Three-quarter body illustration of {TECNICO}, arms crossed with the clipboard, serious but encouraging look, "
            "standing at the edge of a pitch. Same character as in the attached reference sheet. Modern sports broadcast "
            f"illustration, clean vector-like shading, electric blue rim light. Vertical composition. {FUNDO_TRANSPARENTE}"
        ),
    ),
    (
        "jogadores/chute.png",
        800,
        800,
        "Tela inicial e vinheta do telão",
        "Jogador chutando a bola.",
        jogador("mid-air volley kick, ball just leaving the foot"),
    ),
    (
        "jogadores/comemoracao.png",
        800,
        800,
        "Destaque de gol no telão",
        "Jogador comemorando gol.",
        jogador("celebrating a goal, sliding on the knees with arms wide open"),
    ),
    (
        "jogadores/lesao.png",
        800,
        800,
        "Tarja de lesão no telão",
        "Jogador no chão, segurando a perna.",
        jogador(
            "sitting on the grass holding the knee in pain, a medical staff hand reaching in from the edge"
        ),
    ),
    # ---------------------------------------------------------------- cenários
    (
        "cenarios/estadio-dia.webp",
        1920,
        1080,
        "Fundo da tela inicial e das telas de entrada",
        "Estádio de dia.",
        cenario(
            "A modern medium-sized football stadium on a sunny afternoon, seen from high in the stands, "
            "vivid green striped pitch, blue sky with a few clouds, empty colorful seats."
        ),
    ),
    (
        "cenarios/estadio-noite.webp",
        1920,
        1080,
        "Fundo do telão durante as partidas",
        "Estádio à noite.",
        cenario(
            "The same kind of modern football stadium at night under strong floodlights, seen from a high TV "
            "camera, glowing green pitch, light haze in the beams, dark sky."
        ),
    ),
    (
        "cenarios/sala-de-analise.webp",
        1920,
        1080,
        "Fundo da área do aluno (o clube)",
        "Sala de análise do clube.",
        cenario(
            "Inside a football club's data analysis room next to the locker room: wall of monitors with abstract "
            "charts and pitch heatmaps (no readable text), tactics board with magnets, a few jerseys on hangers "
            "in plain colors without numbers or logos, cool blue ambient light."
        ),
    ),
    (
        "cenarios/estudio.webp",
        1920,
        1080,
        "Fundo do painel do professor e da tabela final do telão",
        "Estúdio da emissora.",
        cenario(
            "A modern sports TV studio with a curved LED wall showing an abstract league table glow (no "
            "readable text), glossy dark floor, presenter desk on the right side, yellow and blue light strips."
        ),
    ),
    (
        "trofeu.png",
        800,
        1000,
        "Tabela final do telão (líder) e liga encerrada",
        "Troféu da liga.",
        (
            "Fictional football league trophy: tall stylized cup made of gold with an electric blue crystal band, the "
            "handles shaped like rising chart lines, on a short dark base. Studio product shot, dramatic rim light, "
            f"no text, no engraving. {FUNDO_TRANSPARENTE}"
        ),
    ),
]

ICONES = [
    ("tarefa", "Bloco de tarefas", "a checklist clipboard with one checked box"),
    (
        "colab",
        "Botão para abrir o notebook",
        "an open laptop showing a code notebook with colored cells (no readable text)",
    ),
    ("decisao", "Bloco de decisão", "a tactics board with two arrows and a circled X"),
    (
        "relatorio",
        "Bloco de relatório ao técnico",
        "a sheet of paper with a small chart and lines of text (no readable letters)",
    ),
    ("xp", "Pontos de experiência", "a glowing star with a small upward arrow"),
    ("lesao", "Jogador lesionado (elenco e telão)", "a medical cross on a round badge"),
    (
        "cartao-amarelo",
        "Cartões no telão",
        "a single yellow referee card held slightly tilted",
    ),
    (
        "cartao-vermelho",
        "Expulsão no telão",
        "a single red referee card held slightly tilted",
    ),
    (
        "gol",
        "Gols no telão e nos resultados",
        "a football ball hitting the back of a net",
    ),
]

NIVEIS = [
    ("estagiario", "a simple bronze badge with a magnifying glass"),
    ("analista-junior", "a silver badge with a small bar chart"),
    ("analista", "a gold badge with a scatter plot and trend line"),
    ("cientista", "a gold and blue badge with a neural network diagram"),
    (
        "cientista-chefe",
        "an ornate gold and blue badge with a laurel wreath around a glowing chart",
    ),
]

SIMBOLOS = [
    ("bola", "a classic football"), ("estrela", "a five-pointed star"), ("raio", "a lightning bolt"),
    ("coroa", "a crown"), ("leao", "a roaring lion head"), ("aguia", "an eagle with spread wings"),
    ("lobo", "a wolf head howling"), ("touro", "a charging bull head"), ("tubarao", "a shark leaping"),
    ("coruja", "an owl facing forward"), ("castelo", "a castle tower"), ("ancora", "a ship anchor"),
    ("arvore", "a broad tree"), ("montanha", "two mountain peaks"), ("chama", "a flame"),
    ("onda", "a curling ocean wave"), ("engrenagem", "a gear"), ("grafico", "a rising bar chart with three bars"),
]  # fmt: skip

for nome, onde, assunto in ICONES:
    ITENS.append(
        (
            f"icones/{nome}.png",
            128,
            128,
            onde,
            f"Ícone: {onde.lower()}.",
            icone(assunto),
        )
    )
for numero, (nome, assunto) in enumerate(NIVEIS, 1):
    ITENS.append(
        (
            f"niveis/{nome}.png",
            256,
            256,
            "Nível do aluno, ao lado do XP",
            f"Selo do nível {numero} de 5.",
            nivel(numero, assunto),
        )
    )
for nome, assunto in SIMBOLOS:
    ITENS.append(
        (
            f"escudo/simbolos/{nome}.png",
            256,
            256,
            "Editor de escudo e escudos de todos os clubes",
            f"Símbolo de escudo: {nome}. Branco, colorido pelo jogo.",
            simbolo(assunto),
        )
    )

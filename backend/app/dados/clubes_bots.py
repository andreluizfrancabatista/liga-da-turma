"""Nomes e cores fictícios dos clubes bots. Todas as cidades foram inventadas para o jogo."""

import random

CIDADES = [
    "Porto Candeia", "Monte Caju", "Vila Tamboril", "Serra do Pavio", "Barra do Umbuzal", "Alto Jatobeiro",
    "Campo do Lume", "Lagoa Espelhada", "Pedra Cantante", "Rio Cravinho", "Ponte Amarela", "Morro do Sabiá",
    "Vale das Cuias", "Nova Arapuca", "Santa Pitomba", "Ilha do Cutelo", "Poço Estrelado", "Ribeirão do Fole",
    "Mata Ligeira", "Chapada do Sino", "Estação Goiabal", "Boca da Serragem", "Campina Torta", "Areal do Norte",
    "Cachoeira Muda", "Pouso do Bem-te-vi", "Vereda Nova", "Cruz do Ipezal", "Olho de Brejo", "Passo da Lontra",
    "Brejo do Trovão", "Lajedo Fundo", "Rio das Garças", "Morada do Vento", "Coqueiral do Sul", "Ponta do Vigia",
    "Sertão do Galo", "Várzea Comprida", "Serra Azulada", "Barra Ventosa", "Pedra do Chapéu", "Riacho Manso",
    "Capão do Ouro", "Itaquaré", "Jacarandá do Leste", "Porto das Velas", "Campo das Araras", "Tapera Velha",
]  # fmt: skip
# Formas de nome de clube; {} é a cidade. Combinações genéricas, sem imitar nenhum clube real
FORMAS = [
    "Atlético {}", "União {}", "Operário {}", "Independente {}", "Esporte Clube {}", "Sociedade Esportiva {}",
    "Associação Atlética {}", "Clube Recreativo {}", "{} Futebol Clube", "{} Esporte Clube", "Estrela de {}",
    "Real {}", "Juventude {}", "Sport {}", "Comercial {}", "Ferroviário {}", "Unidos de {}", "Tupinambá {}",
    "Guarani de {}", "Colorado {}", "Leões de {}", "Ipiranga de {}",
]  # fmt: skip
PREFIXOS = FORMAS  # nome antigo, mantido para quem importava
CORES = [
    ("#B3261E", "#FFFFFF"), ("#0B5FA5", "#FFD23F"), ("#1B7F4B", "#FFFFFF"), ("#4A2C82", "#F2C14E"),
    ("#111827", "#F97316"), ("#0F766E", "#F5F5F4"), ("#9F1239", "#FDE68A"), ("#1E3A8A", "#DC2626"),
    ("#CA8A04", "#1F2937"), ("#334155", "#38BDF8"), ("#166534", "#FACC15"), ("#7C2D12", "#FED7AA"),
]  # fmt: skip


def sortear(quantidade: int, chaves_usadas: set[str], chave) -> list[tuple[str, str, str]]:
    """Sorteia (nome, cor primária, cor secundária), usando cada cidade uma vez antes de repetir."""
    cidades = random.sample(CIDADES, len(CIDADES))
    formas = random.sample(FORMAS, len(FORMAS))
    todos = []
    for volta in range(len(formas)):
        todos += [formas[(i + volta) % len(formas)].format(cidade) for i, cidade in enumerate(cidades)]
    livres = [n for n in todos if chave(n) not in chaves_usadas]
    if len(livres) < quantidade:
        raise ValueError("não há nomes suficientes para os clubes bots")
    return [(nome, *random.choice(CORES)) for nome in livres[:quantidade]]


def nomes_variados(sorteio: random.Random, cidades: list[str]) -> list[str]:
    """Um nome por cidade, sem repetir a forma enquanto houver forma nova (o estadual do modo carreira)."""
    formas = []
    while len(formas) < len(cidades):
        formas += sorteio.sample(FORMAS, len(FORMAS))
    return [forma.format(cidade) for forma, cidade in zip(formas, cidades, strict=False)]

"""Listas do filtro de nomes. Escreva sempre em minúsculas e sem acentos.

PALAVRAS_INTEIRAS: só bloqueiam quando aparecem como palavra isolada (evita barrar
"Curitibanos" ou "Cubatão"). TRECHOS: bloqueiam em qualquer posição da palavra.
Nenhum filtro é completo: o professor pode renomear qualquer clube no painel.
"""

PALAVRAS_INTEIRAS = frozenset(
    """
    cu cus cuzao cuzona rola rolas pinto xota xana xereca teta tetas peido cagao cagada
    bosta bostas merda merdas porra porras puta putas puto putos putinha putona pqp fdp vsf vtnc tnc krl
    crl viado viados veado bicha bichas bichona sapatao traveco retardado retardada mongol mongoloide
    macaco macacos macaca crioulo crioula nazi nazista hitler estupro estuprador
    corno corna cornos vadia vadias quenga rapariga vagabunda vagabundo arrombado arrombada
    foda fodase foder fodido fodida gozo gozar gozada punheta siririca boquete broxa tarado tarada
    cocaina maconha crack fuck fucker shit bitch dick cock pussy nigger nigga whore slut sex sexo porn porno
    """.split()
)

TRECHOS = frozenset(
    """
    caralh bucet punhet boquet arrombad fodas putari cuzao cuzin escrot xoxot piroc piroqu merda
    viadinh viadao estupr pedofil nazis hitler nigger fuck masturb porno prostitu
    """.split()
)

# Nomes de clubes reais mais prováveis, sem "FC", "EC" e parecidos. Só bloqueia o nome exato.
CLUBES_REAIS = frozenset(
    n.strip()
    for n in """
    flamengo, fluminense, vasco, vasco da gama, botafogo, palmeiras, corinthians, sao paulo, santos, cruzeiro,
    atletico mineiro, galo mineiro, america mineiro, gremio, internacional, inter, athletico paranaense,
    atletico paranaense, coritiba, bahia, vitoria, sport recife, sport, santa cruz, nautico, fortaleza, ceara,
    goias, atletico goianiense, vila nova, cuiaba, bragantino, red bull bragantino, ponte preta, guarani,
    portuguesa, juventude, chapecoense, avai, figueirense, criciuma, parana, paysandu, remo, uberlandia, uberaba,
    ituiutaba, ituiutabana, boa, mirassol, novorizontino, londrina, operario ferroviario,
    barcelona, real madrid, atletico madrid, sevilla, valencia, manchester united, manchester city, liverpool,
    chelsea, arsenal, tottenham, bayern, bayern munchen, bayern de munique, borussia dortmund, juventus, milan,
    inter de milao, internazionale, napoli, roma, psg, paris saint germain, ajax, benfica, porto, sporting,
    boca juniors, river plate, inter miami, al nassr, al hilal
    """.split(",")
)

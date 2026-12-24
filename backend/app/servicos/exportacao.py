import csv
import io
from zoneinfo import ZoneInfo

from app.esquemas import XpDaLiga
from app.modelos import Liga
from app.servicos.ligas import alunos

FUSO = ZoneInfo("America/Sao_Paulo")


def _seguro(valor: object) -> str:
    """Evita que um nome começando com = + - @ vire fórmula ao abrir o CSV numa planilha."""
    texto = "" if valor is None else str(valor)
    return "'" + texto if texto[:1] in ("=", "+", "-", "@", "\t", "\r") else texto


def csv_alunos(liga: Liga, xp: XpDaLiga) -> bytes:
    """UTF-8 com BOM, ponto e vírgula e vírgula decimal: abre direto no Excel e no LibreOffice em português.

    A nota é o XP dividido por 10 (o semestre vale 100 XP).
    """
    colunas = ["nome", "clube", "xp_total", "nota", "nivel", "relatorios_corrigidos", "relatorios_pendentes"]
    colunas += [f"xp_missao_{r.numero}" for r in xp.rodadas]
    saida = io.StringIO()
    escritor = csv.writer(saida, delimiter=";", lineterminator="\r\n")
    escritor.writerow([*colunas, "entrou_em", "ultimo_acesso_em"])
    cadastro = {a.id: a for a in alunos(liga)}
    for x in xp.alunos:
        a = cadastro[x.aluno_id]
        datas = [d.astimezone(FUSO).strftime("%Y-%m-%d %H:%M") if d else "" for d in (a.entrou_em, a.ultimo_acesso_em)]
        nota = str(x.total / 10).replace(".", ",").removesuffix(",0")
        numeros = [
            x.relatorios_corrigidos,
            x.relatorios_pendentes,
            *(x.por_rodada.get(r.numero, 0) for r in xp.rodadas),
        ]
        linha = [_seguro(x.nome), _seguro(x.clube.nome), x.total, nota, x.nivel, *numeros, *datas]
        escritor.writerow(linha)
    return saida.getvalue().encode("utf-8-sig")

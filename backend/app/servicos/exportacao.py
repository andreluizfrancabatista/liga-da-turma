import csv
import io
from zoneinfo import ZoneInfo

from app.esquemas import XpDaLiga
from app.modelos import Liga
from app.modulos import MODULOS
from app.servicos.ligas import alunos

FUSO = ZoneInfo("America/Sao_Paulo")


def _seguro(valor: object) -> str:
    """Evita que um nome começando com = + - @ vire fórmula ao abrir o CSV numa planilha."""
    texto = "" if valor is None else str(valor)
    return "'" + texto if texto[:1] in ("=", "+", "-", "@", "\t", "\r") else texto


def csv_alunos(liga: Liga, xp: XpDaLiga) -> bytes:
    """UTF-8 com BOM, ponto e vírgula e vírgula decimal: abre direto no Excel e no LibreOffice em português."""
    usados = [m for m in MODULOS if any(r.modulo == m for r in xp.rodadas)]
    colunas = ["nome", "clube", "xp_total", "nota_sugerida", "relatorios_corrigidos", "relatorios_pendentes"]
    colunas += [f"xp_rodada_{r.numero}" for r in xp.rodadas] + [f"xp_{m}" for m in usados]
    saida = io.StringIO()
    escritor = csv.writer(saida, delimiter=";", lineterminator="\r\n")
    escritor.writerow([*colunas, "entrou_em", "ultimo_acesso_em"])
    cadastro = {a.id: a for a in alunos(liga)}
    for x in xp.alunos:
        a = cadastro[x.aluno_id]
        datas = [d.astimezone(FUSO).strftime("%Y-%m-%d %H:%M") if d else "" for d in (a.entrou_em, a.ultimo_acesso_em)]
        numeros = [x.total, x.nota_sugerida, x.relatorios_corrigidos, x.relatorios_pendentes]
        numeros += [x.por_rodada.get(r.numero, 0) for r in xp.rodadas] + [x.por_modulo.get(m, 0) for m in usados]
        decimais = ["" if n is None else str(n).replace(".", ",") for n in numeros]
        escritor.writerow([_seguro(x.nome), _seguro(x.clube.nome), *decimais, *datas])
    return saida.getvalue().encode("utf-8-sig")

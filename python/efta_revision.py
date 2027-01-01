"""Revisión del acuerdo MERCOSUR–EFTA: textos digitales en español del expediente S-2603906 del Senado paraguayo (en lugar de la lectura con OCR
de la traducción argentina), listas corregidas y buscador de productos. Los datos están en python/datos/efta (ver revision_comun.py).

Lo llama efta_armar.py al final; también se puede correr solo:
    python python/efta_revision.py
"""
import re

import efta_listas
from csv_a_excel import convertir
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer

TABLAS = RAIZ / "docs" / "efta" / "tablas"
UNIDAD = {"Por 100 kg de peso bruto": "por 100 kg de peso bruto", "Cada uno": "por unidad"}
# Artículo 2, letra (f), del Anexo V: se aplica al cupo conjunto de vino tinto de cuatro líneas.
VINO = {"ex2204.2139", "ex2204.2149", "ex2204.2239", "ex2204.2938"}
SUBE_VINO = ("El cupo sube a 55.000 hL por un año calendario si el promedio anual exportado por el MERCOSUR dentro de él en los tres años anteriores "
             "supera 45.000 hL (Anexo V, Artículo 2, letra f)")
SIN_DESCRIPCION = {"ex0806.1029", "1517.9067"}   # celdas con error de fórmula en la planilla en español; «other» en el original en inglés


CHOCOLATE = "rebaja dentro de un cupo de {} toneladas el año 0, que sube cada año hasta {} desde el año 9; la rebaja va de 40% el año 0 a 100% desde el año 9"
CUPOS = {"TRQ-CE": "libre de arancel dentro de un cupo de 990 toneladas por año, para todos los quesos de la lista juntos",
         "TRQ-IF": "libre de arancel dentro de un cupo de 50 toneladas por año, para 1901.10.10, 1901.10.20 y 1901.10.90 juntos",
         "TRQ-WN": "mitad del arancel dentro de un cupo de 10.000 litros el año 0, que sube 10.000 litros por año hasta 100.000 desde el año 9",
         "TRQ-WC": CHOCOLATE.format("375,41", "1.119,89"), "TRQ-CH 1": CHOCOLATE.format("0,75", "1,25"), "TRQ-CH 2": CHOCOLATE.format("10,34", "28,80"),
         "TRQ-CH 3": CHOCOLATE.format("201,21", "466,30") + ", para 1806.31.10 y 1806.31.20 juntos",
         "TRQ-CH 4": CHOCOLATE.format("3.579,23", "10.340,00") + ", para 1806.32.10 y 1806.32.20 juntos", "TRQ-CH 5": CHOCOLATE.format("1.457,34", "4.067,64")}
SOJA = {"2304001x": "Tortas y demás residuos sólidos de la extracción del aceite de soja (soya), para la alimentación animal: para alimento para peces",
        "2304001y": "Tortas y demás residuos sólidos de la extracción del aceite de soja (soya), para la alimentación animal: los demás"}


def mercosur(cod, c, base, nota):
    cero = base == "0" and c not in ("0", "E")
    base = "" if base in ("", "-") else f". Arancel de base de Paraguay: {base.replace('.', ',')}%" + (", ya parte de cero" if cero else "")
    c = c.replace("(*)", "")
    m = re.fullmatch(r"FP(\d+)%Y(\d+)", c)
    if c == "0":
        t = "libre de arancel desde la entrada en vigor"
    elif c.isdigit():
        t = f"el arancel baja hasta cero el 1 de enero del año {c}"
    elif m:
        t = f"rebaja de {m[1]}% del arancel" + ("" if m[2] == "0" else f", que se completa en el año {m[2]}")
    elif c == "E":
        t = "excluido: sin rebaja"
    else:
        t = CUPOS[c] + ". El cupo es de todo el MERCOSUR; fuera de él no hay compromiso"
        nota = ""                                # la nota de estas líneas dice eso mismo
    if cod == "2106.90.30":
        t += ". Los productos de aceite de pescado con omega 3 quedan libres desde la entrada en vigor (Anexo II, nota 2)"
    return t + base + (f". Nota de la lista: {nota}" if nota else "")


def suiza(cod, u, a, menos, esp):
    if esp.startswith("Suiza le otorga"):       # dos tratos propios de Paraguay: maní para siembra y azúcar de caña
        return esp
    if a == "0":
        t = "libre de arancel"
    elif a == "NC":
        t = "sin compromiso"
    elif a == "PCM":
        t = "arancel según el mecanismo de compensación de precios"
    elif a:
        t = f"{a} francos suizos {UNIDAD.get(u, u.lower())}"
    else:
        t = f"arancel general menos {menos} francos suizos {UNIDAD.get(u, u.lower())}" if menos else "ver la tabla"
    if cod in VINO:
        assert "50.000 hL" in esp
        esp = f"{esp.rstrip('.')}. {SUBE_VINO}"
    return t + (f". {esp}" if esp else "")


def noruega(a, e):
    if a == e and a in ("Exención", "Excluidos"):
        return {"Exención": "libre de arancel", "Excluidos": "excluido: sin rebaja"}[a]
    if "*" in (a, e):
        return "producto agrícola procesado: el arancel lo publica Noruega (Anexo IV, Artículo 2)"
    if (a, e) == ("", "Exención"):                # cervezas 2203.0040 y 2203.0090: la otra columna está vacía también en el original
        return "libre del arancel específico; el Anexo deja vacía la columna del arancel en porcentaje"
    if len(a) > 30:
        return a if a == e else f"{a} {e}" if a.startswith(("Arancel", "Exclui")) else f"{a.rstrip('.')}; o {e}"
    e = re.sub(r"^([\d,]+)( S$)?", lambda m: f"{m[1]} coronas por {'pieza' if m[2] else 'kg'}", e)      # S: por pieza (encabezado del Anexo IV)
    return " o ".join(x for x in (a, e) if x and x != "-") or "ver la tabla"


def islandia(cod, a, e):
    if "(*)" in (a, e):
        return "mitad del arancel que rige dentro del cupo mundial de carne vacuna de Islandia en la OMC (95 toneladas al año)"
    if "NC" in (a, e):
        return "sin compromiso"
    if a in ("", "0") and e in ("", "0"):
        return "libre de arancel"
    return " más ".join(x for x in (f"{a}%" if a not in ("", "0") else "", f"{e} coronas por {'unidad' if cod[:2] == '06' else 'kg'}" if e not in ("", "0") else "") if x)


def capitulo(c):
    """«Capítulo 3» (Islandia y Noruega) y «03» (Suiza) se muestran igual en el buscador."""
    m = re.fullmatch(r"(?:Capítulo )?(\d{1,2})", c)
    return f"Capítulo {int(m[1]):02d}" if m else c


def revisar():
    efta_listas.main()
    for p in sorted(TABLAS.glob("*.csv")):
        convertir(p)
    aplicar("efta")
    limpio = lambda x: re.sub(r"^[-\s]+", "", x)
    f = []
    d = leer(TABLAS / "anexo_ii_mercosur_otorga_a_la_aelc.csv")
    f += [[c, limpio(x), 1, "Paraguay a los países de la EFTA", mercosur(c, k, b, n)]
          for c, x, k, b, n in zip(d.NCM_2025, d.DESCRIPCION, d.CATEGORIA, d.BASE_PARAGUAY, d.COMENTARIOS)]
    d = leer(TABLAS / "anexo_iii_islandia_otorga_al_mercosur.csv")
    f += [[capitulo(c), limpio(x), 0, "Islandia a Paraguay", islandia(c, a, b)] for c, x, a, b in zip(d.iloc[:, 0], d.DESCRIPCION, d.AD_VALOREM_PCT, d.ESPECIFICO_ISK)]
    d = leer(TABLAS / "anexo_iv_noruega_otorga_al_mercosur.csv")
    f += [[capitulo(re.sub(r"^(\d{4})(\d{3,4}[xy]?)$", r"\1.\2", c)), SOJA.get(c, limpio(x)), 0, "Noruega a Paraguay", noruega(a, b)]
          for c, x, a, b in zip(d.iloc[:, 0], d.DESCRIPCION, d.ARANCEL_AD_VALOREM, d.ARANCEL_ESPECIFICO)]
    d = leer(TABLAS / "anexo_v_suiza_otorga_al_mercosur.csv")
    assert set(d.iloc[:, 0][d.DESCRIPCION == ""]) == SIN_DESCRIPCION
    f += [[capitulo(c), limpio(x) or "Sin descripción en la planilla en español (en el original en inglés, «other»)", 0, "Suiza y Liechtenstein a Paraguay", suiza(c, u, a, m, s)]
          for c, x, u, a, m, s in zip(d.iloc[:, 0], d.DESCRIPCION, d.UNIDAD, d.ARANCEL_PREFERENCIAL, d.NMF_MENOS, d.DISPOSICIONES_ESPECIALES)]
    guardar_preferencias("efta", f)


if __name__ == "__main__":
    revisar()

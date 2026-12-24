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
UNIDAD = {"Por 100 kg de peso bruto": "por 100 kg", "Cada uno": "por unidad"}


def mercosur(c, base, nota):
    base = "" if base in ("", "-") else f". Arancel de base de Paraguay: {base.replace('.', ',')}%"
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
        assert c.startswith("TRQ"), c
        t = f"rebaja dentro de un cupo ({c}, ver el Anexo II)"
    return t + base + (". Tiene una nota en la tabla" if nota else "")


def suiza(u, a, menos, esp):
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
    return t + (f". {esp}" if esp else "")


def noruega(a, e):
    if a == e and a in ("Exención", "Excluidos"):
        return {"Exención": "libre de arancel", "Excluidos": "excluido: sin rebaja"}[a]
    if "*" in (a, e):
        return "producto agrícola procesado: el arancel lo publica Noruega (Anexo IV, Artículo 2)"
    if len(a) > 30:
        return a if a == e else f"{a} {e}"
    return " o ".join(x for x in (a, re.sub(r"^([\d,]+)", r"\1 coronas por kg", e)) if x and x != "-") or "ver la tabla"


def islandia(a, e):
    if "(*)" in (a, e):
        return "mitad del arancel que rige dentro del cupo mundial de carne vacuna de Islandia en la OMC (95 toneladas al año)"
    if "NC" in (a, e):
        return "sin compromiso"
    if a in ("", "0") and e in ("", "0"):
        return "libre de arancel"
    return " más ".join(x for x in (f"{a}%" if a not in ("", "0") else "", f"{e} coronas por kg o pieza" if e not in ("", "0") else "") if x)


def revisar():
    efta_listas.main()
    for p in sorted(TABLAS.glob("*.csv")):
        convertir(p)
    aplicar("efta")
    limpio = lambda x: re.sub(r"^[-\s]+", "", x)
    f = []
    d = leer(TABLAS / "anexo_ii_mercosur_otorga_a_la_aelc.csv")
    f += [[c, limpio(x), 1, "Paraguay a los países de la EFTA", mercosur(k, b, n)]
          for c, x, k, b, n in zip(d.NCM_2025, d.DESCRIPCION, d.CATEGORIA, d.BASE_PARAGUAY, d.COMENTARIOS)]
    d = leer(TABLAS / "anexo_iii_islandia_otorga_al_mercosur.csv")
    f += [[c, limpio(x), 0, "Islandia a Paraguay", islandia(a, b)] for c, x, a, b in zip(d.iloc[:, 0], d.DESCRIPCION, d.AD_VALOREM_PCT, d.ESPECIFICO_ISK)]
    d = leer(TABLAS / "anexo_iv_noruega_otorga_al_mercosur.csv")
    f += [[re.sub(r"^(\d{4})(\d{3,4}[xy]?)$", r"\1.\2", c), limpio(x), 0, "Noruega a Paraguay", noruega(a, b)]
          for c, x, a, b in zip(d.iloc[:, 0], d.DESCRIPCION, d.ARANCEL_AD_VALOREM, d.ARANCEL_ESPECIFICO)]
    d = leer(TABLAS / "anexo_v_suiza_otorga_al_mercosur.csv")
    f += [[c, limpio(x), 0, "Suiza y Liechtenstein a Paraguay", suiza(u, a, m, s)]
          for c, x, u, a, m, s in zip(d.iloc[:, 0], d.DESCRIPCION, d.UNIDAD, d.ARANCEL_PREFERENCIAL, d.NMF_MENOS, d.DISPOSICIONES_ESPECIALES)]
    guardar_preferencias("efta", f)


if __name__ == "__main__":
    revisar()

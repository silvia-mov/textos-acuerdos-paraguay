"""Tablas del Apéndice 3.7 del Anexo II del ACE 59 (Ecuador otorga a Paraguay), en docs/ace59/tablas/:

  1. ecuador_a_paraguay_preferencias_congeladas: productos cuya preferencia queda fija según su nota (no se
     desgravan, o el programa termina en una preferencia fija). Una fila por tratamiento: un código puede repetirse
     cuando la nota distingue productos.
  2. ecuador_a_paraguay_preferencias_historicas: productos que tuvieron una preferencia fija hasta una fecha y después
     siguieron el Programa de Liberación Comercial. No están congelados.

La preferencia es la rebaja sobre el arancel; no es el arancel que se paga. Lista y notas: SICE (OEA), comprobadas con
el PDF y el consolidado de preferencias de la ALADI (planillas de 2023). Uso: python python/ace59_preferencias.py
"""
import re
from pathlib import Path

import pandas as pd

from csv_a_excel import convertir

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "python" / "datos" / "ace59"
TABLAS = RAIZ / "docs" / "ace59" / "tablas"


def pct(patron, nota):
    m = re.search(patron, nota, re.I)
    return int(m.group(1)) if m else None


def fecha(t):
    d, m, a = t.split("/")
    return f"{int(d):02d}/{int(m):02d}/{a}"


def leer_nota(n):
    """Devuelve (tipo, preferencia sin cupo o fuera del cupo, dentro del cupo, cupo en toneladas, desde, hasta)."""
    if re.match(r"CUPO", n):
        ton = re.search(r"CUPO ([\d,.]+)", n, re.I).group(1)
        dentro = pct(r"dentro del cupo[^%]*? (?:es|de)(?: del?)? ?(\d+) ?%", n)
        dentro = pct(r"con una preferencia fija de ?(\d+) ?%", n.split("Fuera")[0]) if dentro is None else dentro
        fuera = pct(r"Fuera de[l ]*cupo.*?(\d+) ?%", n)
        tipo = ("cupo: fija fuera del cupo; dentro sigue el Programa" if "preferencia inicial" in n
                else "cupo: fija dentro y fuera (Artículo 24)")
        return tipo, fuera, dentro, ton, "", ""
    m2 = re.search(r"a partir de[l ]*(\d+/\d+/\d{4}),? se otorga una preferencia fija del? ?(\d+) ?%", n, re.I)
    m3 = re.search(r"continuará otorgando (\d+) ?% de preferencia fija a partir de[l ]*(\d+/\d+/\d{4})", n, re.I)
    m4 = re.search(r"otorga(?:rá)? (\d+) ?% de preferencia fija a partir de[l ]*(\d+/\d+/\d{4})", n, re.I)
    if m4:
        return "fija al terminar el Programa", int(m4.group(1)), None, "", fecha(m4.group(2)), ""
    if m2:
        return "fija al terminar el Programa", int(m2.group(2)), None, "", fecha(m2.group(1)), ""
    if m3:
        return "fija desde una fecha", int(m3.group(1)), None, "", fecha(m3.group(2)), ""
    inicial = pct(r"(\d+) ?%", n)
    if re.search(r"no se desgrava", n, re.I):
        return "no se desgrava (condiciones del ACE N° 30)", inicial, None, "", "", ""
    if re.search(r"no se aplica", n, re.I):
        return "el Programa no se aplica hasta que las partes lo acuerden", inicial, None, "", "", ""
    if re.search(r"no sujeto a desgravación", n, re.I):
        return "no sujeto a desgravación (Artículo 24)", inicial, None, "", "", ""
    m = re.match(r"(\d+) ?% (?:de preferencia )?hasta el ?(\d+/\d+/\d{4}),? a partir de[l ]*(\d+/\d+/\d{4}) continuará", n, re.I)
    if m:
        return "historica", int(m.group(1)), None, "", fecha(m.group(3)), fecha(m.group(2))
    return "", None, None, "", "", ""


def lista():
    filas = [l.split("\t") for l in (DATOS / "textos" / "anexo_ii_ap_3_7.txt").read_text(encoding="utf-8").splitlines()]
    d = pd.DataFrame([f + [""] * (5 - len(f)) for f in filas if re.fullmatch(r"\d{8}", f[0])],
                     columns=["NALADISA96", "DESCRIPCION", "PRODUCTO", "CRONOGRAMA", "NOTA"])
    r = d.NOTA.map(leer_nota)
    for i, c in enumerate(["TIPO", "PREFERENCIA_FIJA_PCT", "PREFERENCIA_DENTRO_CUPO_PCT", "CUPO_TONELADAS", "DESDE", "HASTA"]):
        d[c] = r.map(lambda x: "" if x[i] is None else str(x[i]))
    a = pd.read_csv(DATOS / "aladi_consolidado_ecuador_a_paraguay.csv", dtype=str).fillna("")
    d["ALADI_2023_PCT"] = d.NALADISA96.map(a.set_index("NALADISA96").PREFERENCIA_PCT).fillna("")
    d["SA6_APROX"] = d.NALADISA96.str[:6]
    return d


def guardar(d, nombre):
    d.to_csv(TABLAS / f"{nombre}.csv", index=False, encoding="utf-8-sig", lineterminator="\n")
    convertir(TABLAS / f"{nombre}.csv")
    print(nombre, len(d), "filas;", d.NALADISA96.nunique(), "códigos")


def comprobar(r):
    if r.ALADI_2023_PCT == "":
        return "la ALADI deja vacío el campo de preferencia" if r.PREFERENCIA_FIJA_PCT == "0" else "la ALADI deja vacío el campo; vale la nota"
    if r.ALADI_2023_PCT == r.PREFERENCIA_FIJA_PCT:
        return "coincide con la ALADI"
    if "sigue el Programa" in r.TIPO:
        return "la ALADI muestra 100%: dentro del cupo, el Programa llegó al final (PREFERENCIA_DENTRO_CUPO_PCT es la inicial)"
    if r.CUPO_TONELADAS:
        return "la ALADI muestra la preferencia dentro del cupo"
    return "la ALADI muestra un solo valor para el código; ver PRODUCTO" if r.VARIOS else "no coincide"


def main():
    d = lista()
    con = d[~d.TIPO.isin(["", "historica"])].copy()
    con["CON_CUPO"] = (con.CUPO_TONELADAS != "").map({True: "sí", False: "no"})
    con["VARIOS"] = con.NALADISA96.duplicated(keep=False) | con.NALADISA96.isin(d[d.duplicated("NALADISA96")].NALADISA96)
    con["COMPROBACION"] = con.apply(comprobar, axis=1)
    guardar(con[["NALADISA96", "SA6_APROX", "DESCRIPCION", "PRODUCTO", "CRONOGRAMA", "TIPO", "PREFERENCIA_FIJA_PCT", "DESDE",
                 "CON_CUPO", "CUPO_TONELADAS", "PREFERENCIA_DENTRO_CUPO_PCT", "NOTA", "ALADI_2023_PCT", "COMPROBACION"]],
            "ecuador_a_paraguay_preferencias_congeladas")
    his = d[d.TIPO == "historica"].rename(columns={"PREFERENCIA_FIJA_PCT": "PREFERENCIA_HASTA_ESA_FECHA_PCT", "DESDE": "PROGRAMA_DESDE"})
    guardar(his[["NALADISA96", "SA6_APROX", "DESCRIPCION", "PRODUCTO", "CRONOGRAMA", "PREFERENCIA_HASTA_ESA_FECHA_PCT", "HASTA",
                 "PROGRAMA_DESDE", "NOTA", "ALADI_2023_PCT"]], "ecuador_a_paraguay_preferencias_historicas")
    return con, his, d


if __name__ == "__main__":
    main()

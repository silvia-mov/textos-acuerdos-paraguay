"""Tablas del Apéndice 3.7 del Anexo II del ACE 59 (Ecuador otorga a Paraguay), en docs/ace59/tablas/:

  1. ecuador_a_paraguay_preferencias_congeladas: productos cuya preferencia queda fija según su nota (no se
     desgravan, o el programa termina en una preferencia fija). Una fila por tratamiento: un código puede repetirse
     cuando la nota distingue productos.
  2. ecuador_a_paraguay_preferencias_historicas: productos que tuvieron una preferencia fija hasta una fecha y después
     siguieron el Programa de Liberación Comercial. No están congelados.

  3. ecuador_a_paraguay_condiciones_especiales: códigos del Apéndice 1 sujetos a la nota (1) entre Ecuador y Paraguay (el
     Programa no se aplica hasta que las Partes lo acuerden) y códigos que remiten al Apéndice 3.7 sin aparecer en él.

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
        ton = re.search(r"CUPO ([\d,.]+)", n, re.I).group(1).replace(",", ".")
        dentro = pct(r"dentro del cupo[^%]*? (?:es|de)(?: del?)? ?(\d+) ?%", n)
        dentro = pct(r"con una preferencia fija de ?(\d+) ?%", n.split("Fuera")[0]) if dentro is None else dentro
        fuera = pct(r"Fuera de[l ]*cupo.*?(\d+) ?%", n)
        tipo = ("cupo: fija fuera del cupo; dentro sigue el Programa" if "preferencia inicial" in n
                else "cupo: fija dentro y fuera" + (" (Artículo 24)" if "Artículo 24" in n else ""))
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


def grupos_de_cupo(con):
    """Identifica cada cupo: los códigos que la nota nombra «en conjunto» comparten una sola cantidad."""
    grupo, ids = [], {}
    for r in con.itertuples():
        if not r.CUPO_TONELADAS:
            grupo.append(("", ""))
            continue
        cod = " ".join(sorted({r.NALADISA96, *re.findall(r"\b\d{8}\b", r.NOTA)}))
        clave = cod if " " in cod else f"{cod} {r.PRODUCTO}".strip()
        grupo.append((f"cupo {ids.setdefault(clave, len(ids) + 1)}", clave))
    return grupo


def leer_aladi():
    """El consolidado trae varias líneas para algunos códigos (cupo, fuera del cupo, variantes): {(código, producto): {línea: %}}."""
    out = {}
    for r in pd.read_csv(DATOS / "aladi_ecuador_varias_lineas.csv", dtype=str).fillna("").itertuples():
        out.setdefault((r.NALADISA96, r.PRODUCTO), {})[r.LINEA] = r.PREFERENCIA_PCT
    return out


def comprobar(r, varias):
    """Devuelve (preferencia según la ALADI para esa fila, fuera del cupo, comprobación)."""
    x = varias.get((r.NALADISA96, r.PRODUCTO))
    dentro, fuera = r.PREFERENCIA_DENTRO_CUPO_PCT, r.PREFERENCIA_FIJA_PCT
    if x is None:
        v = r.ALADI_2023_PCT
        assert v in ("", fuera), r
        return v, "", "coincide con la ALADI" if v else "la ALADI deja vacío el campo; vale la nota"
    if not r.CUPO_TONELADAS:
        v = x["cronograma"]
        assert v in ("", fuera), r
        return v, "", "coincide con la ALADI, en la línea de este producto" if v else "la ALADI deja vacío el campo; vale la nota"
    c, f, g = x["cupo"], x.get("fuera del cupo"), x["cronograma"]
    if c:
        assert c == dentro and f in (None, fuera), r
        return c, f or "", ("coincide con la ALADI dentro y fuera del cupo" if f else "coincide con la ALADI dentro del cupo; la ALADI no trae una línea para fuera del cupo")
    if g and "sigue el Programa" in r.TIPO:
        return g, "", "la ALADI muestra 100%: dentro del cupo, el Programa llegó al final (PREFERENCIA_INICIAL_DENTRO_CUPO_PCT es la del comienzo)"
    if g:
        return "", "", f"la ALADI deja vacío el campo en la línea del cupo y muestra {g}% en otra línea, sin condición; vale la nota"
    return "", "", "la ALADI deja vacío el campo dentro y fuera del cupo; vale la nota"


def aclaracion(r):
    """Lo que conviene saber de la fila y no está en su nota."""
    if r.NALADISA96 in ADUANA_CUPO:
        return (f"la aduana de Ecuador muestra 100% para Paraguay en {ADUANA_CUPO[r.NALADISA96]} (consultado el 30/12/2026); el Acuerdo dice "
                f"{r.PREFERENCIA_DENTRO_CUPO_PCT}% dentro del cupo y {r.PREFERENCIA_FIJA_PCT}% fuera")
    if r.NALADISA96 == "02102000":
        return "el Acuerdo pone 5 toneladas en cada una de las dos filas de este código y no aclara si es un solo cupo o son dos: no sumarlas"
    if r.NALADISA96 in ("40122000", "63090000"):
        return ("el artículo 11 del Acuerdo excluye del Programa de Liberación Comercial a las mercancías usadas; la ALADI y la aduana de Ecuador "
                f"muestran {r.PREFERENCIA_FIJA_PCT}% para este código (consultado el 30/12/2026)")
    return ""


# consulta del arancel de la aduana de Ecuador (https://mesadeservicios.aduana.gob.ec/arancel/), 25/12/2026
ADUANA_EC = {
    "05030000": "la aduana de Ecuador aplica 100% a Paraguay en el ítem 0511.99.90.00, donde la ALADI ubica este código (consultado el 25/12/2026)",
    "05100049": "la aduana de Ecuador aplica 100% a Paraguay para este código, en el ítem 0510.00.10.00 (consultado el 25/12/2026)",
}


ADUANA_CUPO = {"02012000": "0201.20.00.00", "02013000": "0201.30.00.10 y 0201.30.00.90", "02022000": "0202.20.00.00",
               "02023000": "0202.30.00.10 y 0202.30.00.90", "04031010": "0403.20.00.00"}     # la misma consulta, 30/12/2026


def condiciones(d):
    filas = [l.split("\t") for l in (DATOS / "textos" / "anexo_ii_ap_1_ec.txt").read_text(encoding="utf-8").splitlines()]
    a = pd.read_csv(DATOS / "aladi_consolidado_ecuador_a_paraguay.csv", dtype=str).fillna("").set_index("NALADISA96").PREFERENCIA_PCT
    out = []
    for f in filas:
        if not re.fullmatch(r"\d{8}", f[0]):
            continue
        cron, nota = f[6].strip(), f[7].strip()          # columna de Paraguay
        if nota == "(1)":
            cond = "el Programa no se aplica: la desgravación a 15 años y las demás condiciones empiezan cuando las Partes lo acuerden (nota 1 del Apéndice 1, Ecuador–Paraguay)"
            com = "tiene una preferencia inicial fija de 40% según el Apéndice 3.7: ver la tabla de preferencias fijas" if f[0] in set(d[d.PREFERENCIA_FIJA_PCT == "40"].NALADISA96) else "sin porcentaje en el consolidado de la ALADI; vacío no significa 0%, y el cronograma no indica una preferencia vigente"
        elif "3.7" in cron and f[0] not in set(d.NALADISA96):
            cond = "remite al Apéndice 3.7, pero el código no aparece en ese Apéndice"
            com = "la ALADI muestra 100% (consolidado de 2023 y Consulta Integrada); " + ADUANA_EC[f[0]]
        else:
            continue
        out.append([f[0], f[0][:6], f[1].strip(), cron, nota, cond, a.get(f[0], ""), com])
    return pd.DataFrame(out, columns=["NALADISA96", "SA6_APROX", "DESCRIPCION", "APENDICE_1", "NOTA_APENDICE_1", "CONDICION", "ALADI_2023_PCT", "COMENTARIO"])


def main():
    d = lista()
    con = d[~d.TIPO.isin(["", "historica"])].copy()
    con["CON_CUPO"] = (con.CUPO_TONELADAS != "").map({True: "sí", False: "no"})
    con[["CUPO_GRUPO", "CUPO_CODIGOS"]] = grupos_de_cupo(con)
    varias = leer_aladi()
    con[["ALADI_2023_PCT", "ALADI_2023_FUERA_DEL_CUPO_PCT", "COMPROBACION"]] = [comprobar(r, varias) for r in con.itertuples()]
    con["ACLARACION"] = [aclaracion(r) for r in con.itertuples()]
    inicial = con.TIPO.str.contains("sigue el Programa")
    con["PREFERENCIA_INICIAL_DENTRO_CUPO_PCT"] = con.PREFERENCIA_DENTRO_CUPO_PCT.where(inicial, "")
    con["PREFERENCIA_FIJA_DENTRO_CUPO_PCT"] = con.PREFERENCIA_DENTRO_CUPO_PCT.where(~inicial, "")
    guardar(con[["NALADISA96", "SA6_APROX", "DESCRIPCION", "PRODUCTO", "CRONOGRAMA", "TIPO", "PREFERENCIA_FIJA_PCT", "DESDE",
                 "CON_CUPO", "CUPO_TONELADAS", "CUPO_GRUPO", "CUPO_CODIGOS", "PREFERENCIA_FIJA_DENTRO_CUPO_PCT",
                 "PREFERENCIA_INICIAL_DENTRO_CUPO_PCT", "NOTA", "ALADI_2023_PCT", "ALADI_2023_FUERA_DEL_CUPO_PCT",
                 "COMPROBACION", "ACLARACION"]],
            "ecuador_a_paraguay_preferencias_congeladas")
    his = d[d.TIPO == "historica"].rename(columns={"PREFERENCIA_FIJA_PCT": "PREFERENCIA_HASTA_ESA_FECHA_PCT", "DESDE": "PROGRAMA_DESDE"})
    guardar(his[["NALADISA96", "SA6_APROX", "DESCRIPCION", "PRODUCTO", "CRONOGRAMA", "PREFERENCIA_HASTA_ESA_FECHA_PCT", "HASTA",
                 "PROGRAMA_DESDE", "NOTA", "ALADI_2023_PCT"]], "ecuador_a_paraguay_preferencias_historicas")
    guardar(condiciones(d), "ecuador_a_paraguay_condiciones_especiales")
    return con, his, d


if __name__ == "__main__":
    main()

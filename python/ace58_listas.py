"""ACE 58: tablas de preferencias Paraguay–Perú (Anexo II-B), leídas de los textos revisados de docs/ace58/textos.

Los textos de las listas tienen columnas separadas por tabulaciones y salen de los Excel del SICE (OEA), cotejados con
la versión en portugués de Siscomex y con el facsímil de la ALADI. No se usa OCR.
Las listas originales (2005) y las modificadas por el Protocolo 4 se guardan en archivos distintos.
Uso: python python/ace58_listas.py
"""
import re
from pathlib import Path

import pandas as pd

import csv_a_excel

DOCS = Path(__file__).resolve().parent.parent / "docs" / "ace58"
TEXTOS, TABLAS = DOCS / "textos", DOCS / "tablas"
CODIGO = re.compile(r"\d{8}")
CRONOGRAMA = re.compile(r"A|B3|B4|C3\.[a-h]|D5|D6")
LISTAS = {"paraguay_a_peru": ("anexo_ii_apendice_1_b", "Paraguay", "Perú", "I-B"),
          "peru_a_paraguay": ("anexo_ii_apendice_2_b", "Perú", "Paraguay", "II-B")}
DESGLOSES = {"VII": ("anexo_ii_apendice_7", "Paraguay", "Perú"), "VIII": ("anexo_ii_apendice_8", "Perú", "Paraguay")}

# Situaciones de la celda «Cronograma». Primero las que no son un cronograma: «Ver Apéndice VII» tiene una A.
INMEDIATA, GENERAL, HISTORICO = "Desgravación inmediata", "Cronograma general", "Patrimonio histórico"
OTROS, REMISION, EXCLUIDO, USADO = "Otros cronogramas", "Remisión a otro apéndice", "Producto excluido", "Bien usado"
PENDIENTE = "Información pendiente de verificación"
# Tratamiento según las condiciones del producto
SUSPENDIDO, CONDICIONADA = "Programa suspendido", "Preferencia condicionada"
VARIOS, COMPLETA = "Varios tratamientos", "Cronograma terminado"

P4 = "Protocolo 4 (vigente desde el 16/10/2007)"
P4_ART5 = ["28352500", "33041000", "33042000", "33043000", "33049100", "33049900", "73079100", "73079200", "73079300",
           "73079900"]
AGRO = "Régimen agropecuario de Perú: ver las condiciones en la llamada (1) de la lista"
CUPO = ("Cupo: el texto le asigna al maíz amarillo duro el cronograma D6, que termina en 2017, pero la ALADI "
        "registra 95% con cupo. La SUNAT registra 100% desde 2017, sin marca de cupo")
ALADI = Path(__file__).resolve().parent / "datos" / "ace58" / "preferencias_aladi.csv"  # la arma ace58_aladi.py
TEXTIL = ("Textil sin requisito de origen en el Apéndice 2 del Anexo V: el programa está en suspenso y solo se mantienen "
          "las preferencias del AAP.R N° 20 (Anexo II-B). ")
# Lista consolidada del AAP.R N° 20 (Protocolo de Adecuación, 6/3/1995): Perú no otorgó textiles; Paraguay, estos tres.
APR20_PARAGUAY = {"61103000", "61113000", "61130000"}
APR20_SI = "En ese acuerdo, Paraguay daba 44% a las chompas, sacos o sweaters de fibras acrílicas, de punto no elástico y sin cauchutar"
APR20_NO = "Este producto no figura en la lista consolidada de ese acuerdo"


def clave(celda):
    """Cronograma sin la llamada (1) ni espacios; vacío si la celda no es un cronograma."""
    c = re.sub(r"\(1\)|\s", "", celda)
    return c if CRONOGRAMA.fullmatch(c) else ""


def categoria(celda):
    t = celda.strip()
    if re.match(r"(?i)no se le aplica", t):
        return EXCLUIDO
    if re.match(r"(?i)bienes usados", t):
        return USADO
    if re.match(r"(?i)ver ap[eé]ndice", t):
        return REMISION
    c = clave(t)
    return {"A": INMEDIATA, "B": GENERAL, "C": HISTORICO, "D": OTROS}[c[0]] if c else PENDIENTE


def anio_100(c):
    """Año en que el margen llega a 100% según el Anexo II-B. C3.h ya tiene 100% desde el primer tramo."""
    return "" if not c else "2006" if c in ("A", "C3.h") else "2012" if c[0] in "BC" else "2017"


def nota_textil(codigo, otorgante, descripcion=""):
    si = otorgante == "Paraguay" and codigo in APR20_PARAGUAY and not descripcion.startswith("Excepto")
    return TEXTIL + (APR20_SI if si else APR20_NO)


def filas(archivo):
    for linea in (TEXTOS / f"{archivo}.txt").read_text(encoding="utf-8").splitlines():
        p = [x.strip() for x in linea.split("\t")]
        if CODIGO.fullmatch(p[0]):
            yield p + [""] * (5 - len(p))


def textil(codigo):
    return 50 <= int(codigo[:2]) <= 63


def requisitos():
    d = pd.DataFrame([p[:3] for p in filas("anexo_v_apendice_2")],
                     columns=["NALADISA_96", "DESCRIPCION", "REQUISITO_ESPECIFICO_DE_ORIGEN"])
    return d


def lista(archivo, otorgante, beneficiario, apendice):
    d = pd.DataFrame([p[:4] for p in filas(archivo)], columns=["NALADISA_96", "DESCRIPCION", "CRONOGRAMA", "MARGEN_INICIAL"])
    d["CATEGORIA"] = d.CRONOGRAMA.map(categoria)
    d["LLAMADA_1"] = ["sí" if "(1)" in c else "" for c in d.CRONOGRAMA]
    d["OTORGANTE"], d["BENEFICIARIO"], d["APENDICE"] = otorgante, beneficiario, apendice
    return d


def tratamientos():
    """Apéndices VII y VIII: la primera fila de cada código es el título; cada una de las siguientes, un tratamiento."""
    out = []
    for ap, (archivo, otorga, recibe) in DESGLOSES.items():
        titulo, anterior = "", ""
        for cod, desc, margen, crono, obs in (p[:5] for p in filas(archivo)):
            if not crono and not margen:
                titulo, anterior = desc, cod
                continue
            assert cod == anterior and clave(crono), (ap, cod, desc, crono)
            out.append([cod, titulo, desc, otorga, recibe, crono, categoria(crono), margen, obs, ap, "sí", "sí", ""])
    d = pd.DataFrame(out, columns=["NALADISA_96", "DESCRIPCION_GENERAL", "DESCRIPCION_ESPECIFICA", "OTORGANTE", "BENEFICIARIO",
                                   "CRONOGRAMA", "CATEGORIA", "MARGEN_INICIAL", "OBSERVACIONES", "APENDICE",
                                   "EN_LISTA_ORIGINAL", "EN_LISTA_ACTUALIZADA", "PROTOCOLO"])
    m = (d.APENDICE == "VIII") & (d.NALADISA_96 == "10059090")
    d.loc[m, ["EN_LISTA_ACTUALIZADA", "PROTOCOLO"]] = ["no", f"Eliminado del Apéndice VIII: {P4}, artículo 3"]
    m = (d.OTORGANTE == "Paraguay") & d.NALADISA_96.isin(P4_ART5)
    d.loc[m, "PROTOCOLO"] = f"Paraguay otorga 100%: {P4}, artículo 5"
    base = ["10059020", "En grano"]
    fin = ["Perú", "Paraguay", "D6", OTROS]
    nuevos = [base + ["Maíz amarillo duro"] + fin + ["95", "Cupo anual 60.000 toneladas"],
              base + ["Los demás"] + fin + ["", ""]]
    n = pd.DataFrame([x + ["VIII", "no", "sí", f"Incorporado: {P4}, artículo 4"] for x in nuevos], columns=d.columns)
    d = pd.concat([d, n], ignore_index=True)
    cupo = d.OBSERVACIONES.str.extract(r"(?i)cupo\s+anual\s+(?:de\s+)?([\d.]+)\s+toneladas")[0].fillna("")
    d.insert(9, "CUPO_ANUAL_TONELADAS", cupo.str.replace(".", "", regex=False))
    d.insert(10, "CONDICIONES", [AGRO if re.search(r"(?i)r[eé]gimen agropecuario", o) else nota_textil(c, p, x) if textil(c) else ""
                                 for o, c, p, x in zip(d.OBSERVACIONES, d.NALADISA_96, d.OTORGANTE, d.DESCRIPCION_ESPECIFICA)])
    return d.sort_values(["APENDICE", "NALADISA_96"], kind="stable")


def actualizar(d, origen, varios):
    """Aplica el Protocolo 4 y clasifica el tratamiento de cada código."""
    d = d.copy()
    d["CRONOGRAMA_ORIGINAL"], d["PROTOCOLO"] = d.CRONOGRAMA, ""
    otorga = d.OTORGANTE.iloc[0]
    if otorga == "Perú":
        for cod, nuevo in (("10059020", "Ver Apéndice VIII"), ("10059090", "D6")):
            d.loc[d.NALADISA_96 == cod, ["CRONOGRAMA", "PROTOCOLO"]] = [nuevo, f"{P4}, artículo 2"]
    else:
        d.loc[d.NALADISA_96.isin(P4_ART5), "PROTOCOLO"] = f"100% de preferencia: {P4}, artículo 5"
    d["CATEGORIA"] = d.CRONOGRAMA.map(categoria)
    v = varios[(varios.OTORGANTE == otorga) & (varios.EN_LISTA_ACTUALIZADA == "sí")]
    trat, desde, margen, notas = [], [], [], []
    for r in d.itertuples():
        c, sub = clave(r.CRONOGRAMA), v[v.NALADISA_96 == r.NALADISA_96]
        art5 = "artículo 5" in r.PROTOCOLO
        anio = "2007" if art5 else anio_100(c) or (max(anio_100(clave(x)) for x in sub.CRONOGRAMA) if len(sub) else "")
        nota = []
        if r.CATEGORIA in (EXCLUIDO, USADO, PENDIENTE):
            t = r.CATEGORIA
        elif textil(r.NALADISA_96) and r.NALADISA_96 not in origen:
            t, nota = SUSPENDIDO, [nota_textil(r.NALADISA_96, otorga)]
        elif r.LLAMADA_1:
            t, nota = CONDICIONADA, [AGRO]
        elif r.CATEGORIA == REMISION and not art5:
            t = VARIOS
        else:
            t = COMPLETA
        if r.CATEGORIA == REMISION:
            assert len(sub), r.NALADISA_96
            if sub.CUPO_ANUAL_TONELADAS.any():
                nota.append(CUPO)
            nota.append(f"{len(sub)} tratamientos: ver el detalle en los Apéndices VII y VIII")
        if t in (EXCLUIDO, USADO, PENDIENTE, SUSPENDIDO):
            anio = ""
        if r.MARGEN_INICIAL:
            nota.append(f"Margen inicial de {r.MARGEN_INICIAL}% (histórico)")
        trat.append(t), desde.append(anio), margen.append("100" if anio else ""), notas.append("; ".join(nota))
    d["TRATAMIENTO"], d["CIEN_DESDE"], d["MARGEN_AL_FINAL_DEL_CRONOGRAMA"], d["NOTA"] = trat, desde, margen, notas
    return d


def comparar_aladi(act):
    """Agrega la preferencia que registra la ALADI y si coincide con lo que sale del texto del Acuerdo."""
    a = pd.read_csv(ALADI, dtype=str, encoding="utf-8-sig").fillna("")
    for pais, d in act.items():
        g = a[a.OTORGANTE == pais].groupby("NALADISA_96")
        pct, obs = g.PREFERENCIA_PCT.agg(list), g.OBSERVACION.agg(list)
        filas = []
        for r in d.itertuples():
            p, o = pct[r.NALADISA_96], obs[r.NALADISA_96]
            if len(p) > 1:
                valor = "; ".join(f"{x}% " + (y[0].lower() + y[1:] if y else "(sin detalle)") for x, y in zip(p, o))
                filas.append([valor, "", "la ALADI registra preferencia" if r.TRATAMIENTO == SUSPENDIDO else "no"])
                continue
            sin = r.TRATAMIENTO in (EXCLUIDO, USADO, SUSPENDIDO)
            igual = p[0] == ("0" if sin else "100")
            c = "sí" if igual else "la ALADI registra preferencia" if r.TRATAMIENTO == SUSPENDIDO else "no"
            filas.append(["sin preferencia" if p[0] == "0" else f"{p[0]}%", o[0], c])
        d[["ALADI_PREFERENCIA", "ALADI_OBSERVACION", "ALADI_COINCIDE"]] = filas


def comparar_sunat(d):
    """Agrega a lo que da Perú la preferencia vigente en la tabla de la SUNAT. Sin fila no quiere decir sin preferencia."""
    s = pd.read_csv(TABLAS / "sunat_preferencias_para_paraguay.csv", dtype=str, encoding="utf-8-sig").fillna("")
    assert set(s.NALADISA_96) <= set(d.NALADISA_96) and set(s.PREFERENCIA_PCT) == {"100"}
    tasa = {c: sorted({float(x) for v in g for x in v.split(" | ") if x}) for c, g in s.groupby("NALADISA_96").ARANCEL_GENERAL_PCT}
    d["SUNAT_PREFERENCIA"] = ["100%" if c in tasa else "sin fila vigente en la tabla" for c in d.NALADISA_96]
    d["SUNAT_ARANCEL_GENERAL"] = [" y ".join(f"{x:g}%" for x in tasa.get(c, [])).replace(".", ",") for c in d.NALADISA_96]
    falta = {}  # subpartidas nacionales de cada código que no tienen arancel general en NANDTASA
    for c, g in s.groupby("NALADISA_96"):
        n = sorted(set(g.SUBPARTIDA_NACIONAL) - set(g.loc[g.ARANCEL_GENERAL_PCT != "", "SUBPARTIDA_NACIONAL"]))
        if n:
            falta[c] = ("cobertura parcial" if tasa[c] else "sin dato") + ": falta el arancel de " + ", ".join(n)
    d["SUNAT_COBERTURA_ARANCEL"] = [falta.get(c, "completa" if c in tasa else "") for c in d.NALADISA_96]
    d["SUNAT_COINCIDE"] = ["" if c not in tasa else "no" if t in (SUSPENDIDO, EXCLUIDO, USADO) else "sí" for c, t in zip(d.NALADISA_96, d.TRATAMIENTO)]


def guardar(d, nombre):
    ruta = TABLAS / f"{nombre}.csv"
    d.to_csv(ruta, index=False, encoding="utf-8-sig", lineterminator="\n")
    csv_a_excel.convertir(ruta)
    print(f"{nombre}: {len(d)} filas")


def main():
    req = requisitos()
    origen = set(req.NALADISA_96)
    guardar(req, "requisitos_origen_paraguay_peru")
    varios = tratamientos()
    guardar(varios, "tratamientos_apendices_VII_VIII")
    act = {}
    for nombre, args in LISTAS.items():
        d = lista(*args)
        assert len(d) == d.NALADISA_96.nunique() == 6524, nombre
        ap = "VII" if args[1] == "Paraguay" else "VIII"
        remite = set(d.loc[d.CATEGORIA == REMISION, "NALADISA_96"])
        assert remite == set(varios[(varios.APENDICE == ap) & (varios.EN_LISTA_ORIGINAL == "sí")].NALADISA_96), ap
        guardar(d, nombre)
        act[args[1]] = actualizar(d, origen, varios)
    campos = ["CRONOGRAMA", "MARGEN_INICIAL", "CATEGORIA", "TRATAMIENTO", "CIEN_DESDE", "MARGEN_AL_FINAL_DEL_CRONOGRAMA",
              "PROTOCOLO", "NOTA", "CRONOGRAMA_ORIGINAL", "ALADI_PREFERENCIA", "ALADI_OBSERVACION", "ALADI_COINCIDE"]
    comparar_aladi(act)
    comparar_sunat(act["Perú"])
    lados = []
    for pais, pre in (("Perú", "PERU"), ("Paraguay", "PARAGUAY")):
        x = act[pais].set_index("NALADISA_96")
        lados.append(x[campos + [c for c in x if c.startswith("SUNAT_")]].rename(columns=lambda c: f"{pre}_{c}"))
    base = act["Perú"].set_index("NALADISA_96")[["DESCRIPCION"]]
    d = base.join(lados).reset_index()
    d["TEXTIL"] = ["" if not textil(c) else "con requisito de origen" if c in origen else "sin requisito de origen" for c in d.NALADISA_96]
    guardar(d, "preferencias_paraguay_peru")
    p4 = pd.concat([x[x.PROTOCOLO != ""] for x in act.values()])
    guardar(p4[["NALADISA_96", "DESCRIPCION", "OTORGANTE", "BENEFICIARIO", "CRONOGRAMA_ORIGINAL", "CRONOGRAMA", "PROTOCOLO"]]
            .rename(columns={"CRONOGRAMA": "CRONOGRAMA_ACTUALIZADO"}), "protocolo_4_paraguay_peru")
    for pre in ("PERU", "PARAGUAY"):
        print(pre, d[f"{pre}_TRATAMIENTO"].value_counts().to_dict(), "| ALADI:", d[f"{pre}_ALADI_COINCIDE"].value_counts().to_dict())


if __name__ == "__main__":
    main()

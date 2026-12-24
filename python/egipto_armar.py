"""Arma docs/egipto: Tratado de Libre Comercio MERCOSUR–Egipto, texto en español de la Ley N° 5.563/2016 (Paraguay),
publicada en la Gaceta Oficial del 3/6/2016 (39 páginas escaneadas, leídas con OCR: tesseract -l spa, un .txt por página),
y las listas de desgravación (Anexos I.1 y I.2) de los anexos oficiales en inglés de la Decisión CMC N° 26/10.
Uso: python python/egipto_armar.py"""
import json
import re
import sys
from pathlib import Path

from egipto_revision import revisar
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ace35_armar import limpiar  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DATOS = Path(__file__).resolve().parent / "datos"
OCR = DATOS / "egipto_ley5563_ocr"
XLS = DATOS / "egipto_dec26_10"
PDF = "Ley N° 5.563/2016, Gaceta Oficial del 3/6/2016, 39 páginas"
OCR_ANX = DATOS / "egipto_anexos_ocr"
PDF_ANX = "MRE Paraguay, Anexos II.1 a II.4 y IV.1 a IV.2 en español (74 páginas escaneadas)"
# id, título, página inicial, página final (del PDF de 74 páginas del MRE)
ANEXOS = [
    ("anexo_2_1", "Anexo II.1 – Certificado de origen MERCOSUR–Egipto e instrucciones", 1, 4),
    ("anexo_2_2", "Anexo II.2 – Declaración del exportador", 5, 5),
    ("anexo_2_3", "Anexo II.3 – Nota explicativa del Artículo 21 (Capítulo II)", 6, 6),
    ("anexo_2_4", "Anexo II.4 – Requisitos específicos de origen", 7, 65),
    ("anexo_4_1", "Anexo IV.1 – Código de conducta para los árbitros del Tribunal Arbitral", 66, 68),
    ("anexo_4_2", "Anexo IV.2 – Reglas de procedimiento del Tribunal Arbitral", 69, 74),
]


def pagina_anexo(n):
    """Una página del PDF de anexos: quita el sello y el logo del MERCOSUR de arriba y las líneas sin palabras."""
    lineas = (OCR_ANX / f"p-{n:02d}.pgm.txt").read_text(encoding="utf-8").splitlines()
    anexo = [i for i, l in enumerate(lineas[:20]) if re.match(r"\s*ANEXO", l)]
    logo = [i for i, l in enumerate(lineas[:20]) if re.search(r"MERCOSU[LR]", l) and "EGIPTO" not in l.upper()]
    if anexo:               # todo lo que está antes del título del anexo (o del logo) es el sello
        lineas = lineas[anexo[0]:]
    elif logo:
        lineas = lineas[logo[0] + 1:]
    elif n == 69:           # el logo de esta página no se leyó: el texto empieza en el título
        lineas = lineas[next(i for i, l in enumerate(lineas) if "ANEXO" in l or "REGLAS" in l):]
    out = [l for l in lineas if not l.strip() or any(c.isalpha() for c in l) or re.search(r"\d{4}\.\d{2}", l)]
    t = "\n".join(out)
    t = re.sub(r"ANEXO [lI1][lI1]\. ?(\d)", r"ANEXO II.\1", t)
    return re.sub(r"ANEXO [lI1]V\. ?(\d)", r"ANEXO IV.\1", t)

# id, título, grupo, (página, marca de inicio), (página, marca de fin o None = hasta el final)
DOCS = [
    ("ley_5563", "Ley N° 5.563/2016, que aprueba el Tratado (encabezado)", "Ley paraguaya", (1, "PODER LEGISLATIVO\nLEY"), (1, "“TRATADO DE LIBRE")),
    ("preambulo_cap_1", "Índice, preámbulo y Capítulo I – Disposiciones generales (comercio de bienes, inversión y servicios, instituciones)", "Tratado", (1, "“TRATADO DE LIBRE"), (10, "CAPÍTULO II")),
    ("cap_2", "Capítulo II – Definición del concepto de «productos originarios» (régimen de origen)", "Tratado", (10, "CAPÍTULO II"), (25, "CAPÍTULO Ill")),
    ("cap_3", "Capítulo III – Salvaguardias preferenciales", "Tratado", (25, "CAPÍTULO Ill"), (30, "CAPÍTULO IV\n")),
    ("cap_4", "Capítulo IV – Solución de controversias", "Tratado", (30, "CAPÍTULO IV\n"), (38, "CAPÍTULO V\n")),
    ("cap_5", "Capítulo V – Disposiciones finales", "Tratado", (38, "CAPÍTULO V\n"), (39, None)),
]
BASURA = re.compile(r"gaceta oficial|registro oficial|sesquicenten|epop?eya|poder legislativo|^\W*ley n\W*\s*5563|p[áa]g\.?\s*n", re.I)


def pagina(n, cabecera=True):
    lineas = (OCR / f"p-{n:02d}.pgm.txt").read_text(encoding="utf-8").splitlines()
    out = []
    for i, l in enumerate(lineas):
        if cabecera and i < 10 and (BASURA.search(l) or not re.search(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{4,}", l)):
            continue            # sello y encabezado de cada página
        out.append(re.sub(r"^[|¡!/\\_\] ]+|[|¡!/\\_\[ ]+$", "", l))
    return "\n".join(out)


BUENA = re.compile(r"^(Y|Fax.*|http.*|Art[íi]culo.*|SECCI.*|\(?[a-z]{1,4}\).*)$|[A-Za-zÁÉÍÓÚáéíóúñÑ]{4,}[.;:,\"]?$|\b[A-ZÁÉÍÓÚÑ]{3,}:?\b")
ARREGLOS = [("CAPÍTULO Ill", "CAPÍTULO III"), ("/JUru fuay", "Uruguay"), ("Anexo 14 de este", "Anexo II.4 de este"),
            ("www. goeic.gov.eq", "www.goeic.gov.eg")]


def depurar(t):
    """Quita restos de sellos y firmas: líneas cortas sin ninguna palabra reconocible."""
    out = [l for l in t.splitlines() if len(l.strip()) > 12 or not l.strip() or BUENA.search(l.strip())]
    t = "\n".join(out)
    for a, b in ARREGLOS:
        t = t.replace(a, b)
    # números de anexo leídos como cifras: «Anexo 11.4» = II.4, «Anexo 1.1» o «l.2» = I.1/I.2, «1V.1» = IV.1
    t = re.sub(r"\b(ANEXOS?|Anexos?) 11\.(\d)", r"\1 II.\2", t)
    t = re.sub(r"\b(ANEXOS?|Anexos?) [1l]\.(\d)", r"\1 I.\2", t)
    t = re.sub(r"\b(ANEXO|Anexo) 1V\. ?(\d)|\b(ANEXO|Anexo) IV\. (\d)", lambda m: f"{m.group(1) or m.group(3)} IV.{m.group(2) or m.group(4)}", t)
    return t


def tramo(ini, fin):
    (p0, m0), (p1, m1) = ini, fin
    partes = []
    for n in range(p0, p1 + 1):
        t = pagina(n, cabecera=not (n == 1))
        if n == p0:
            t = t[t.index(m0):] if m0 in t else t
        if n == p1 and m1:
            t = t[:t.index(m1)]
        partes.append(t)
    return "\n".join(partes), p1 - p0 + 1


def lista_mercosur():
    """Anexo I.1: lo que el MERCOSUR otorga a Egipto (NCM 2010). Categoría para Paraguay = la bilateral si la hay."""
    a = pd.read_excel(XLS / "Dec_CMC_26_2010_Annex_I_1_oficial.xls", header=None, dtype=str).iloc[3:, :7]
    a.columns = ["NCM", "DESCRIPTION", "MERCOSUR", "ARGENTINA", "BRASIL", "PARAGUAY", "URUGUAY"]
    a = a[a["NCM"].notna()].apply(lambda s: s.str.strip())
    a["CATEGORIA_PARAGUAY"] = a["PARAGUAY"].fillna(a["MERCOSUR"])
    return a.rename(columns={"MERCOSUR": "CATEGORIA_MERCOSUR", "ARGENTINA": "CATEGORIA_ARGENTINA", "BRASIL": "CATEGORIA_BRASIL",
                             "PARAGUAY": "CATEGORIA_BILATERAL_PARAGUAY", "URUGUAY": "CATEGORIA_URUGUAY"})


def lista_egipto():
    """Anexo I.2: lo que Egipto otorga al MERCOSUR (SA). Para Paraguay vale, en este orden: trato especial y diferenciado,
    columna «Paraguay», categoría común del MERCOSUR."""
    e = pd.read_excel(XLS / "Dec_CMC_26_2010_Annex_I_2_oficial.xls", sheet_name=0, header=None, dtype=str).iloc[2:]
    e.columns = ["HS_CODE", "DESCRIPTION", "MERCOSUR", "ARGENTINA", "BRAZIL", "BRAZIL_AND_URUGUAY", "PARAGUAY", "URUGUAY", "SDT_PARAGUAY"]
    e = e[e["DESCRIPTION"].notna()].apply(lambda s: s.str.strip())
    e["CATEGORIA_PARAGUAY"] = e["SDT_PARAGUAY"].fillna(e["PARAGUAY"]).fillna(e["MERCOSUR"])
    return e.rename(columns={"MERCOSUR": "CATEGORIA_MERCOSUR", "ARGENTINA": "CATEGORIA_ARGENTINA", "BRAZIL": "CATEGORIA_BRASIL",
                             "BRAZIL_AND_URUGUAY": "CATEGORIA_BRASIL_Y_URUGUAY", "PARAGUAY": "CATEGORIA_PARAGUAY_COLUMNA",
                             "URUGUAY": "CATEGORIA_URUGUAY", "SDT_PARAGUAY": "TRATO_ESPECIAL_PARAGUAY"})


def main():
    sal = RAIZ / "docs" / "egipto"
    (sal / "textos").mkdir(parents=True, exist_ok=True)
    (sal / "tablas").mkdir(exist_ok=True)
    filas, textos = [], []
    for id_, tit, grupo, ini, fin in DOCS:
        bruto, npag = tramo(ini, fin)
        if id_ == "ley_5563":
            bruto = (bruto.strip() + "\n\n[...texto del Tratado...]\n\nSanción: Cámara de Senadores, 10/12/2015; Cámara de Diputados, 16/12/2015. "
                     "Promulgación: Asunción, 26 de mayo de 2016 («Téngase por Ley de la República, publíquese e insértese en el Registro Oficial»). "
                     "Publicada en la Gaceta Oficial N° 106, Registro Oficial, del 3/6/2016 (pág. 712 del ejemplar completo).")
        t = limpiar(depurar(bruto), False)
        (sal / "textos" / f"{id_}.txt").write_text(t, encoding="utf-8")
        ref = f"{PDF}, págs. {ini[0]}–{fin[0]}" if ini[0] != fin[0] else f"{PDF}, pág. {ini[0]}"
        filas.append(dict(ID=id_, TITULO=tit, SINTESIS="", GRUPO=grupo, FECHA="", ARCHIVO_ALADI=ref, PAGINAS=npag, LECTURA="OCR", LISTA="", ENLACE=""))
        textos.append(dict(id=id_, titulo=tit, sintesis="", grupo=grupo, fecha="", paginas=npag, lectura="OCR", tabla=False, texto=t))
    for id_, tit, p0, p1 in ANEXOS:
        t = limpiar("\n".join(pagina_anexo(n) for n in range(p0, p1 + 1)), False)
        (sal / "textos" / f"{id_}.txt").write_text(t, encoding="utf-8")
        ref = f"{PDF_ANX}, págs. {p0}–{p1}" if p0 != p1 else f"{PDF_ANX}, pág. {p0}"
        filas.append(dict(ID=id_, TITULO=tit, SINTESIS="", GRUPO="Anexos", FECHA="", ARCHIVO_ALADI=ref, PAGINAS=p1 - p0 + 1, LECTURA="OCR", LISTA="", ENLACE=""))
        textos.append(dict(id=id_, titulo=tit, sintesis="", grupo="Anexos", fecha="", paginas=p1 - p0 + 1, lectura="OCR", tabla=False, texto=t))
    m, e = lista_mercosur(), lista_egipto()
    m.to_csv(sal / "tablas" / "anexo_1_1_mercosur_otorga_a_egipto.csv", index=False, encoding="utf-8-sig")
    e.to_csv(sal / "tablas" / "anexo_1_2_egipto_otorga_al_mercosur.csv", index=False, encoding="utf-8-sig")
    for id_, tit, n, arch in [("anexo_1_1", "Anexo I.1 – Bienes originarios de Egipto importados por el MERCOSUR (lista en inglés, tabla en Excel)", len(m), "anexo_1_1_mercosur_otorga_a_egipto"),
                              ("anexo_1_2", "Anexo I.2 – Bienes originarios del MERCOSUR importados por Egipto (lista en inglés, tabla en Excel)", len(e), "anexo_1_2_egipto_otorga_al_mercosur")]:
        filas.append(dict(ID=id_, TITULO=tit, SINTESIS="", GRUPO="Listas de desgravación", FECHA="",
                          ARCHIVO_ALADI="Decisión CMC N° 26/10, anexo oficial en inglés", PAGINAS="", LECTURA=f"tabla ({n} filas)", LISTA="sí",
                          ENLACE=f"tablas/{arch}.xlsx"))
    pd.DataFrame(filas).to_csv(sal / "catalogo.csv", index=False, encoding="utf-8-sig")
    (sal / "textos.json").write_text(json.dumps(textos, ensure_ascii=False), encoding="utf-8")
    (sal / "indice.json").write_text(json.dumps([{k: v for k, v in t.items() if k != "texto"} for t in textos],
                                                ensure_ascii=False), encoding="utf-8")
    print("egipto:", len(filas), "documentos;", len(m), "filas I.1;", len(e), "filas I.2")
    print("Paraguay en I.1:", m["CATEGORIA_PARAGUAY"].value_counts().to_dict())
    print("Paraguay en I.2:", e["CATEGORIA_PARAGUAY"].value_counts().to_dict())

    revisar()   # textos cotejados, descripciones en español y buscador


if __name__ == "__main__":
    main()

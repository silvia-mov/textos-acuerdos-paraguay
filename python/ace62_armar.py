"""Arma docs/ace62 (MERCOSUR–Cuba): textos, catálogo, tablas de preferencias y buscador de productos.

Uso: python3 python/ace62_armar.py <carpeta>
<carpeta> tiene los PDF de la ALADI (ACE_062.pdf y ACE_062_Anexo_*.pdf, los nombres de ENLACES). Los PDF traen el texto,
no hizo falta OCR. Las actas de rectificación (fichas de la ALADI) y el decreto están en python/datos/ace62/.
Las tablas se leen con las líneas de los cuadros (pdfplumber); un producto partido entre dos páginas se vuelve a unir.
"""
import json
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import pandas as pd
import pdfplumber

from ace35_armar import limpiar
from csv_a_excel import convertir

RAIZ = Path(__file__).resolve().parent.parent
SAL, DAT = RAIZ / "docs" / "ace62", RAIZ / "python" / "datos" / "ace62"
WEB = "https://www2.aladi.org/biblioteca/publicaciones/aladi/acuerdos/ace/es/ace62/web/"
FICHA = "https://www2.aladi.org/nsfaladi/textacdos.nsf/4d5c18e55622e1040325749000756112/"
ACUERDO = FICHA + "f85abd0d9bde5004032578af005a1727?OpenDocument"
BILATERAL = "Argentina–Cuba: 02/07/2007; Brasil–Cuba: 02/07/2007; Uruguay–Cuba: 03/09/2008; Paraguay–Cuba: 24/02/2009"
PAISES = ("ARGENTINA", "BRASIL", "PARAGUAY", "URUGUAY")
AVISO_LISTA = "Es una lista de productos: para buscar o filtrar, conviene usar la tabla en CSV o Excel."
DOCS = [  # id, título, síntesis, grupo, archivo, lista
    ("acuerdo", "Texto del Acuerdo de Complementación Económica N° 62", "34 artículos en 19 capítulos.", "Acuerdo", "ACE_062.pdf", ""),
    ("anexo_i", "Anexo I: preferencias que el MERCOSUR otorga a Cuba", "", "Anexos", "ACE_062_Anexo_I.pdf", "sí"),
    ("anexo_ii", "Anexo II: preferencias que Cuba otorga al MERCOSUR", "", "Anexos", "ACE_062_Anexo_II.pdf", "sí"),
    ("anexo_iii", "Anexo III: Programa de Liberación Comercial", "Los cronogramas 1 a 10: qué porcentaje de preferencia corresponde a cada año.", "Anexos", "ACE_062_Anexo_III.pdf", ""),
    ("anexo_iv", "Anexo IV: Régimen de origen y procedimientos aduaneros", "", "Anexos", "ACE_062_Anexo_IV.pdf", ""),
    ("anexo_iv_certificado", "Anexo IV: formulario del certificado de origen", "", "Anexos", "ACE_062_Anexo_IV_CO.pdf", ""),
    ("anexo_v", "Anexo V: Régimen de salvaguardias preferenciales", "", "Anexos", "ACE_062_Anexo_V.pdf", ""),
    ("anexo_vi", "Anexo VI: Normas, reglamentos técnicos y evaluación de la conformidad", "", "Anexos", "ACE_062_Anexo_VI.pdf", ""),
    ("anexo_vii", "Anexo VII: Medidas sanitarias y fitosanitarias", "", "Anexos", "ACE_062_Anexo_VII.pdf", ""),
    ("anexo_viii", "Anexo VIII: Régimen de solución de controversias", "", "Anexos", "ACE_062_Anexo_VIII.pdf", "")]
HOJAS = "El original adjunta en PDF escaneado las páginas del Acuerdo ya corregidas; no se pasaron a texto."
ACTAS = [  # n, fecha, síntesis, ficha, pdf, aviso
    (1, "20/03/2007", "Corrige el Anexo I: fija en USD 200.000 anuales el cupo que da Argentina para juguetes (9503.10.00 y otros cuatro ítems).",
     "669b8d45840ea656032574b300513ed7", "", "El Anexo I que publica la ALADI conserva, en el ítem 9503.10.00, el texto anterior a esta corrección; la tabla en CSV y Excel lo avisa en la columna ACLARACION. Es una observación de Argentina: no cambia lo que da Paraguay."),
    (2, "12/06/2007", "Corrige la versión en portugués del Acuerdo.", "45469063ff2f89e1032578af005a6058", "ACE%2062-ACR-2-esp.pdf", HOJAS),
    (3, "06/07/2007", "Corrige la versión en español: Anexos VII y VIII.", "55164eefe3a7b1fd032578af005aa877", "ACE%2062-ACR-3-esp.pdf", HOJAS),
    (4, "30/10/2007", "Corrige la versión en portugués: Anexo IV, artículo 4 (cómo se identifica el requisito en el certificado de origen).", "6595f77d653f36b6032578af005afd8d", "", ""),
    (5, "30/10/2007", "Corrige la versión en español: Anexo IV, artículo 4 (cómo se identifica el requisito en el certificado de origen).", "571b3d5f0f85ae14032578af005b20a1", "", "")]
DECRETO = "https://decretos.presidencia.gov.py/api/norma/download/69a97d3ba5fa691145b7dbc3"
CUPO = ("95031000", "95034100", "95034900", "95035000", "95036000")
ACLARA_CUPO = ("Acta de Rectificación N° 1 (20/03/2007): Argentina da un solo cupo de USD 200.000 anuales para los ítems 9503.10.00, 9503.41.00, 9503.49.00, 9503.50.00 y 9503.60.00 "
               "en conjunto. No es un monto para cada producto ni un cupo de Paraguay.")


def texto(pdf):
    t = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    return t.replace("\uf053", "Σ").replace("\uf0b3", "≥")  # la fuente Symbol de la fórmula del Anexo IV


def une(s):
    return re.sub(r"\s+", " ", s or "").strip()


def igual(a, b):
    """Si dos descripciones dicen lo mismo, sin contar comillas, puntuación, espacios, tildes ni mayúsculas."""
    f = lambda s: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", s.lower()))
    return f(a) == f(b)


def filas(pdf, columnas):
    """Filas de los cuadros de un anexo: código, descripción y las demás columnas, con los cortes de página unidos."""
    sal = []
    with pdfplumber.open(pdf) as d:
        for n, p in enumerate(d.pages, 1):
            for t in p.extract_tables():
                h = next((i for i, r in enumerate(t) if any("naladisa" in (c or "").lower() for c in r)), None)
                if h is None:
                    assert {r[0] for r in t} <= {r[0] for r in sal}, (n, t)   # restos de un cuadro ya leído
                    continue
                ini = sorted({i for i, c in enumerate(t[h]) if c} | {i for i, c in enumerate(t[h - 1]) if c and "bserv" in c})
                assert len(ini) == columnas, (n, ini)
                for r in t[h + 1:]:
                    v = [une(" ".join(dict.fromkeys(c for c in r[a:b] if c))) for a, b in zip(ini, ini[1:] + [len(r)])]
                    if v[0]:
                        sal.append(v)
                    else:
                        sal[-1] = [une(f"{a} {b}") for a, b in zip(sal[-1], v)]
            p.close()
    assert all(re.fullmatch(r"\d{8}", r[0]) for r in sal) and len({r[0] for r in sal}) == len(sal)
    return sal


def cronogramas(t):
    sal = {}
    for m in re.finditer(r"^\s*(\d+\.[A-M])\s+([\d ]+?)\s*$", t, re.M):
        v = [int(x) for x in m[2].split()]
        sal[m[1]] = v + [v[-1]] * (6 - len(v))
    return sal


def final(c, cr):
    """Preferencia final (en %) de una celda del Anexo I o II; vacío si el texto no permite saberla."""
    if c == "E":
        return "0"
    if re.fullmatch(r"\d+%", c) or c.isdigit() and int(c) > 10:
        return c.rstrip("%")
    v = {cr[x][-1] for x in c.split("/")} if all(x in cr for x in c.split("/")) else set()
    return str(v.pop()) if len(v) == 1 else ""


def tablas(origen):
    cr = cronogramas(texto(origen / "ACE_062_Anexo_III.pdf"))
    assert len(cr) == 70
    cod = lambda c: re.sub(r"\s*\.[\s.]*", ".", c)
    guarda = lambda f, n: (f.to_csv(SAL / "tablas" / f"{n}.csv", index=False, encoding="utf-8-sig"), convertir(SAL / "tablas" / f"{n}.csv"))
    guarda(pd.DataFrame([[k, *v] for k, v in cr.items()], columns=["CRONOGRAMA", "HASTA_31_12_2006", "DESDE_01_01_2007", "DESDE_01_01_2008",
                        "DESDE_01_01_2009", "DESDE_01_01_2010", "DESDE_01_01_2011"]), "cronogramas_anexo_iii")
    uno, dos = [], []
    for r in filas(origen / "ACE_062_Anexo_I.pdf", 9):
        f = {"NALADISA_2002": r[0], "DESCRIPCION": r[1], "REFERENCIA_NCM_2002": r[2]}
        for i, p in enumerate(PAISES):
            f[f"{p}_CRONOGRAMA"] = cod(r[3 + i])
            f[f"{p}_PREFERENCIA_FINAL"] = final(cod(r[3 + i]), cr)
        uno.append(f | {"OBSERVACIONES_MERCOSUR": r[7], "CUPOS_Y_OBSERVACIONES_BILATERALES": r[8], "ACLARACION": ACLARA_CUPO if r[0] in CUPO else ""})
    for r in filas(origen / "ACE_062_Anexo_II.pdf", 11):
        f = {"NALADISA_2002": r[0], "DESCRIPCION": r[1], "REFERENCIA_ARANCEL_CUBA": r[2]}
        for i, p in enumerate(PAISES):
            f[f"{p}_CRONOGRAMA"] = cod(r[3 + 2 * i])
            f[f"{p}_PREFERENCIA_FINAL"] = final(cod(r[3 + 2 * i]), cr)
            f[f"{p}_OBSERVACIONES"] = r[4 + 2 * i]
        dos.append(f)
    uno, dos = pd.DataFrame(uno), pd.DataFrame(dos)
    assert (uno.CUPOS_Y_OBSERVACIONES_BILATERALES.str.contains("9503.10.00", regex=False) == (uno.ACLARACION != "")).all()
    guarda(uno, "anexo_i_mercosur_otorga_a_cuba")
    guarda(dos, "anexo_ii_cuba_otorga_al_mercosur")
    a, b = uno.set_index("NALADISA_2002"), dos.set_index("NALADISA_2002")
    sal, web = [], []
    for c in sorted(set(a.index) | set(b.index)):
        x, y = a.loc[c] if c in a.index else None, b.loc[c] if c in b.index else None
        bil = "" if x is None or not x.CUPOS_Y_OBSERVACIONES_BILATERALES.startswith("Paraguay") else x.CUPOS_Y_OBSERVACIONES_BILATERALES
        nada = "No está en la lista"
        dc, dp = "" if y is None else y.DESCRIPCION, "" if x is None else x.DESCRIPCION
        distintas = dc and dp and not igual(dc, dp)
        assert "//" not in dc + dp
        web.append(f"{dc} // {dp}" if distintas else dc or dp)   # la página pone de qué lista es cada una
        sal.append({"NALADISA_2002": c, "DESCRIPCION": f"Lista de Cuba: {dc} // Lista de Paraguay: {dp}" if distintas else dc or dp,
                    "CUBA_A_PARAGUAY_CRONOGRAMA": nada if y is None else y.PARAGUAY_CRONOGRAMA,
                    "CUBA_A_PARAGUAY_PREFERENCIA_FINAL": "" if y is None else y.PARAGUAY_PREFERENCIA_FINAL,
                    "CUBA_A_PARAGUAY_OBSERVACIONES": "" if y is None else y.PARAGUAY_OBSERVACIONES,
                    "PARAGUAY_A_CUBA_CRONOGRAMA": nada if x is None else x.PARAGUAY_CRONOGRAMA,
                    "PARAGUAY_A_CUBA_PREFERENCIA_FINAL": "" if x is None else x.PARAGUAY_PREFERENCIA_FINAL,
                    "PARAGUAY_A_CUBA_OBSERVACIONES": "" if x is None else une(f"{x.OBSERVACIONES_MERCOSUR} {bil}"),
                    "DESCRIPCION_LISTA_DE_CUBA": dc, "DESCRIPCION_LISTA_DE_PARAGUAY": dp})
    s = pd.DataFrame(sal)
    guarda(s, "preferencias_paraguay_cuba")
    (SAL / "preferencias.json").write_text(json.dumps(s.iloc[:, :8].assign(DESCRIPCION=web).replace(nada, "").values.tolist(), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for n, d, p in (("Cuba a Paraguay", dos, "PARAGUAY"), ("Paraguay a Cuba", uno, "PARAGUAY")):
        print(n, len(d), Counter(d[f"{p}_PREFERENCIA_FINAL"]).most_common())


def main(origen):
    (SAL / "textos").mkdir(parents=True, exist_ok=True)
    (SAL / "tablas").mkdir(exist_ok=True)
    cat, tx = [], []

    def agrega(id_, titulo, sint, grupo, t, **k):
        f = dict(ID=id_, TITULO=titulo, SINTESIS=sint, GRUPO=grupo, FECHA_FIRMA="", FECHA_DEPOSITO="", FECHA_ENCABEZADO="", VIGENCIA_PARAGUAY="",
                 VIGENCIA="", ARCHIVO_ALADI="", ENLACE_ORIGINAL="", ENLACE_FICHA="", PAGINAS="", LECTURA="texto del PDF", LISTA="", REVISION="", AVISO="") | k
        cat.append(f)
        (SAL / "textos" / f"{id_}.txt").write_text(t, encoding="utf-8")
        tx.append({"id": id_, "titulo": titulo, "sintesis": sint, "grupo": grupo, "fecha": f["FECHA_FIRMA"], "paginas": f["PAGINAS"],
                   "lectura": f["LECTURA"], "tabla": bool(f["LISTA"]), "texto": t})

    for id_, titulo, sint, grupo, archivo, lista in DOCS:
        t = texto(origen / archivo)
        tapa = dict(FECHA_FIRMA="21/07/2006", FECHA_DEPOSITO="21/07/2006", FECHA_ENCABEZADO="18/01/2007", VIGENCIA_PARAGUAY="24/02/2009",
                    VIGENCIA=BILATERAL, ENLACE_FICHA=ACUERDO) if id_ == "acuerdo" else {}
        agrega(id_, titulo, sint, grupo, limpiar(t, bool(lista)), ARCHIVO_ALADI=archivo, ENLACE_ORIGINAL=WEB + archivo,
               PAGINAS=str(t.count("\f")), LISTA=lista, REVISION="comprobado con el PDF de la ALADI", AVISO=AVISO_LISTA if lista else "", **tapa)
    for n, fecha, sint, ficha, pdf, aviso in ACTAS:
        agrega(f"acta_rectificacion_{n}", f"Acta de Rectificación N° {n}", sint, "Actas de Rectificación", (DAT / f"acta_rectificacion_{n}.txt").read_text(encoding="utf-8"),
               FECHA_FIRMA=fecha, FECHA_DEPOSITO=fecha, ARCHIVO_ALADI=pdf.replace("%20", " "), ENLACE_FICHA=FICHA + ficha + "?OpenDocument",
               ENLACE_ORIGINAL=f"{FICHA}{ficha}/$FILE/{pdf}" if pdf else "", LECTURA="texto de la página de la ALADI", REVISION="copiado de la ficha de la ALADI", AVISO=aviso)
    agrega("decreto_1570_2009", "Decreto N° 1.570/2009: dispone la vigencia del ACE 62 en Paraguay", "", "Norma de Paraguay",
           (DAT / "decreto_1570_2009.txt").read_text(encoding="utf-8"), FECHA_FIRMA="24/02/2009", ENLACE_ORIGINAL=DECRETO,
           PAGINAS="2", LECTURA="escaneado; texto comprobado", REVISION="escaneado: transcripto de la imagen de cada página y comparado con dos lecturas con OCR",
           AVISO="En el original, el número, el día y el mes están escritos a mano. La ALADI registra el mismo número y la misma fecha.")
    pd.DataFrame(cat).to_csv(SAL / "catalogo.csv", index=False, encoding="utf-8-sig")
    convertir(SAL / "catalogo.csv")
    (SAL / "textos.json").write_text(json.dumps([t for t in tx if not t["tabla"]], ensure_ascii=False), encoding="utf-8")
    (SAL / "indice.json").write_text(json.dumps([{k: v for k, v in t.items() if k != "texto"} for t in tx], ensure_ascii=False), encoding="utf-8")
    print(len(cat), "documentos")
    tablas(origen)


if __name__ == "__main__":
    main(Path(sys.argv[1]))

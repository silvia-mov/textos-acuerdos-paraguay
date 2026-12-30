"""Revisión del ACE 59: aplica sobre docs/ace59 los textos revisados y los datos de python/datos/ace59/.

  textos/<id>.txt    textos revisados (planillas y páginas del SICE, OEA, comprobadas con los PDF de la ALADI) que
                     reemplazan la lectura con OCR. El protocolo 10 sale del PDF de la ALADI.
  revision.csv       de dónde sale cada texto y qué se comprobó (columnas LECTURA y REVISION del catálogo)
  paginas_pdf.csv    cantidad real de páginas de cada PDF de la ALADI (pdfinfo)
  fechas.csv         firma, depósito, encabezado y vigencia por pares de países, según la ficha de la ALADI (23/12/2026)
  avisos.csv         advertencias de esta página: salen en el catálogo, la búsqueda y arriba del .txt, separadas del texto

Lo llama ace59_armar.py al final; también se puede correr solo, sobre lo ya publicado:
    python python/ace59_revision.py
"""
import json
import re
from pathlib import Path

import pandas as pd

import ace59_preferencias
from csv_a_excel import convertir

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "python" / "datos" / "ace59"
SALIDA = RAIZ / "docs" / "ace59"
NUEVOS = {"protocolo_10": {
    "TITULO": "Protocolo Adicional N° 10", "GRUPO": "Protocolos adicionales",
    "ARCHIVO_ALADI": "ACE_059_010.pdf", "LISTA": "",
    "SINTESIS": "Incorpora el Acuerdo Comercial en el sector automotor entre Argentina y Ecuador, firmado en Quito el "
                "6 de agosto de 2026."}}
SINTESIS = {
    "protocolo_4": "Elimina, en las notas de los capítulos 61, 62 y 63 de las listas entre Ecuador y Paraguay (Apéndices 3.7 y 4.8), "
                   "la disposición que dice que esos productos no se desgravan.",
    "protocolo_5": "Cambia listas y notas del Programa de Liberación Comercial y requisitos de origen entre varios pares de países.",
    "protocolo_6": "Prorroga o restablece, desde el 1° de enero de 2007 hasta el 30 de setiembre de 2008, requisitos específicos de origen transitorios "
                   "(bienes de capital, automotor, textil y preformas PET) entre Argentina o Brasil y Colombia, Ecuador y Venezuela, según el sector.",
    "protocolo_9": "Prevé cambiar el nombre del Acuerdo para nombrar a Venezuela como otra Parte Contratante, separada de Colombia y Ecuador."}
ORIGINAL = "https://www2.aladi.org/biblioteca/publicaciones/aladi/acuerdos/ace/{idioma}/ace59/{archivo}"
GUIA = "https://www.gov.br/siscomex/pt-br/acordos-comerciais/mercosul-can-ace-59-brasil-equador"
FECHAS = ["FECHA_FIRMA", "FECHA_DEPOSITO", "FECHA_ENCABEZADO", "VIGENCIA_PARAGUAY", "VIGENCIA"]
COLUMNAS = ["ID", "TITULO", "SINTESIS", "GRUPO", *FECHAS, "ARCHIVO_ALADI", "ENLACE_ORIGINAL", "ENLACE_FICHA", "PAGINAS",
            "LECTURA", "LISTA", "REVISION", "AVISO"]
FIN = "[Fin de la nota. Desde aquí, el texto del documento.]\n\n"


def separar(texto):
    """Quita la nota de la página y devuelve solo el texto del documento."""
    return texto.split(FIN, 1)[1] if FIN in texto else texto


def codigos_por_lista(cat):
    """listas.json: en qué listas transcriptas está cada código, para que el buscador de textos ofrezca abrirlas."""
    out = []
    for r in cat[(cat.LISTA != "") & ~cat.LECTURA.str.startswith("no transcripta")].itertuples():
        texto = separar((SALIDA / "textos" / f"{r.ID}.txt").read_text(encoding="utf-8"))
        cod = sorted({c.replace(".", "") for c in re.findall(r"^(\d{4}(?:\.?\d\d){0,2})\t", texto, re.M)})
        out.append({"id": r.ID, "titulo": r.TITULO, "codigos": " ".join(cod)})
    todos = max((x["codigos"] for x in out), key=len)
    partidas = sorted({c[:4] for c in todos.split()})
    for x in out:            # renglones con un rango, una partida con punto o capítulos: «50.01-50.03», «52.07», «CAPÍTULO 61-63»
        texto = separar((SALIDA / "textos" / f"{x['id']}.txt").read_text(encoding="utf-8"))
        mas = {p for a, b, c, d in re.findall(r"^(\d\d)\.?(\d\d)(?: ?- ?(\d\d)\.?(\d\d))?(?: \([^\t]*)?\t", texto, re.M)
               for p in partidas if a + b <= p <= (c + d or a + b)}
        mas |= {p for a, b in re.findall(r"^CAPÍTULO (\d\d)-(\d\d)\t", texto, re.M) for p in partidas if a <= p[:2] <= b}
        x["codigos"] = " ".join(sorted(set(x["codigos"].split()) | mas))
    for x in out:
        if x["codigos"] == todos:
            x["codigos"] = "todos"
    (SALIDA / "listas.json").write_text(json.dumps([{"todos": todos}] + out, ensure_ascii=False), encoding="utf-8")


def revisar():
    cat = pd.read_csv(SALIDA / "catalogo.csv", dtype=str, encoding="utf-8-sig").fillna("")
    rev = pd.read_csv(DATOS / "revision.csv", dtype=str).fillna("").set_index("ID")
    pag = pd.read_csv(DATOS / "paginas_pdf.csv", dtype=str).set_index("ARCHIVO_ALADI").PAGINAS
    for i, f in NUEVOS.items():
        cat = pd.concat([cat[cat.ID != i], pd.DataFrame([{"ID": i, **f}])], ignore_index=True)
    cat = cat.fillna("")
    con_texto = ~cat.LECTURA.str.startswith("no transcripta")
    cat.loc[con_texto, "PAGINAS"] = cat[con_texto].apply(lambda r: pag.get(r.ARCHIVO_ALADI, r.PAGINAS), axis=1)
    cat["LECTURA"] = cat.ID.map(rev.LECTURA).fillna(cat.LECTURA)
    cat["REVISION"] = cat.ID.map(rev.REVISION).fillna("")
    cat["SINTESIS"] = cat.ID.map(SINTESIS).fillna(cat.SINTESIS)
    fechas = pd.read_csv(DATOS / "fechas.csv", dtype=str).fillna("").set_index("ID")
    for c in [*FECHAS, "ENLACE_FICHA"]:
        cat[c] = cat.ID.map(fechas[c]).fillna("")
    cat["AVISO"] = cat.ID.map(pd.read_csv(DATOS / "avisos.csv", dtype=str).set_index("ID").AVISO).fillna("")
    cat["ENLACE_ORIGINAL"] = [GUIA if r.ID == "guia_brasil_siscomex" else ORIGINAL.format(
        idioma="pt" if r.ID.endswith("_pt") else "es", archivo=r.ARCHIVO_ALADI) for r in cat.itertuples()]
    cat["N"] = cat.ID.str.extract(r"protocolo_(\d+)$")[0].astype(float).fillna(0)
    cat = cat.sort_values(["GRUPO", "N", "ID"]).drop(columns="N")[COLUMNAS]
    cat.to_csv(SALIDA / "catalogo.csv", index=False, encoding="utf-8-sig")
    convertir(SALIDA / "catalogo.csv")

    for p in sorted((DATOS / "textos").glob("*.txt")):
        (SALIDA / "textos" / p.name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
    for r in cat[~cat.LECTURA.str.startswith("no transcripta")].itertuples():
        p = SALIDA / "textos" / f"{r.ID}.txt"
        nota = f"[Nota de esta página: no forma parte del documento. {r.AVISO} Original: {r.ENLACE_ORIGINAL}]\n{FIN}" if r.AVISO else ""
        p.write_text(nota + separar(p.read_text(encoding="utf-8")), encoding="utf-8")
    codigos_por_lista(cat)
    filas = []
    for r in cat[~cat.LECTURA.str.startswith("no transcripta")].itertuples():
        filas.append({"id": r.ID, "titulo": r.TITULO, "sintesis": r.SINTESIS, "grupo": r.GRUPO, "firma": r.FECHA_FIRMA,
                      "paginas": int(r.PAGINAS), "lectura": r.LECTURA, "revision": r.REVISION, "aviso": r.AVISO, "tabla": r.LISTA != ""})
    (SALIDA / "indice.json").write_text(json.dumps(filas, ensure_ascii=False), encoding="utf-8")
    (SALIDA / "textos.json").write_text(json.dumps(
        [{**f, "texto": separar((SALIDA / "textos" / f"{f['id']}.txt").read_text(encoding="utf-8"))} for f in filas if not f["tabla"]],
        ensure_ascii=False), encoding="utf-8")
    ace59_preferencias.main()
    print("ace59:", len(cat), "documentos;", len(filas), "con texto;", (cat.LECTURA == "OCR").sum(), "con OCR")


if __name__ == "__main__":
    revisar()

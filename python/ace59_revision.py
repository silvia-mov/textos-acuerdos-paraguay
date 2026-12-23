"""Revisión del ACE 59: aplica sobre docs/ace59 los textos revisados y los datos de python/datos/ace59/.

  textos/<id>.txt    textos revisados (planillas y páginas del SICE, OEA, comprobadas con los PDF de la ALADI) que
                     reemplazan la lectura con OCR. El protocolo 10 sale del PDF de la ALADI.
  revision.csv       de dónde sale cada texto y qué se comprobó (columnas LECTURA y REVISION del catálogo)
  paginas_pdf.csv    cantidad real de páginas de cada PDF de la ALADI (pdfinfo)

Lo llama ace59_armar.py al final; también se puede correr solo, sobre lo ya publicado:
    python python/ace59_revision.py
"""
import json
from pathlib import Path

import pandas as pd

import ace59_preferencias
from csv_a_excel import convertir

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "python" / "datos" / "ace59"
SALIDA = RAIZ / "docs" / "ace59"
NUEVOS = {"protocolo_10": {
    "TITULO": "Protocolo Adicional N° 10", "GRUPO": "Protocolos adicionales", "FECHA": "2026-11-26",
    "ARCHIVO_ALADI": "ACE_059_010.pdf", "LISTA": "",
    "SINTESIS": "Incorpora el Acuerdo Comercial en el sector automotor entre Argentina y Ecuador, firmado en Quito el "
                "6 de agosto de 2026. Firmado el 24/11/2026; según la ALADI, no entró en vigor (consultado el "
                "23/12/2026). Paraguay no participa."}}
AGREGAR_SINTESIS = {"protocolo_4": "Según la ALADI, no entró en vigor (consultado el 23/12/2026)."}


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
    for i, s in AGREGAR_SINTESIS.items():
        cat.loc[cat.ID == i, "SINTESIS"] = cat.SINTESIS.map(lambda x: x if s in x else f"{x} {s}")
    cat["N"] = cat.ID.str.extract(r"protocolo_(\d+)$")[0].astype(float).fillna(0)
    cat = cat.sort_values(["GRUPO", "N", "ID"]).drop(columns="N")
    cat.to_csv(SALIDA / "catalogo.csv", index=False, encoding="utf-8-sig")
    convertir(SALIDA / "catalogo.csv")

    for p in sorted((DATOS / "textos").glob("*.txt")):
        (SALIDA / "textos" / p.name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
    filas = []
    for r in cat[~cat.LECTURA.str.startswith("no transcripta")].itertuples():
        filas.append({"id": r.ID, "titulo": r.TITULO, "sintesis": r.SINTESIS, "grupo": r.GRUPO, "fecha": r.FECHA,
                      "paginas": int(r.PAGINAS), "lectura": r.LECTURA, "revision": r.REVISION, "tabla": r.LISTA != ""})
    (SALIDA / "indice.json").write_text(json.dumps(filas, ensure_ascii=False), encoding="utf-8")
    (SALIDA / "textos.json").write_text(json.dumps(
        [{**f, "texto": (SALIDA / "textos" / f"{f['id']}.txt").read_text(encoding="utf-8")} for f in filas if not f["tabla"]],
        ensure_ascii=False), encoding="utf-8")
    ace59_preferencias.main()
    print("ace59:", len(cat), "documentos;", len(filas), "con texto;", (cat.LECTURA == "OCR").sum(), "con OCR")


if __name__ == "__main__":
    revisar()

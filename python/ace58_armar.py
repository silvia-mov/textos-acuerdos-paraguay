"""Arma docs/ace58 (catálogo, índice, buscador de textos y tablas) a partir de los textos revisados.

Los textos de docs/ace58/textos son la fuente: están revisados y este programa NO los reescribe (antes salían de un OCR).
Los datos de cada documento (fechas, vigencia, enlace al original, rectificaciones, páginas) están en
python/datos/ace58/documentos.csv.

Uso (desde la raíz del repositorio):
    python python/ace58_armar.py [<carpeta_con_los_PDF_de_la_ALADI>]
Con la carpeta de PDF, comprueba además las páginas de cada documento.
"""
import json
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

import ace58_listas
import csv_a_excel

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "docs" / "ace58"
DATOS = RAIZ / "python" / "datos" / "ace58" / "documentos.csv"
GRUPOS = ["Acuerdo", "Programa de Liberación", "Anexos", "Protocolos adicionales", "Normas nacionales de incorporación",
          "Documentos técnicos de Brasil", "Antecedentes e información"]
MAXIMO_LISTA = 60_000  # las listas más largas no van al buscador de textos: se consultan en el de productos o en su TXT


def contar_paginas(pdf):
    """Páginas que declara el PDF (contar saltos en el texto extraído suma o resta páginas en los escaneados)."""
    return int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout)[1])


N, D, C, M, O = "NALADISA_96", "DESCRIPCION", "CRONOGRAMA", "MARGEN_INICIAL", "OBSERVACION"
B96, B93 = ["CODIGO_NALADISA_1996", D, O, "PREFERENCIA_PCT"], ["CODIGO_NALADISA_1993", "DOBLE_TRATAMIENTO", D, O, "PREFERENCIA_PCT"]
COLUMNAS = {  # columnas de las listas que no son de Paraguay (las de Paraguay las arma ace58_listas.py)
    "anexo_ii_apendice_1_a": [N, D, "CRONOGRAMA_ARGENTINA", "CRONOGRAMA_BRASIL"],
    "anexo_ii_apendice_1_c": [N, D, C, O], "anexo_ii_apendice_2_c": [N, D, C, O],
    "anexo_ii_apendice_2_a": [N, D, "CRONOGRAMA_ARGENTINA", "MARGEN_INICIAL_ARGENTINA", "CRONOGRAMA_BRASIL", "MARGEN_INICIAL_BRASIL"],
    "anexo_ii_apendice_3": [N, D, C, O], "anexo_ii_apendice_4": [N, D, M, C, O], "anexo_ii_apendice_5": [N, D, C],
    "anexo_ii_apendice_6": [N, D, M, C], "anexo_ii_apendice_9": [N, D, M, C, O], "anexo_ii_apendice_10": [N, D, M, C, O],
    "anexo_v_apendice_1": [N, D, "REQUISITO_ESPECIFICO_DE_ORIGEN"], "anexo_v_apendice_3": [N, D, "REQUISITO_ESPECIFICO_DE_ORIGEN"],
    "anexo_iv": ["CODIGO_NCM_2002", D, "DERECHO_DE_EXPORTACION", "RESOLUCION", "PLAZO", "OBSERVACION_1", "OBSERVACION_2"],
    "brasil_preferencias_recibidas_naladisa96": B96, "brasil_preferencias_otorgadas_naladisa96": B96,
    "brasil_zonas_francas_recibidas_naladisa93": B93, "brasil_zonas_francas_otorgadas_naladisa93": B93}


def tabla_documento(id_):
    """Descarga en CSV y Excel de una lista, con las mismas filas y el mismo orden que su texto."""
    col, filas = COLUMNAS[id_], []
    for linea in (SALIDA / "textos" / f"{id_}.txt").read_text(encoding="utf-8").splitlines():
        p = [x.strip() for x in linea.split("\t")]
        if re.fullmatch(r"\d{4}\.?\d\d\.?\d\d", p[0]) and not (id_ == "anexo_iv" and "." in p[0]):
            assert not any(p[len(col):]), (id_, p)
            filas.append((p + [""] * len(col))[:len(col)])
    ruta = SALIDA / "tablas" / "listas" / f"{id_}.csv"
    ruta.parent.mkdir(exist_ok=True)
    pd.DataFrame(filas, columns=col).to_csv(ruta, index=False, encoding="utf-8-sig", lineterminator="\n")
    csv_a_excel.convertir(ruta)


def orden(id_):
    return ["" if id_ == "acuerdo" else id_] if not re.search(r"\d", id_) else [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", id_)]


def comprobar_paginas(d, carpeta):
    for r in d.itertuples():
        pdf = Path(carpeta) / r.ARCHIVO_ORIGINAL
        if pdf.exists() and not r.ID.endswith("_cuerpo"):
            n = contar_paginas(pdf)
            assert n == int(r.PAGINAS), (r.ID, n, r.PAGINAS)


def main(carpeta_pdf=None):
    d = pd.read_csv(DATOS, dtype=str, encoding="utf-8-sig").fillna("")
    en_disco = {p.stem for p in (SALIDA / "textos").glob("*.txt")}
    assert set(d.ID) == en_disco, set(d.ID) ^ en_disco
    assert set(d.GRUPO) == set(GRUPOS)
    if carpeta_pdf:
        comprobar_paginas(d, carpeta_pdf)
    d["_g"] = d.GRUPO.map(GRUPOS.index)
    d = d.iloc[sorted(range(len(d)), key=lambda i: (d._g[i], [str(x).zfill(4) for x in orden(d.ID[i])]))].drop(columns="_g")
    d.to_csv(SALIDA / "catalogo.csv", index=False, encoding="utf-8-sig", lineterminator="\n")
    csv_a_excel.convertir(SALIDA / "catalogo.csv")
    indice, textos = [], []
    for r in d.itertuples():
        t = (SALIDA / "textos" / f"{r.ID}.txt").read_text(encoding="utf-8")
        buscable = not r.LISTA or len(t) <= MAXIMO_LISTA
        fila = {"id": r.ID, "titulo": r.TITULO, "sintesis": r.SINTESIS, "grupo": r.GRUPO, "fecha": r.FECHA_SUSCRIPCION,
                "vigencia": r.FECHA_VIGENCIA, "estado": r.ESTADO, "original": r.ENLACE_ORIGINAL, "paginas": r.PAGINAS,
                "tabla": bool(r.LISTA), "buscable": buscable}
        indice.append(fila)
        if buscable:
            textos.append({"id": r.ID, "titulo": r.TITULO, "texto": t})
    (SALIDA / "indice.json").write_text(json.dumps(indice, ensure_ascii=False), encoding="utf-8")
    (SALIDA / "textos.json").write_text(json.dumps(textos, ensure_ascii=False), encoding="utf-8")
    print(len(indice), "documentos;", len(textos), "en el buscador de textos")
    with ProcessPoolExecutor(4) as ex:
        list(ex.map(tabla_documento, COLUMNAS))
    ace58_listas.main()


if __name__ == "__main__":
    main(*sys.argv[1:])

"""Revisión del ACE 35: aplica sobre docs/ace35 los textos revisados y los datos de python/datos/ace35/.

  textos/<id>.txt   textos que reemplazan una lectura con OCR o que completan páginas escaneadas
  revision.csv      de dónde sale cada texto y cómo se comprobó (columnas LECTURA y REVISION)
  fechas.csv        síntesis, firma, depósito, encabezado, vigencia y enlaces, según las fichas de la ALADI (24/12/2026)
  avisos.csv        advertencias de esta página: salen en la lista, la búsqueda y arriba del .txt, separadas del texto

También copia a docs/ace35/tablas las normas de Paraguay, la vigencia de los protocolos y la Lista de Adecuación de
Paraguay (Anexo 12, 305 productos, controlada con las 107 hojas escaneadas de la ALADI), arma las dos tablas del
Anexo 10 (ace35_anexo10.py) y anota en la tabla
NALADISA 2012 los dos códigos de mercaderías usadas que la ALADI registra fuera del Programa de Liberación.
Lo llama ace35_armar.py al final; también se puede correr solo, sobre lo ya publicado:
    python python/ace35_revision.py
"""
import json
import shutil
from pathlib import Path

import pandas as pd

import ace35_anexo10
from ace35_armar import ANEXOS
from csv_a_excel import convertir

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "python" / "datos" / "ace35"
SALIDA = RAIZ / "docs" / "ace35"
FECHAS = ["FECHA_FIRMA", "FECHA_DEPOSITO", "FECHA_ENCABEZADO", "VIGENCIA_PARAGUAY", "VIGENCIA", "ENLACE_ORIGINAL", "ENLACE_FICHA"]
BASE = ["ID", "TITULO", "SINTESIS", "GRUPO", "FECHA", "ARCHIVO_ALADI", "PAGINAS", "LECTURA", "LISTA"]
USADAS = {"4012.20.00": "neumáticos usados", "6309.00.00": "ropa y otros artículos usados"}
RECAUCHUTADOS = ("4012.11.00", "4012.12.00", "4012.13.00", "4012.19.00")
PAGINAS = {"anexo_4": "20", "anexo_12_ar": "74", "anexo_12_br": "10", "anexo_12_uy": "315", "anexo_12_py": "107"}  # las del PDF de la ALADI
TITULOS = {f"anexo_{n}": ANEXOS[n] for n in ("4", "9")}
FIN = "[Fin de la nota. Desde aquí, el texto del documento.]\n\n"


def separar(texto):
    """Quita la nota de la página y devuelve solo el texto del documento."""
    return texto.split(FIN, 1)[1] if FIN in texto else texto


def leer(nombre):
    return pd.read_csv(DATOS / nombre, dtype=str).fillna("").set_index("ID")


def iso(f):
    return "-".join(reversed(f.split("/")))


def tablas():
    for origen, destino in (("ace35_normas_paraguay.csv", "normas_paraguay.csv"), ("ace35_vigencia.csv", "vigencia_protocolos.csv"),
                            ("ace35_anexo12_py.csv", "paraguay_lista_adecuacion_anexo12.csv")):
        d = pd.read_csv(DATOS.parent / origen, dtype=str).fillna("")
        d.to_csv(SALIDA / "tablas" / destino, index=False, encoding="utf-8-sig")
        convertir(SALIDA / "tablas" / destino)
    ace35_anexo10.main()
    p = SALIDA / "tablas" / "naladisa_2012_preferencias_chile.csv"
    d = pd.read_csv(p, dtype=str, encoding="utf-8-sig").fillna("")
    d["OBSERVACION"] = d.NALADISA_2012.map(
        {c: f"La ALADI registra 0% («Exceptuado del programa de liberación»): son {n}, y las mercaderías usadas quedan fuera "
            "(Acuerdo, artículo 2, literal l)" for c, n in USADAS.items()} |
        {c: "Son neumáticos recauchutados. La consulta en línea de la ALADI registra 0% («Exceptuado del programa de liberación»), sin decir "
            "el motivo (consultado el 30/12/2026). Su planilla de 2023 trae dos líneas para este código: una con 100% y otra con 0%"
         for c in RECAUCHUTADOS}).fillna("")
    assert (d.OBSERVACION != "").sum() == len(USADAS) + len(RECAUCHUTADOS)
    d.to_csv(p, index=False, encoding="utf-8-sig")
    convertir(p)


def revisar():
    rev, fechas, avisos = (leer(n) for n in ("revision.csv", "fechas.csv", "avisos.csv"))
    cat = pd.read_csv(SALIDA / "catalogo.csv", dtype=str, encoding="utf-8-sig").fillna("")[BASE]
    assert set(cat.ID) == set(fechas.index) == set(rev.index)
    cat["ARCHIVO_ALADI"] = cat.ARCHIVO_ALADI.where(cat.ID != "ley_py_1038_1997", "(ley de Paraguay)")
    cat["PAGINAS"] = cat.ID.map(PAGINAS).fillna(cat.PAGINAS)
    cat["TITULO"] = cat.ID.map(TITULOS).fillna(cat.TITULO)
    cat["SINTESIS"] = cat.ID.map(fechas.SINTESIS)
    cat["LECTURA"] = cat.ID.map(rev.LECTURA)
    cat["FECHA"] = cat.ID.map(fechas.FECHA_FIRMA).map(iso)
    for c in FECHAS:
        cat[c] = cat.ID.map(fechas[c])
    cat["REVISION"] = cat.ID.map(rev.REVISION)
    cat["AVISO"] = cat.ID.map(avisos.AVISO).fillna("")
    cat.to_csv(SALIDA / "catalogo.csv", index=False, encoding="utf-8-sig")
    convertir(SALIDA / "catalogo.csv")

    for p in sorted((DATOS / "textos").glob("*.txt")):
        shutil.copyfile(p, SALIDA / "textos" / p.name)
    filas = cat.set_index("ID")
    docs, textos = json.loads((SALIDA / "indice.json").read_text(encoding="utf-8")), []
    for d in docs:
        r = filas.loc[d["id"]]
        d |= {"titulo": r.TITULO, "paginas": int(r.PAGINAS) if isinstance(d["paginas"], int) else r.PAGINAS, "sintesis": r.SINTESIS, "fecha": r.FECHA, "lectura": r.LECTURA}
        d |= {c.lower(): r[c] for c in FECHAS + ["REVISION", "AVISO"]}
        p = SALIDA / "textos" / f"{d['id']}.txt"
        t = separar(p.read_text(encoding="utf-8"))
        fuente = f" Fuente: {d['enlace_original']}" if d["enlace_original"] else ""
        p.write_text((f"[Nota de esta página: no forma parte del documento. {d['aviso']}{fuente}]\n{FIN}" if d["aviso"] else "") + t, encoding="utf-8")
        if not d["tabla"]:
            textos.append({k: d[k] for k in ("id", "titulo", "sintesis", "grupo", "fecha", "paginas", "lectura", "tabla", "aviso")} | {"texto": t})
    (SALIDA / "indice.json").write_text(json.dumps(docs, ensure_ascii=False), encoding="utf-8")
    (SALIDA / "textos.json").write_text(json.dumps(textos, ensure_ascii=False), encoding="utf-8")
    tablas()
    print("ace35:", len(cat), "documentos;", (cat.LECTURA == "OCR").sum(), "con OCR sin comprobar;", len(textos), "en el buscador")


if __name__ == "__main__":
    revisar()

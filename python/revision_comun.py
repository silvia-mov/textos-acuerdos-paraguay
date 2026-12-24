"""Partes comunes de las revisiones que reemplazan una lectura con OCR por textos digitales comprobados (SACU, India).

Aplica sobre docs/<carpeta> lo que hay en python/datos/<carpeta>/:
  textos/<id>.txt   textos que reemplazan a los publicados
  revision.csv      título, grupo, de dónde sale cada documento, cómo se comprobó, fechas, enlace al original y advertencia
  tablas/*.csv      tablas que se copian a docs/<carpeta>/tablas, con su Excel
"""
import json
import shutil
from pathlib import Path

import pandas as pd

from csv_a_excel import convertir

RAIZ = Path(__file__).resolve().parent.parent
CAMPOS = ["SINTESIS", "FECHA_FIRMA", "FECHA_DEPOSITO", "FECHA_ENCABEZADO", "VIGENCIA_PARAGUAY", "VIGENCIA", "ENLACE_ORIGINAL", "ENLACE_FICHA",
          "LECTURA", "REVISION", "AVISO"]
ORDEN = ["ID", "TITULO", "SINTESIS", "GRUPO", "FECHA"] + CAMPOS[1:8] + ["ARCHIVO_ALADI", "PAGINAS", "LECTURA", "LISTA", "REVISION", "AVISO"]
FIN = "[Fin de la nota. Desde aquí, el texto del documento.]\n\n"


def leer(p):
    return pd.read_csv(p, dtype=str, encoding="utf-8-sig").fillna("")


def aplicar(carpeta):
    datos, salida = RAIZ / "python" / "datos" / carpeta, RAIZ / "docs" / carpeta
    cat = leer(datos / "revision.csv")
    cat["FECHA"] = cat.FECHA_FIRMA.map(lambda f: "-".join(reversed(f.split("/"))) if f.count("/") == 2 else "")
    cat = cat[ORDEN]
    assert cat.ID.is_unique
    cat.to_csv(salida / "catalogo.csv", index=False, encoding="utf-8-sig")
    convertir(salida / "catalogo.csv")

    for p in sorted((datos / "textos").glob("*.txt")):
        shutil.copyfile(p, salida / "textos" / p.name)
    (salida / "tablas").mkdir(exist_ok=True)
    for p in sorted((datos / "tablas").glob("*.csv")):
        shutil.copyfile(p, salida / "tablas" / p.name)
        convertir(salida / "tablas" / p.name)

    docs, textos = [], []
    for r in cat.itertuples():
        if r.LECTURA.startswith("no transcripta"):   # solo el enlace al original
            continue
        if r.LECTURA.startswith("en tabla: "):
            assert (salida / "tablas" / (r.LECTURA.removeprefix("en tabla: ") + ".xlsx")).exists()
            continue
        d = {"id": r.ID, "titulo": r.TITULO, "sintesis": r.SINTESIS, "grupo": r.GRUPO, "fecha": r.FECHA, "paginas": r.PAGINAS, "lectura": r.LECTURA,
             "tabla": bool(r.LISTA)} | {c.lower(): getattr(r, c) for c in CAMPOS[1:]}
        docs.append(d)
        p = salida / "textos" / f"{r.ID}.txt"
        t = p.read_text(encoding="utf-8")
        t = t.split(FIN, 1)[1] if FIN in t else t
        p.write_text((f"[Nota de esta página: no forma parte del documento. {r.AVISO} Fuente: {r.ENLACE_ORIGINAL}]\n{FIN}" if r.AVISO else "") + t, encoding="utf-8")
        textos.append({k: d[k] for k in ("id", "titulo", "sintesis", "grupo", "fecha", "paginas", "lectura", "tabla", "aviso")} | {"texto": t})
    assert {p.stem for p in (salida / "textos").glob("*.txt")} == {d["id"] for d in docs}
    (salida / "indice.json").write_text(json.dumps(docs, ensure_ascii=False), encoding="utf-8")
    (salida / "textos.json").write_text(json.dumps(textos, ensure_ascii=False), encoding="utf-8")
    print(f"{carpeta}:", len(cat), "documentos;", len(textos), "en el buscador")


def guardar_preferencias(carpeta, filas):
    """preferencias.json: [código, producto, 0 = recibe Paraguay / 1 = da Paraguay, preferencia, ...], para el buscador."""
    filas.sort(key=lambda f: (f[0], f[2]))
    (RAIZ / "docs" / carpeta / "preferencias.json").write_text(json.dumps(filas, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

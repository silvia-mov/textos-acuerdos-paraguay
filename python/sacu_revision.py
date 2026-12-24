"""Revisión del acuerdo MERCOSUR–SACU: aplica sobre docs/sacu los textos y las tablas de python/datos/sacu/.

  textos/<id>.txt   anexos tomados de textos digitales (no de OCR) y comprobados con la Ley N° 4.560/2012
  revision.csv      de dónde sale cada documento, cómo se comprobó, fechas, enlace al original y advertencia
  tablas/*.csv      Anexos I y II (listas de preferencias) y requisitos específicos de origen del Apéndice II

Lo llama sacu_armar.py al final; también se puede correr solo, sobre lo ya publicado:
    python python/sacu_revision.py
"""
import json
import shutil
from pathlib import Path

import pandas as pd

from csv_a_excel import convertir

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "python" / "datos" / "sacu"
SALIDA = RAIZ / "docs" / "sacu"
CAMPOS = ["SINTESIS", "FECHA_FIRMA", "FECHA_DEPOSITO", "FECHA_ENCABEZADO", "VIGENCIA_PARAGUAY", "VIGENCIA", "ENLACE_ORIGINAL", "ENLACE_FICHA",
          "LECTURA", "REVISION", "AVISO"]
# Traducción de esta página, solo para el buscador: productos de la lista de la SACU con un trato propio para Paraguay
TRADUCCION = {"0202.30.00": "carne bovina congelada, deshuesada", "1001.10.00": "trigo duro", "1201.00.00": "soja", "1507.10.00": "aceite de soja",
              "1512.11.00": "aceite de girasol", "6103.22.00": "conjuntos de algodón para hombres o niños, de punto", "6103.42.00": "pantalones de algodón para hombres o niños, de punto",
              "6104.42.00": "vestidos de algodón, de punto", "6105.10.00": "camisas de algodón para hombres o niños, de punto"}
FIN = "[Fin de la nota. Desde aquí, el texto del documento.]\n\n"


def tabla(nombre):
    return pd.read_csv(DATOS / "tablas" / nombre, dtype=str, encoding="utf-8-sig").fillna("")


def tablas():
    (SALIDA / "tablas").mkdir(exist_ok=True)
    for p in sorted((DATOS / "tablas").glob("*.csv")):
        shutil.copyfile(p, SALIDA / "tablas" / p.name)
        convertir(SALIDA / "tablas" / p.name)
    da, recibe = tabla("anexo_i_mercosur_otorga_a_sacu.csv"), tabla("anexo_ii_sacu_otorga_al_mercosur.csv")
    assert set(TRADUCCION) <= set(recibe.CODIGO_SACU_2007)
    filas = [[r.CODIGO_SACU_2007, r.DESCRIPCION_EN + (f" ({TRADUCCION[r.CODIGO_SACU_2007]})" if r.CODIGO_SACU_2007 in TRADUCCION else ""), 0, r.PREFERENCIA_PARAGUAY, r.CUPO_PARAGUAY, r.NOTA_ANEXO_EN] for r in recibe.itertuples()]
    filas += [[r.NCM_2007, r.DESCRIPCION_ES_CCM_NCM_2019 or r.DESCRIPCION_EN, 1, r.PREFERENCIA_PARAGUAY, "", ""] for r in da.itertuples()]
    filas.sort(key=lambda f: (f[0], f[2]))
    (SALIDA / "preferencias.json").write_text(json.dumps(filas, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def revisar():
    rev = pd.read_csv(DATOS / "revision.csv", dtype=str).fillna("").set_index("ID")
    cat = pd.read_csv(SALIDA / "catalogo.csv", dtype=str, encoding="utf-8-sig").fillna("")
    assert set(cat.ID) == set(rev.index)
    for c in CAMPOS:
        cat[c] = cat.ID.map(rev[c])
    cat["FECHA"] = cat.ID.map(lambda i: "-".join(reversed(rev.FECHA_FIRMA[i].split("/"))) if rev.FECHA_FIRMA[i].count("/") == 2 else "")
    cat = cat[["ID", "TITULO", "SINTESIS", "GRUPO", "FECHA"] + CAMPOS[1:8] + ["ARCHIVO_ALADI", "PAGINAS", "LECTURA", "LISTA", "REVISION", "AVISO"]]
    cat.to_csv(SALIDA / "catalogo.csv", index=False, encoding="utf-8-sig")
    convertir(SALIDA / "catalogo.csv")

    for p in sorted((DATOS / "textos").glob("*.txt")):
        shutil.copyfile(p, SALIDA / "textos" / p.name)
    filas = cat.set_index("ID")
    docs, textos = json.loads((SALIDA / "indice.json").read_text(encoding="utf-8")), []
    for d in docs:
        r = filas.loc[d["id"]]
        d |= {"sintesis": r.SINTESIS, "fecha": r.FECHA} | {c.lower(): r[c] for c in CAMPOS[1:]}
        p = SALIDA / "textos" / f"{d['id']}.txt"
        t = p.read_text(encoding="utf-8")
        t = t.split(FIN, 1)[1] if FIN in t else t
        p.write_text((f"[Nota de esta página: no forma parte del documento. {r.AVISO} Fuente: {r.ENLACE_ORIGINAL}]\n{FIN}" if r.AVISO else "") + t, encoding="utf-8")
        textos.append({k: d[k] for k in ("id", "titulo", "sintesis", "grupo", "fecha", "paginas", "lectura", "tabla", "aviso")} | {"texto": t})
    (SALIDA / "indice.json").write_text(json.dumps(docs, ensure_ascii=False), encoding="utf-8")
    (SALIDA / "textos.json").write_text(json.dumps(textos, ensure_ascii=False), encoding="utf-8")
    tablas()
    print("sacu:", len(cat), "documentos;", len(textos), "en el buscador")


if __name__ == "__main__":
    revisar()

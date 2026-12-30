"""Revisión del ACE 72: aplica sobre docs/ace72 los textos revisados y los datos de python/datos/ace72/.

  textos/<id>.txt      textos que reemplazan una lectura con OCR o que completan páginas escaneadas
  revision.csv         de dónde sale cada texto revisado (columnas LECTURA y REVISION)
  fechas.csv           firma, depósito, encabezado, vigencia y enlaces, según las fichas de la ALADI (24/12/2026)
  avisos.csv           advertencias de esta página: salen en la lista, la búsqueda y arriba del .txt, separadas del texto
  archivos_nuevos.csv  archivos que se sumaron al catálogo después del primer lote
  origen_automotor.csv  códigos de las listas I, II y III del Anexo IV, Apéndice 2 (el asterisco es solo para Argentina y Brasil con Colombia)
  comentarios_preferencias.csv  comentario de algunos productos en la tabla de preferencias Paraguay–Colombia y en el buscador

Lo llama ace72_armar.py al final; también se puede correr solo, sobre lo ya publicado:
    python python/ace72_revision.py
"""
import json
from pathlib import Path

import pandas as pd

from csv_a_excel import convertir

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "python" / "datos" / "ace72"
SALIDA = RAIZ / "docs" / "ace72"
FECHAS = ["FECHA_FIRMA", "FECHA_DEPOSITO", "FECHA_ENCABEZADO", "VIGENCIA_PARAGUAY", "VIGENCIA", "ENLACE_ORIGINAL", "ENLACE_FICHA"]
BASE = ["ID", "TITULO", "GRUPO", "FECHA", "ESTADO", "ARCHIVO_ORIGINAL", "PAGINAS", "LECTURA", "MD5"]
TITULOS = {"entendimiento_br_co_2025": "Declaración de Cancilleres de Brasil y Colombia y nota de Colombia sobre el Entendimiento "
                                       "automotor: suspensión por un año de la denuncia del Apéndice 5.1 (ALADI/CR/di 5854)"}
CORRIDOS = ("anexo_2_ap_5_1", "anexo_2_ap_5_2", "anexo_2_ap_5_3")   # articulado: también entra en el buscador de textos
# PDF que tienen texto pero figuraban como leídos con OCR
REPETIDOS = {"ef3ae4ac-dc4a-4190-861a-f3680b2ac860.pdf": "protocolo_2", "2_4_6_0_1_ACE_072_002.pdf": "protocolo_2",
             "fdd5e2e0-748f-4676-babb-d5b59dd4dfcf.pdf": "protocolo_3"}   # el mismo archivo con otro nombre
CON_TEXTO = ("1263fdf6", "7213a8cb", "72dcc61b", "7dab7767", "adcadd32", "af6dbd1e", "d6ab2f52")
FIN = "[Fin de la nota. Desde aquí, el texto del documento.]\n\n"


def separar(texto):
    """Quita la nota de la página y devuelve solo el texto del documento."""
    return texto.split(FIN, 1)[1] if FIN in texto else texto


def leer(nombre):
    return pd.read_csv(DATOS / nombre, dtype=str).fillna("")


def iso(f):
    return "-".join(reversed(f.split("/")))


def comentar():
    """Agrega la columna COMENTARIO a la tabla de preferencias y al buscador, sin tocar las demás."""
    p, com = SALIDA / "tablas" / "preferencias_paraguay_colombia.csv", leer("comentarios_preferencias.csv").set_index("NALADISA_96").COMENTARIO
    d = pd.read_csv(p, dtype=str, encoding="utf-8-sig").fillna("")
    assert com.index.isin(d.NALADISA_96).all()
    d["COMENTARIO"] = d.NALADISA_96.map(com).fillna("")
    auto = leer("origen_automotor.csv").set_index("NALADISA_96").LISTA
    assert auto.index.is_unique and auto.index.isin(d.NALADISA_96).all()
    d["REQUISITO_ORIGEN_AUTOMOTOR"] = d.NALADISA_96.map(auto.map(lambda x: f"Sector automotor: Anexo IV, Apéndice 2, lista {x} ({'vehículos y máquinas' if x == 'I' else 'autopartes'})")).fillna("")
    d.to_csv(p, index=False, encoding="utf-8-sig")
    convertir(p)
    (SALIDA / "preferencias.json").write_text(json.dumps(d.values.tolist(), ensure_ascii=False), encoding="utf-8")


def revisar():
    comentar()
    rev, fechas, avisos = (leer(n).set_index("ID") for n in ("revision.csv", "fechas.csv", "avisos.csv"))
    cat = pd.read_csv(SALIDA / "catalogo.csv", dtype=str, encoding="utf-8-sig").fillna("")[BASE]
    nuevos = leer("archivos_nuevos.csv")
    cat = cat[~cat.MD5.isin(nuevos.MD5)]
    for r in nuevos[nuevos.ESTADO == "texto"].itertuples():      # la versión elegida pasa a ser la nueva
        previo = cat[cat.ID == r.ID].iloc[0]
        nuevos.loc[r.Index, ["TITULO", "GRUPO"]] = [previo.TITULO, previo.GRUPO]
        cat.loc[(cat.ID == r.ID) & (cat.ESTADO == "texto"), "ESTADO"] = f"copia de {r.ID}"
    cat = pd.concat([cat, nuevos], ignore_index=True)
    cat.loc[cat.MD5.str[:8].isin(CON_TEXTO), "LECTURA"] = "texto del PDF"
    cat["ESTADO"] = cat.ARCHIVO_ORIGINAL.map(REPETIDOS).map("repetido de {}".format, na_action="ignore").fillna(cat.ESTADO)
    cat.loc[cat.ARCHIVO_ORIGINAL == "05_Ap", "ARCHIVO_ORIGINAL"] = "05_Apéndice_1.pdf"
    elegido = cat.ESTADO == "texto"
    cat.loc[elegido, "LECTURA"] = cat[elegido].ID.map(rev.LECTURA).fillna(cat[elegido].LECTURA)
    cat["TITULO"] = cat.ID.map(TITULOS).fillna(cat.TITULO)
    cat["FECHA"] = cat.ID.map(fechas.FECHA_FIRMA[fechas.FECHA_FIRMA != ""].map(iso)).fillna(cat.FECHA)
    for c in FECHAS:
        cat[c] = cat.ID.map(fechas[c]).where(elegido).fillna("")
    cat["REVISION"] = cat.ID.map(rev.REVISION).where(elegido).fillna("")
    cat["AVISO"] = cat.ID.map(avisos.AVISO).where(elegido).fillna("")
    cat = cat.sort_values(["GRUPO", "ID", "ESTADO"], kind="stable")
    cat.to_csv(SALIDA / "catalogo.csv", index=False, encoding="utf-8-sig")
    convertir(SALIDA / "catalogo.csv")

    for p in sorted((DATOS / "textos").glob("*.txt")):
        (SALIDA / "textos" / p.name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
    unicos = cat[cat.ESTADO == "texto"].drop_duplicates("ID").set_index("ID")
    docs, textos = json.loads((SALIDA / "indice.json").read_text(encoding="utf-8")), []
    for d in docs:
        i = d["id"]
        f = fechas.loc[i]
        d["titulo"] = TITULOS.get(i, d["titulo"])
        if i in unicos.index:
            d["paginas"] = unicos.PAGINAS[i]
        d["fecha"] = iso(f.FECHA_FIRMA) if f.FECHA_FIRMA else d["fecha"]
        d["tabla"] = d["tabla"] and i not in CORRIDOS
        d |= {c.lower(): f[c] for c in FECHAS}
        d |= {"revision": rev.REVISION.get(i, ""), "aviso": avisos.AVISO.get(i, "")}
        p = SALIDA / "textos" / f"{i}.txt"
        t = separar(p.read_text(encoding="utf-8"))
        nota = f"[Nota de esta página: no forma parte del documento. {d['aviso']} Fuente: {d['enlace_original']}]\n{FIN}" if d["aviso"] else ""
        p.write_text(nota + t, encoding="utf-8")
        if not d["tabla"]:
            textos.append({k: d[k] for k in ("id", "titulo", "grupo", "fecha", "paginas", "tabla", "aviso")} | {"texto": t})
    (SALIDA / "indice.json").write_text(json.dumps(docs, ensure_ascii=False), encoding="utf-8")
    (SALIDA / "textos.json").write_text(json.dumps(textos, ensure_ascii=False), encoding="utf-8")
    pdf = cat[cat.LECTURA != ""].drop_duplicates("MD5")
    print("ace72:", len(cat), "archivos;", cat.MD5.nunique(), "distintos;", cat[cat.ESTADO.str.startswith("copia")].MD5.nunique(),
          "copias;", (pdf.LECTURA == "OCR").sum(), "PDF escaneados;", len(docs), "textos;", len(textos), "en el buscador")


if __name__ == "__main__":
    revisar()

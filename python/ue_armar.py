"""Arma docs/ue: Acuerdo Interino de Comercio entre la Unión Europea y el MERCOSUR (firmado en Asunción el 17/01/2026,
aprobado por Paraguay por la Ley N° 7.634/2026; aplicación provisional desde el 01/05/2026).
Textos: versión auténtica en español (documentos EU/MERCOSUR/ITA/es, 14 PDF con texto digital), pasada a texto con
`pdftotext -layout` y guardada en datos/ue_ita/. Los cronogramas de desgravación (Apéndices 2-A-1 y 2-A-2) se pasan a tablas.
Uso: python python/ue_armar.py"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ace35_armar import limpiar  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DATOS = Path(__file__).resolve().parent / "datos" / "ue_ita"
REF = "Texto auténtico en español (EU/MERCOSUR/ITA/es)"
TEXTO = ["00", "01", "09", "10", "11", "12", "13"]
CABEZA = re.compile(r"^\s*(CAPÍTULO \d+|ANEXO \d+-[A-Z])\s*$")
SIGLAS = {"mercosur": "MERCOSUR", "omc": "OMC", "sa": "SA", "ue": "UE", "unión": "Unión", "europea": "Europea",
          "argentina": "Argentina", "brasil": "Brasil", "paraguay": "Paraguay", "uruguay": "Uruguay"}
TITULOS = {"12-A": "Cobertura de la Unión Europea en materia de contratación pública", "12-C": "Cobertura de Brasil en materia de contratación pública",
           "10-A": "Lista de compromisos de la Unión Europea sobre suministro transfronterizo de servicios",
           "10-B": "Lista de compromisos de la Unión Europea sobre establecimiento",
           "10-C": "Lista de limitaciones de la Unión Europea (personal clave, titulados universitarios en prácticas y vendedores empresariales)",
           "10-D": "Lista de compromisos de la Unión Europea sobre proveedores de servicios contractuales y profesionales independientes",
           "5-A": "Lista de reservas (obstáculos técnicos al comercio)", "18-A": "Instrumento sobre comercio y desarrollo sostenible",
           "12-B": "Cobertura de Argentina en materia de contratación pública", "12-D": "Cobertura de Paraguay en materia de contratación pública",
           "12-E": "Cobertura de Uruguay en materia de contratación pública"}


def oracion(s):
    def w(p):
        m = re.match(r"^(\W*)(.*?)(\W*)$", p)
        return m.group(1) + SIGLAS.get(m.group(2), m.group(2)) + m.group(3)
    r = " ".join(w(p) for p in s.lower().split()).rstrip(".")
    return r[0].upper() + r[1:]


def depurar(t):
    t = re.sub(r"(?m)^\s*EU/MERCOSUR/ITA/.*$", "", t)                       # pie de página
    t = re.sub(r"(?m)^\s{40,}(Apéndice|Anexo) [0-9A-Z-]+\s*$", "", t)        # encabezado de página
    return t


def titulo_doc(cab, lineas):
    clave = cab.split()[-1]
    if clave in TITULOS:
        return TITULOS[clave]
    tit = []
    for l in lineas:
        s = l.strip()
        if not s:
            continue
        if s != s.upper() or len(tit) == 3 or re.match(r"(ARTÍCULO|SECCIÓN|PARTE|LAS PARTES|\d+\.)", s):
            break
        tit.append(s)
    if clave.startswith("10-") and tit and tit[0] == "UNIÓN EUROPEA":
        tit = tit[1:] + ["(Unión Europea)"]
    if not tit:
        print("sin título:", cab)
        return ""
    return oracion(" ".join(tit))


def textos_doc(nombre):
    L = depurar((DATOS / f"{nombre}.txt").read_text(encoding="utf-8")).splitlines()
    cortes = [i for i, l in enumerate(L) if CABEZA.match(l)]
    piezas = []
    if cortes and cortes[0] > 0 and nombre.endswith(("caps_01-23_es",)):
        piezas.append(("preambulo", "Preámbulo", L[:cortes[0]]))
    for k, i in enumerate(cortes):
        cab = CABEZA.match(L[i]).group(1)
        fin = cortes[k + 1] if k + 1 < len(cortes) else len(L)
        num = cab.split()[-1]
        id_ = ("cap_%02d" % int(num)) if cab.startswith("CAPÍTULO") else "anexo_" + num.replace("-", "_")
        pre = "Capítulo" if cab.startswith("CAPÍTULO") else "Anexo"
        piezas.append((id_, f"{pre} {num}. {titulo_doc(cab, L[i + 1:i + 16])}", L[i:fin]))
    return piezas


def grupo(id_):
    if id_ == "preambulo" or id_.startswith("cap_"):
        return "Acuerdo"
    n = id_.split("_")[1]
    return {"2": "Comercio de mercancías", "3": "Reglas de origen", "10": "Servicios y establecimiento",
            "12": "Contratación pública", "13": "Propiedad intelectual"}.get(n, "Otros anexos")


def segmentos(linea):
    return [(m.start(), m.group()) for m in re.finditer(r"\S+(?: \S+)*", linea)]


def cronograma_mercosur():
    filas, ult = [], None
    for f in sorted(DATOS.glob("MERCOSUR_UE_ITA_0[678]_*.txt")):
        for l in f.read_text(encoding="utf-8").splitlines():
            if re.match(r"\d{8}\s", l):
                p = re.split(r"\s{2,}", l.strip())
                if len(p) < 7:
                    ult = None
                    continue
                ult = dict(NCM=p[0], DESCRIPCION=p[1], TIPO_BASICO_ARGENTINA=p[2], TIPO_BASICO_BRASIL=p[3],
                           TIPO_BASICO_PARAGUAY=p[4], TIPO_BASICO_URUGUAY=p[5], CATEGORIA=p[6], OBSERVACIONES=" ".join(p[7:]))
                filas.append(ult)
            elif ult and l.strip() and not re.search(r"EU/MERCOSUR|Tipo básico|Descripción|Paraguay$|Apéndice 2-A-2", l):
                for col, s in segmentos(l):
                    if col < 60:
                        ult["DESCRIPCION"] += " " + s
                    elif col > 100:
                        ult["OBSERVACIONES"] = (ult["OBSERVACIONES"] + " " + s).strip()
            elif not l.strip():
                pass
    return pd.DataFrame(filas)


def cronograma_ue():
    """Columnas por posición: la descripción empieza en la columna 11; el resto se ubica respecto de «Tipo básico»
    en el encabezado de cada página (tipo básico, categoría de desgravación, notas)."""
    filas, ult, h = [], None, None
    for f in sorted(DATOS.glob("MERCOSUR_UE_ITA_0[2345]_*.txt")):
        for l in f.read_text(encoding="utf-8").splitlines():
            if "Tipo básico" in l:
                h = l.index("Tipo básico")
                continue
            if h is None or "EU/MERCOSUR" in l or re.fullmatch(r"\s*(Categoría de|desgravación|Apéndice 2-A-1)\s*", l):
                continue
            if re.match(r"\d{8}\s", l):
                ult = dict(NC=l[:8], DESIGNACION="", TIPO_BASICO="", CATEGORIA="", NOTAS="")
                filas.append(ult)
                l = " " * 8 + l[8:]
            if ult is None:
                continue
            segs = []
            for c, t in segmentos(l):
                if c <= 20 and c + len(t) > h - 12:       # descripción pegada al tipo básico con un solo espacio
                    for k in (m.start() for m in re.finditer(" ", t)):
                        if c + k + 1 >= h - 15 and re.match(r"(\d|Exención)", t[k + 1:]):
                            segs += [(c, t[:k]), (c + k + 1, t[k + 1:])]
                            break
                    else:
                        m = next((m for m in re.finditer(r" (\d+(?:,\d+)?) ", t) if c + m.start(1) >= h - 15), None)
                        if m:     # número en medio de la línea de descripción
                            segs += [(c, t[:m.start()] + " " + t[m.end():]), (h, m.group(1))]
                        else:
                            segs.append((c, t))
                else:
                    segs.append((c, t))
            for c, t in segs:
                campo = "DESIGNACION" if c <= 20 else "TIPO_BASICO" if c < h + 14 else "CATEGORIA" if c < h + 27 else "NOTAS"
                ult[campo] = (ult[campo] + " " + t).strip()
    for r in filas:                      # pocos casos: el tipo básico quedó en medio de la descripción
        if not r["TIPO_BASICO"]:
            m = re.search(r" (\d+,\d+) ", r["DESIGNACION"])
            if m:
                r["TIPO_BASICO"], r["DESIGNACION"] = m.group(1), r["DESIGNACION"][:m.start()] + " " + r["DESIGNACION"][m.end():]
    return pd.DataFrame(filas)


def main():
    sal = RAIZ / "docs" / "ue"
    (sal / "textos").mkdir(parents=True, exist_ok=True)
    (sal / "tablas").mkdir(parents=True, exist_ok=True)
    pags = dict(l.rsplit(",", 1) for l in (DATOS / "paginas.csv").read_text(encoding="utf-8").split())
    filas, textos = [], []
    for nom in sorted(pags):
        if nom.split("_")[3] not in TEXTO:
            continue
        for id_, tit, lineas in textos_doc(nom):
            t = limpiar("\n".join(lineas), False)
            (sal / "textos" / f"{id_}.txt").write_text(t, encoding="utf-8")
            gr = grupo(id_)
            filas.append(dict(ID=id_, TITULO=tit, SINTESIS="", GRUPO=gr, FECHA="", ARCHIVO_ALADI=REF, PAGINAS="",
                              LECTURA="texto digital", LISTA="", ENLACE=""))
            textos.append(dict(id=id_, titulo=tit, sintesis="", grupo=gr, fecha="", paginas="", lectura="texto digital", tabla=False, texto=t))
    for nombre, df, tit, lista in [("apendice_2_A_1_cronograma_ue", cronograma_ue(),
                                    "Apéndice 2-A-1. Cronograma de eliminación arancelaria de la Unión Europea (NC 2013)", "Unión Europea"),
                                   ("apendice_2_A_2_cronograma_mercosur", cronograma_mercosur(),
                                    "Apéndice 2-A-2. Cronograma de eliminación arancelaria del MERCOSUR y tipo básico de Paraguay (NCM 2012)", "MERCOSUR")]:
        df.to_csv(sal / "tablas" / f"{nombre}.csv", index=False, encoding="utf-8-sig")
        df.to_excel(sal / "tablas" / f"{nombre}.xlsx", index=False)
        filas.append(dict(ID=nombre, TITULO=f"{tit} ({len(df):,} líneas)".replace(",", "."), SINTESIS="", GRUPO="Listas arancelarias", FECHA="",
                          ARCHIVO_ALADI=REF, PAGINAS="", LECTURA="tabla", LISTA=lista, ENLACE=f"tablas/{nombre}.xlsx"))
        print(nombre, len(df))
    orden = ["Acuerdo", "Comercio de mercancías", "Listas arancelarias", "Reglas de origen", "Servicios y establecimiento",
             "Contratación pública", "Propiedad intelectual", "Otros anexos"]
    cat = pd.DataFrame(filas)
    cat["_o"] = cat.GRUPO.map(orden.index)
    cat = cat.sort_values("_o", kind="stable").drop(columns="_o")
    cat.to_csv(sal / "catalogo.csv", index=False, encoding="utf-8-sig")
    (sal / "textos.json").write_text(json.dumps(textos, ensure_ascii=False), encoding="utf-8")
    (sal / "indice.json").write_text(json.dumps([{k: v for k, v in t.items() if k != "texto"} for t in textos], ensure_ascii=False), encoding="utf-8")
    print("ue:", len(cat), "documentos;", len(textos), "con texto")


if __name__ == "__main__":
    main()
    import ue_revision
    ue_revision.revisar()   # reemplaza los textos y cronogramas por los del Diario Oficial de la UE

"""Arma docs/israel: Tratado de Libre Comercio MERCOSUR–Israel, texto en español de la Ley N° 3.857 (Paraguay)
(datos/israel/ley3857.txt, copia en Word de la ley pasada a texto con LibreOffice), y las listas de concesiones
(Anexos I y II del Capítulo III), que solo están en inglés.
Uso: python python/israel_armar.py"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ace35_armar import limpiar  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DATOS = Path(__file__).resolve().parent / "datos" / "israel"
REF = "Ley N° 3.857 (copia en Word del texto de la ley)"
ROM = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII"]
TIT = {"I": "Disposiciones iniciales", "II": "Disposiciones generales", "III": "Comercio de bienes",
       "IV": "Reglas de origen (con sus anexos: entendimiento sobre el art. 13.3, certificado de origen y declaración en factura)",
       "V": "Salvaguardias", "VI": "Reglamentos técnicos, normas y procedimientos de evaluación de la conformidad",
       "VII": "Medidas sanitarias y fitosanitarias (con el formulario de consultas)", "VIII": "Cooperación técnica y tecnológica",
       "IX": "Disposiciones institucionales", "X": "Publicaciones y notificaciones",
       "XI": "Solución de controversias (con el código de conducta y las reglas de procedimiento de los árbitros)",
       "XII": "Excepciones", "XIII": "Disposiciones finales"}


def cortes(L):
    """Línea donde empieza cada parte del texto."""
    c = {}
    for i, l in enumerate(L):
        s = l.strip()
        m = re.fullmatch(r"CAPITULO\s+([IVX]+)", s)
        if m and i > 85:
            c[f"cap_{m.group(1)}"] = i
        elif s == "“ANEXO I":
            c["anexo_I"] = i
        elif s == "“ANEXO II":
            c["anexo_II"] = i
        elif s.startswith("Artículo 2°.-"):
            c["fin"] = i
        elif s == "PREAMBULO" and i > 50 and "preambulo" not in c:
            c["preambulo"] = i
    return c


def tablas(sal):
    def leer(f):
        v = pd.read_excel(DATOS / f, header=None, dtype=str).iloc[4:, :5]
        v.columns = ["CUSTOMS_HEADING", "DESCRIPTION", "TARIFF_REDUCTION_CATEGORY", "SPECIFIED_CONDITIONS", "REMARKS"]
        return v[v["CUSTOMS_HEADING"].notna()].apply(lambda s: s.str.strip().str.replace(r"\s{2,}", " ", regex=True))
    m, i = leer("anexo_I_mercosur.xls"), leer("anexo_II_israel.xlsx")
    m.to_csv(sal / "tablas" / "anexo_I_concesiones_del_mercosur.csv", index=False, encoding="utf-8-sig")
    i.to_csv(sal / "tablas" / "anexo_II_concesiones_de_israel.csv", index=False, encoding="utf-8-sig")
    py = i[i["SPECIFIED_CONDITIONS"].str.contains("Paraguay", na=False) | i["TARIFF_REDUCTION_CATEGORY"].str.contains("Paraguay", na=False)]
    py.to_csv(sal / "tablas" / "israel_condiciones_para_paraguay.csv", index=False, encoding="utf-8-sig")
    return len(m), len(i), len(py)


def main():
    sal = RAIZ / "docs" / "israel"
    (sal / "textos").mkdir(parents=True, exist_ok=True)
    (sal / "tablas").mkdir(exist_ok=True)
    L = (DATOS / "ley3857.txt").read_text(encoding="utf-8").splitlines()
    c = cortes(L)
    ini_tratado = next(i for i, l in enumerate(L) if l.strip().startswith('“TRATADO DE LIBRE'))
    sancion = next(l.strip() for l in L if l.strip().startswith("Aprobado el Proyecto"))
    docs = [("ley_3857", "Ley N° 3.857, que aprueba el Tratado (encabezado, artículo final y sanción)", "Ley paraguaya",
             "\n".join(L[:ini_tratado]) + "\n\n[...texto del Tratado y sus anexos...]\n\n" + L[c["fin"]] + "\n\n" + sancion +
             "\n\nLa copia usada no trae la fecha de promulgación."),
            ("indice_preambulo", "Índice y preámbulo", "Tratado", "\n".join(L[ini_tratado:c["cap_I"]]))]
    orden = [k for k in [f"cap_{r}" for r in ROM] + ["anexo_I", "anexo_II", "fin"] if k in c]
    for k, sig in zip(orden, orden[1:]):
        bruto = "\n".join(L[c[k]:c[sig]])
        if k.startswith("cap_"):
            r = k[4:]
            docs.append((k, f"Capítulo {r} – {TIT[r]}", "Tratado", bruto))
        elif k == "anexo_I":
            docs.append((k, "Anexo I – Asistencia mutua en asuntos aduaneros", "Anexos del Tratado", bruto))
        else:
            docs.append((k, "Anexo II – Declaración conjunta entre Argentina e Israel sobre el Capítulo III", "Anexos del Tratado", bruto))
    filas, textos = [], []
    for id_, tit, grupo, bruto in docs:
        t = limpiar(bruto.replace("\t", " ").strip().strip("“”\""), False)
        (sal / "textos" / f"{id_}.txt").write_text(t, encoding="utf-8")
        filas.append(dict(ID=id_, TITULO=tit, SINTESIS="", GRUPO=grupo, FECHA="", ARCHIVO_ALADI=REF, PAGINAS="", LECTURA="texto", LISTA="", ENLACE=""))
        textos.append(dict(id=id_, titulo=tit, sintesis="", grupo=grupo, fecha="", paginas="", lectura="texto", tabla=False, texto=t))
    nm, ni, npy = tablas(sal)
    for id_, tit, n, arch in [("lista_mercosur", "Anexo I del Capítulo III – Lista de concesiones del MERCOSUR (en inglés, tabla en Excel)", nm, "anexo_I_concesiones_del_mercosur"),
                              ("lista_israel", "Anexo II del Capítulo III – Lista de concesiones de Israel (en inglés, tabla en Excel)", ni, "anexo_II_concesiones_de_israel")]:
        filas.append(dict(ID=id_, TITULO=tit, SINTESIS="", GRUPO="Listas de concesiones", FECHA="", ARCHIVO_ALADI="SICE (OEA), versión en inglés",
                          PAGINAS="", LECTURA=f"tabla ({n} filas)", LISTA="sí", ENLACE=f"tablas/{arch}.xlsx"))
    pd.DataFrame(filas).to_csv(sal / "catalogo.csv", index=False, encoding="utf-8-sig")
    (sal / "textos.json").write_text(json.dumps(textos, ensure_ascii=False), encoding="utf-8")
    (sal / "indice.json").write_text(json.dumps([{k: v for k, v in t.items() if k != "texto"} for t in textos], ensure_ascii=False), encoding="utf-8")
    print(f"israel: {len(filas)} documentos; MERCOSUR {nm}, Israel {ni}, condiciones para Paraguay {npy}")


if __name__ == "__main__":
    main()

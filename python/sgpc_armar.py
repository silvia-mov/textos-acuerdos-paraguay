"""Listas de concesiones de la Ronda de São Paulo (SGPC): pasa a tablas las ocho planillas que publica Brasil (Siscomex).

Uso: python python/sgpc_armar.py <carpeta>
La carpeta tiene las planillas corea.xls, cuba.xls, egipto.xls, india.xls, indonesia.xls, malasia.xls, marruecos.xls y mercosur.xls.
Deja las tablas en python/datos/sgpc/tablas (la del MERCOSUR aprobada con la adhesión, mercosur_lista_vigente.csv, ya está ahí); sgpc_revision.py arma con ellas docs/sgpc. Los códigos se tratan siempre como texto.
"""
import re
import sys
from pathlib import Path

import pandas as pd
import xlrd

from israel_revision import rubro
from revision_comun import RAIZ, leer

DATOS = RAIZ / "python" / "datos" / "sgpc"
# país: hoja, primera fila, columnas (código, descripción, arancel, margen), dígitos de una línea arancelaria, versión del SA
PLANILLAS = {"corea": ("Sheet2", 7, (0, 1, 2, 3), 10, "2007"), "cuba": ("Arancel 10-5-2010", 6, (0, 1, 2, 3), 8, "2007"),
             "egipto": ("without HS headings", 1, (1, 2, 3, 4), 0, "2007"), "india": ("non-LDCs", 7, (1, 2, 3, 4), 8, "2007"),
             "indonesia": ("ALL", 9, (0, 1, 2, 3), 10, "2007"), "malasia": ("All", 2, (1, 2, 3, 4), 9, "2007"),
             "marruecos": ("Liste-Concessions-Maroc", 6, (0, 1, 2, 3), 10, "2002"), "mercosur": ("Espanhol", 3, (0, 1, 2, 3), 8, "2007")}
NO = {"No ofertada", "Tariff line not offered", "Tariff Line Not Offered", "Ligne tarifaire non offerte"}
LIBRE = {"Línea no arancelizada", "Duty-Free"}
MAS = "[20%] [possibly greater than 20% after bilateral negotiations]"


def limpio(x):
    return re.sub(r"\s+", " ", str(x)).strip()


def numero(x):
    return f"{round(x, 6):g}"


def codigo(v, digitos):
    if isinstance(v, float):
        v = f"{v:.2f}" if v != int(v) else str(int(v))
    c = re.sub(r"[.\s]", "", v)
    return c.zfill(digitos) if digitos and digitos - len(c) == 1 and digitos == 8 else c


def estado(pais, m, arancel):
    if m in (0.2, "0.2", "20%", "(20%)", MAS):
        return "20", "con preferencia"
    if m in NO:
        return "", "no ofrecida"
    if m in LIBRE:
        return "", "ya libre de arancel"
    assert pais == "indonesia" and m == "", (pais, m)
    return "", "ya libre de arancel" if arancel == "0" else "sin margen en la lista"


def planilla(carpeta, pais):
    hoja, inicio, col, digitos, _ = PLANILLAS[pais]
    s = xlrd.open_workbook(carpeta / f"{pais}.xls").sheet_by_name(hoja)
    filas, abierta = [], False
    for r in range(inicio, s.nrows):
        cod, des, ara, mar = (s.cell_value(r, c) for c in col)
        mar = limpio(mar) if isinstance(mar, str) else mar
        if ara == "" and mar == "":
            # la descripción de Indonesia sigue en los renglones de abajo, hasta uno vacío
            if pais == "indonesia" and abierta and cod == "" and limpio(des) and not re.match(r"\s*-", des):
                filas[-1][1] += " " + limpio(des)
            else:
                abierta = False
            continue
        if pais == "malasia" and cod == "" and des == "":   # renglón 57 de la planilla: arancel 0, sin código ni descripción
            continue
        c = codigo(cod, digitos)
        assert re.fullmatch(r"\d{4,10}", c), (pais, r, cod)
        a = numero(ara * (100 if pais == "india" else 1)) if isinstance(ara, float) else limpio(ara).replace(",", ".") if re.fullmatch(r"\d+,\d+", limpio(ara)) else limpio(ara)
        a = "0" if a in ("Libre", "Free") else a
        filas.append([c, limpio(des), a, *estado(pais, mar, a)])
        abierta = True
    d = pd.DataFrame(filas, columns=["CODIGO", "DESCRIPCION", "ARANCEL_BASE", "MARGEN_PREFERENCIA_PCT", "ESTADO"])
    return d


def partidas(sa):
    p = leer(DATOS / "partidas_es.csv")
    return dict(p[p.SA == sa][["CODIGO", "DESCRIPCION"]].itertuples(index=False))


def main(carpeta):
    (DATOS / "tablas").mkdir(parents=True, exist_ok=True)
    es = {v: partidas(v) for v in ("2002", "2007")}
    total = 0
    for pais, (*_, sa) in PLANILLAS.items():
        d = planilla(carpeta, pais)
        d.insert(2, "RUBRO_ES", [rubro(es[sa], c) for c in d.CODIGO])
        n = (d.ESTADO == "con preferencia").sum()
        total += n
        print(pais, len(d), "líneas;", n, "con preferencia; repetidos:", d.CODIGO.duplicated().sum(), "; sin rubro:", d.RUBRO_ES.eq("").sum(),
              "; largos:", dict(d.CODIGO.str.len().value_counts()), dict(d.ESTADO.value_counts()))
        d.to_csv(DATOS / "tablas" / f"ronda_sao_paulo_{pais}.csv", index=False, encoding="utf-8-sig")
    print("total con preferencia:", total)


if __name__ == "__main__":
    main(Path(sys.argv[1]))

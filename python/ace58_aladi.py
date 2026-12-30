"""ACE 58: preferencia que registra la ALADI para cada producto entre Paraguay y Perú.

Fuente: consolidado de preferencias otorgadas (aam.aladi.org/accesoamercados/consolidado-de-preferencias-otorgadas-y-recibidas),
planillas PEROTOR*.xls y PAROTOR*.xls pasadas a .xlsx. Escribe python/datos/ace58/preferencias_aladi.csv, que
ace58_listas.py une a la tabla de preferencias. Es un registro informativo: no reemplaza el texto del Acuerdo.

Uso: python python/ace58_aladi.py <carpeta con los .xlsx>
"""
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import openpyxl
import pandas as pd

import csv_a_excel

SALIDA = Path(__file__).resolve().parent / "datos" / "ace58" / "preferencias_aladi.csv"
PARES = {"PEROTOR": ("Perú", "Paraguay"), "PAROTOR": ("Paraguay", "Perú")}
# Un código puede tener una segunda fila, sin código, acuerdo ni país: es otra preferencia para una parte del producto.
SEGUNDAS = {("Perú", "10059020", "95"), ("Paraguay", "61113000", "44"), ("Paraguay", "61130000", "44")}
CHOMPAS = "CHOMPASSACOS O SWEATERS DE FIBRAS ACRILICAS DE PUNTO NO ELASTICO Y SINCAUCHUTAR"  # así viene en la planilla


def observacion(t):
    """Observación sin el cronograma año por año, que ya está en nuestras tablas."""
    t = str(t or "").strip().replace("Cupo anual: 60.000 toneladas\nMaíz amarillo duro", "Maíz amarillo duro. Cupo anual: 60.000 toneladas").replace(CHOMPAS, "Chompas, sacos o sweaters de fibras acrílicas, de punto no elástico y sin cauchutar")
    t = re.sub(r"\d+ - Vigente (?:hasta el|a partir del) \d\d/\d\d/\d{4}", " ", t)
    t = re.sub(r"\s+", " ", t.replace("*", " ")).strip()
    for a, b in (("aplicahasta", "aplica hasta"), ("RequisitosEspecíficos", "Requisitos Específicos"), ("LiberaciónComercial", "Liberación Comercial")):
        t = t.replace(a, b)  # la planilla corta la línea sin espacio
    return t.rstrip(".")


def leer(ruta):
    otorga, recibe = PARES[ruta.name[:7]]
    hoja = next(h for h in openpyxl.load_workbook(ruta, read_only=True) if h.title.strip() == "Naladisa 1996")
    filas, codigo = [], ""
    for f in hoja.iter_rows(values_only=True):
        if any(f[:4]):  # empieza otro producto, acuerdo o país
            codigo = str(f[0]).strip() if f[2] == "AAP.CE N° 58" and str(f[3]).strip() == recibe else ""
        if codigo and f[4] not in (None, ""):
            filas.append({"NALADISA_96": codigo, "OTORGANTE": otorga, "PREFERENCIA_PCT": f"{float(f[4]):g}",
                          "OBSERVACION": observacion(f[6]), "FUENTE": f"ALADI, consolidado de preferencias, {ruta.stem}.xls"})
    return filas


def main(carpeta):
    rutas = sorted(r for r in Path(carpeta).glob("*.xlsx") if r.name[:7] in PARES)
    with ProcessPoolExecutor(4) as ex:
        filas = [f for parte in ex.map(leer, rutas) for f in parte]
    d = pd.DataFrame(filas).sort_values(["OTORGANTE", "NALADISA_96", "PREFERENCIA_PCT"], kind="stable")
    assert d.groupby("OTORGANTE").NALADISA_96.nunique().eq(6524).all()
    dobles = d[d.duplicated(["OTORGANTE", "NALADISA_96"], keep=False) & (d.PREFERENCIA_PCT != "100")]
    assert set(zip(dobles.OTORGANTE, dobles.NALADISA_96, dobles.PREFERENCIA_PCT)) == SEGUNDAS and len(d) == 13051
    d.to_csv(SALIDA, index=False, encoding="utf-8-sig", lineterminator="\n")
    csv_a_excel.convertir(SALIDA)


if __name__ == "__main__":
    main(sys.argv[1])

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
# La planilla trae una sola fila para 1005.90.20 («Los demás»). La otra sale de la consulta en línea por otorgante.
MAIZ = {"NALADISA_96": "10059020", "OTORGANTE": "Perú", "PREFERENCIA_PCT": "95", "OBSERVACION": "Maíz amarillo duro. Cupo anual: 60.000 toneladas",
        "FUENTE": "ALADI, consulta de acuerdos por otorgante, 23/12/2026"}


def observacion(t):
    """Observación sin el cronograma año por año, que ya está en nuestras tablas."""
    t = re.sub(r"\d+ - Vigente (?:hasta el|a partir del) \d\d/\d\d/\d{4}", " ", str(t or ""))
    t = re.sub(r"\s+", " ", t.replace("*", " ")).strip()
    for a, b in (("aplicahasta", "aplica hasta"), ("RequisitosEspecíficos", "Requisitos Específicos"), ("LiberaciónComercial", "Liberación Comercial")):
        t = t.replace(a, b)  # la planilla corta la línea sin espacio
    return t.rstrip(".")


def leer(ruta):
    otorga, recibe = PARES[ruta.name[:7]]
    hoja = next(h for h in openpyxl.load_workbook(ruta, read_only=True) if h.title.strip() == "Naladisa 1996")
    return [{"NALADISA_96": str(f[0]).strip(), "OTORGANTE": otorga, "PREFERENCIA_PCT": f"{float(f[4]):g}",
             "OBSERVACION": observacion(f[6]), "FUENTE": f"ALADI, consolidado de preferencias, {ruta.stem}.xls"}
            for f in hoja.iter_rows(values_only=True) if f[2] == "AAP.CE N° 58" and str(f[3]).strip() == recibe]


def main(carpeta):
    rutas = sorted(r for r in Path(carpeta).glob("*.xlsx") if r.name[:7] in PARES)
    with ProcessPoolExecutor(4) as ex:
        filas = [f for parte in ex.map(leer, rutas) for f in parte]
    d = pd.DataFrame(filas + [MAIZ]).sort_values(["OTORGANTE", "NALADISA_96", "PREFERENCIA_PCT"], kind="stable")
    assert d.groupby("OTORGANTE").NALADISA_96.nunique().eq(6524).all()
    d.to_csv(SALIDA, index=False, encoding="utf-8-sig", lineterminator="\n")
    csv_a_excel.convertir(SALIDA)


if __name__ == "__main__":
    main(sys.argv[1])

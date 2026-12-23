"""ACE 58: preferencias vigentes que la aduana de Perú (SUNAT) registra para Paraguay, con el arancel general.

Fuente: catálogos de la SUNAT (www.aduanet.gob.pe/ol-ad-tg/ServletTGConsultaTablas), tablas ALADLIBE (convenio 358,
el ACE 58) y NANDTASA (tasas). La tabla no trae fila vigente para todos los productos con 100% en el Acuerdo:
que falte la fila no quiere decir que no haya preferencia.

Uso: python python/ace58_sunat.py <carpeta con ALADLIBE.zip y NANDTASA.zip> <fecha AAAAMMDD>
"""
import io
import sys
import zipfile
from pathlib import Path

import pandas as pd

import csv_a_excel

SALIDA = Path(__file__).resolve().parents[1] / "docs" / "ace58" / "tablas" / "sunat_preferencias_para_paraguay.csv"


def filas(ruta):
    with zipfile.ZipFile(ruta) as z, z.open(z.namelist()[0]) as f:
        for linea in io.TextIOWrapper(f, encoding="latin1", newline="\n"):
            yield [x.strip() for x in linea.rstrip("\r\n").split("\t")]


def fecha(t):
    return f"{t[6:8]}/{t[4:6]}/{t[:4]}" if len(t) == 8 else ""


def main(carpeta, hoy):
    carpeta, hoy = Path(carpeta), int(hoy)
    rige = lambda desde, hasta: int(desde or 0) <= hoy <= int(hasta or 0)
    tasas = {}
    for r in filas(carpeta / "NANDTASA.zip"):
        if len(r) > 12 and r[0].isdigit() and rige(r[8], r[9]):
            tasas.setdefault(r[0].zfill(10), set()).add(float(r[1]))
    out = []
    for r in filas(carpeta / "ALADLIBE.zip"):
        if r[1] == "358" and r[3] == "PY" and rige(r[13], r[14]):
            nac = r[5].zfill(10)
            out.append([r[4].zfill(8), nac, f"{float(r[10]):g}", fecha(r[13]), "sí" if r[15] == "S" else "no",
                        " | ".join(f"{t:g}" for t in sorted(tasas.get(nac, []))), "" if r[12] == "0" else r[12]])
    d = pd.DataFrame(out, columns=["NALADISA_96", "SUBPARTIDA_NACIONAL", "PREFERENCIA_PCT", "DESDE", "MARCA_CUPO", "ARANCEL_GENERAL_PCT",
                                   "OBSERVACION"]).drop_duplicates().sort_values(["NALADISA_96", "SUBPARTIDA_NACIONAL"], kind="stable")
    d.to_csv(SALIDA, index=False, encoding="utf-8-sig", lineterminator="\n")
    csv_a_excel.convertir(SALIDA)
    print(len(d), "filas |", d.NALADISA_96.nunique(), "NALADISA |", d.PREFERENCIA_PCT.value_counts().to_dict(), "| cupo", d.MARCA_CUPO.value_counts().to_dict(),
          "| sin tasa", (d.ARANCEL_GENERAL_PCT == "").sum())


if __name__ == "__main__":
    main(*sys.argv[1:])

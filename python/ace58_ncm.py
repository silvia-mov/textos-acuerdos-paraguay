"""ACE 58: correspondencia entre la NALADISA 1996 del Acuerdo y la NCM actual (referencia analítica, no legal).

Pasos: NALADISA 96 -> subpartida SA 1996 (6 dígitos) -> SA 2002 -> NCM de enero de 2002 -> NCM más reciente.
- SA 1996-2002: tabla de correlación de la División de Estadística de Naciones Unidas (python/datos/ace58/
  sa2002_sa1996_onu.csv, de unstats.un.org/unsd/trade/conversions). Marca con «ex» las coincidencias parciales;
  también son parciales los códigos de la NCM que después se dividieron o cambiaron de forma compleja.
- NCM 2002-actual: datos/mapeo_2002_2026.csv de github.com/silvia-mov/nomenclaturas-y-correlaciones-del-mercosur
Los dos últimos dígitos de la NALADISA no se pueden seguir: la correspondencia es por subpartida de 6 dígitos.

Uso: python python/ace58_ncm.py <repo_nomenclaturas>
"""
import sys
from pathlib import Path

import pandas as pd

from ace58_listas import TABLAS, guardar

ONU = Path(__file__).resolve().parent / "datos" / "ace58" / "sa2002_sa1996_onu.csv"
LADOS = {"PERU_A_PARAGUAY": "PERU", "PARAGUAY_A_PERU": "PARAGUAY"}


def main(repo):
    datos = Path(repo) / "datos"
    version = pd.read_csv(datos / "versiones.csv", dtype=str).version.iloc[-1]
    ncm = pd.read_csv(datos / "listas" / f"{version.lower()}.csv", dtype=str).fillna("")
    m = pd.read_csv(datos / "mapeo_2002_2026.csv", dtype=str).fillna("")
    assert set(m.version_final) - {""} == {version}, "el mapeo no llega a la última versión"
    m = m[(m.valido_desde == "NCM_2002_1") & (m.codigo_final != "")]
    sa = pd.read_csv(ONU, dtype=str, encoding="utf-8-sig").fillna("")
    sa.columns = ["sa02", "parcial", "sa96", "relacion"]
    p = pd.read_csv(TABLAS / "preferencias_paraguay_peru.csv", dtype=str, encoding="utf-8-sig").fillna("")
    p["sa96"] = p.NALADISA_96.str[:6]
    pares = (p[["NALADISA_96", "sa96"]].merge(sa, on="sa96")
             .merge(m.assign(sa02=m.codigo.str[:6])[["sa02", "codigo_final", "tipo_cambio"]], on="sa02")
             .assign(parcial=lambda x: x.parcial.where(~x.tipo_cambio.isin(["se divide", "complejo"]), "sí"))
             [["NALADISA_96", "codigo_final", "parcial"]].sort_values("parcial")
             .drop_duplicates(["NALADISA_96", "codigo_final"]))
    pares = pares[pares.codigo_final.isin(set(ncm.ncm))]
    pn, pc = (set(pares.loc[pares.parcial != "", k]) for k in ("NALADISA_96", "codigo_final"))
    gn, gc = pares.groupby("NALADISA_96").codigo_final.agg(list), pares.groupby("codigo_final").NALADISA_96.agg(list)

    def tipo(a, vecinos, vuelta, origen):
        if a not in vecinos.index:
            return "sin correspondencia encontrada"
        muchos, compartido = len(vecinos[a]) > 1, any(len(vuelta[b]) > 1 for b in vecinos[a])
        x, y = (muchos, compartido) if origen else (compartido, muchos)
        return f"{'muchos' if y else 'uno'} a {'muchos' if x else 'uno'}"

    c = p[["NALADISA_96", "DESCRIPCION"]].copy()
    c["TIPO"] = [tipo(a, gn, gc, True) for a in c.NALADISA_96]
    c["COINCIDENCIA_PARCIAL"] = ["sí" if a in pn else "" for a in c.NALADISA_96]
    c["CANTIDAD_NCM"] = [len(gn.get(a, [])) for a in c.NALADISA_96]
    c["CODIGOS_NCM"] = [" ".join(sorted(gn.get(a, []))) for a in c.NALADISA_96]
    c["VERSION_NCM"] = version
    guardar(c, "correlacion_naladisa96_ncm")

    q = p.set_index("NALADISA_96")
    out = []
    for r in ncm.itertuples():
        nal = sorted(gc.get(r.ncm, []))
        f = {"NCM": r.ncm, "DESCRIPCION_NCM": r.descripcion.lstrip("- "), "TIPO": tipo(r.ncm, gc, gn, False),
             "COINCIDENCIA_PARCIAL": "sí" if r.ncm in pc else "", "CANTIDAD_NALADISA_96": len(nal), "CODIGOS_NALADISA_96": " ".join(nal)}
        for lado, pre in LADOS.items():
            t = q.loc[nal, f"{pre}_TRATAMIENTO"].value_counts() if nal else pd.Series(dtype=int)
            f[f"{lado}_TRATAMIENTO"] = "Sin correspondencia encontrada" if t.empty else t.index[0] if len(t) == 1 else "Tratamiento mixto"
            f[f"{lado}_DETALLE"] = "; ".join(f"{k}: {n}" for k, n in t.items())
            cr = sorted(set(q.loc[nal, f"{pre}_CRONOGRAMA"])) if nal else []
            f[f"{lado}_CRONOGRAMAS"] = " | ".join(cr)
            al = q.loc[nal, f"{pre}_ALADI_PREFERENCIA"].value_counts() if nal else pd.Series(dtype=int)
            f[f"{lado}_ALADI"] = al.index[0] if len(al) == 1 else " | ".join(f"{k}: {n}" for k, n in al.items())
        f["VERSION_NCM"] = version
        out.append(f)
    d = pd.DataFrame(out)
    guardar(d, "preferencias_por_ncm")
    print(version, "| NALADISA:", c.TIPO.value_counts().to_dict(), "| NCM:", d.TIPO.value_counts().to_dict())
    for lado in LADOS:
        print(lado, d[f"{lado}_TRATAMIENTO"].value_counts().to_dict())


if __name__ == "__main__":
    main(*sys.argv[1:])

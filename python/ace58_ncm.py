"""ACE 58: correspondencia entre la NALADISA 1996 del Acuerdo y la NCM actual (referencia analítica, no legal).

Fuente: datos/naladisa/naladisa_a_ncm_2026.csv de github.com/silvia-mov/nomenclaturas-y-correlaciones-del-mercosur, que sigue
cada código de 8 dígitos por las tablas de la ALADI (1996 a 2022) y el puente de 2022 con la NCM.
Se conservan todos los destinos. Quedan marcados «a confirmar» los que salen de una sola ruta (confirmado_otra_ruta = no) y los
que ese repositorio llama «posible». Los seis códigos de la partida 85.24 de la NCM (módulos de pantalla plana, creados en 2022)
no tienen antecedente en esa tabla: quedan sin correspondencia.

Uso: python python/ace58_ncm.py <repo_nomenclaturas>
"""
import sys
from pathlib import Path

import pandas as pd

from ace58_listas import TABLAS, guardar

LADOS = {"PERU_A_PARAGUAY": "PERU", "PARAGUAY_A_PERU": "PARAGUAY"}


def main(repo):
    datos = Path(repo) / "datos"
    version = pd.read_csv(datos / "versiones.csv", dtype=str).version.iloc[-1]
    ncm = pd.read_csv(datos / "listas" / f"{version.lower()}.csv", dtype=str).fillna("")
    n = pd.read_csv(datos / "naladisa" / "naladisa_a_ncm_2026.csv", dtype=str).fillna("")
    n = n[(n.version_naladisa == "1996") & (n.codigo_ncm != "")].rename(columns={"codigo_naladisa": "NALADISA_96", "codigo_ncm": "codigo_final"})
    assert set(n.version_ncm) == {version}, "la tabla no llega a la última versión"
    p = pd.read_csv(TABLAS / "preferencias_paraguay_peru.csv", dtype=str, encoding="utf-8-sig").fillna("")
    n["dudoso"] = (n.confirmado_otra_ruta == "no") | (n.vinculo == "posible")
    pares = p[["NALADISA_96"]].merge(n, on="NALADISA_96")
    assert pares.codigo_final.isin(set(ncm.ncm)).all() and not pares.duplicated(["NALADISA_96", "codigo_final"]).any()
    gn, gc = pares.groupby("NALADISA_96").codigo_final.agg(list), pares.groupby("codigo_final").NALADISA_96.agg(list)
    dudas = pares[pares.dudoso]
    dn, dc = dudas.groupby("NALADISA_96").codigo_final.agg(sorted), dudas.groupby("codigo_final").NALADISA_96.agg(sorted)

    def tipo(a, vecinos, vuelta, origen):
        if a not in vecinos.index:
            return "sin correspondencia encontrada"
        muchos, compartido = len(vecinos[a]) > 1, any(len(vuelta[b]) > 1 for b in vecinos[a])
        x, y = (muchos, compartido) if origen else (compartido, muchos)
        return f"{'muchos' if y else 'uno'} a {'muchos' if x else 'uno'}"

    c = p[["NALADISA_96", "DESCRIPCION"]].copy()
    c["TIPO"] = [tipo(a, gn, gc, True) for a in c.NALADISA_96]
    c["COINCIDENCIA_PARCIAL"] = ["sí" if len(gn.get(a, [])) > 1 else "" for a in c.NALADISA_96]
    c["CANTIDAD_NCM"] = [len(gn.get(a, [])) for a in c.NALADISA_96]
    c["CODIGOS_NCM"] = [" ".join(sorted(gn.get(a, []))) for a in c.NALADISA_96]
    c["NCM_A_CONFIRMAR"] = [" ".join(dn.get(a, [])) for a in c.NALADISA_96]
    c["VERSION_NCM"] = version
    guardar(c, "correlacion_naladisa96_ncm")

    q = p.set_index("NALADISA_96")
    out = []
    for r in ncm.itertuples():
        nal = sorted(gc.get(r.ncm, []))
        f = {"NCM": r.ncm, "DESCRIPCION_NCM": r.descripcion.lstrip("- "), "TIPO": tipo(r.ncm, gc, gn, False),
             "COINCIDENCIA_PARCIAL": "sí" if len(nal) > 1 or any(len(gn[a]) > 1 for a in nal) else "",
             "CANTIDAD_NALADISA_96": len(nal), "CODIGOS_NALADISA_96": " ".join(nal), "NALADISA_96_A_CONFIRMAR": " ".join(dc.get(r.ncm, []))}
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

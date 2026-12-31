"""Arma docs/taiwan: Acuerdo de Cooperación Económica Paraguay–Taiwán (Ley N° 5.932/2017), las Decisiones N° 1 a 8 y la tabla de productos.
Los datos están en python/datos/taiwan (ver revision_comun.py). Uso: python python/taiwan_armar.py"""
import re

from revision_comun import RAIZ, aplicar, guardar_preferencias, leer

if __name__ == "__main__":
    (RAIZ / "docs" / "taiwan" / "textos").mkdir(parents=True, exist_ok=True)
    aplicar("taiwan")
    d = leer(RAIZ / "docs" / "taiwan" / "tablas" / "productos_del_acuerdo.csv")
    assert len(d) == 154
    detalle = lambda r: ". ".join(x for x in (
        r.DOCUMENTO + (f", desde el {r.VIGENCIA}" if "/" in r.VIGENCIA else ""),
        "Tiene que ser enteramente obtenido en Paraguay" if r.REGLA_DE_ORIGEN_ESPECIAL else "",
        f"NCM de 2025 según el MIC: {r.NCM_2025_SEGUN_EL_MIC}" if r.NCM_2025_SEGUN_EL_MIC not in ("", r.CODIGO) else "", r.OBSERVACION.rstrip(".")) if x) + "."
    # Otros códigos con los que también se encuentra el producto: la NCM de 2025 y los que nombra la observación.
    otros = lambda r: sorted({c for c in re.findall(r"\d{4}\.\d{2}(?:\.\d{2})?", r.NCM_2025_SEGUN_EL_MIC) +
                              re.findall(r"\b(?:\d{4}\.\d{2}\.\d{2}|\d{8})\b", r.OBSERVACION)} - {r.CODIGO})
    guardar_preferencias("taiwan", [[r.CODIGO, r.DESCRIPCION, int(r.QUIEN_APLICA_EL_ARANCEL == "Paraguay"), r.ARANCEL_SEGUN_EL_TEXTO, detalle(r), otros(r)]
                                    for r in d.itertuples()])

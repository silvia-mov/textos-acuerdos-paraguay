"""Arma docs/taiwan: Acuerdo de Cooperación Económica Paraguay–Taiwán (Ley N° 5.932/2017), las Decisiones N° 1 a 8 y la tabla de productos.
Los datos están en python/datos/taiwan (ver revision_comun.py). Uso: python python/taiwan_armar.py"""
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer

if __name__ == "__main__":
    (RAIZ / "docs" / "taiwan" / "textos").mkdir(parents=True, exist_ok=True)
    aplicar("taiwan")
    d = leer(RAIZ / "docs" / "taiwan" / "tablas" / "productos_del_acuerdo.csv")
    assert len(d) == 154
    detalle = lambda r: ". ".join(x for x in (
        r.DOCUMENTO + (f", desde el {r.VIGENCIA}" if "/" in r.VIGENCIA else ""),
        "Tiene que ser enteramente obtenido en Paraguay" if r.REGLA_DE_ORIGEN_ESPECIAL else "", r.OBSERVACION.rstrip(".")) if x) + "."
    guardar_preferencias("taiwan", [[r.CODIGO, r.DESCRIPCION, int(r.QUIEN_APLICA_EL_ARANCEL == "Paraguay"), r.ARANCEL_SEGUN_EL_TEXTO, detalle(r)]
                                    for r in d.itertuples()])

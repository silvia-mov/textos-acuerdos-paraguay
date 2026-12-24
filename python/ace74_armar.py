"""Arma docs/ace74: Acuerdo de Complementación Económica N° 74, Brasil–Paraguay (sector automotor), y su lista de 734 productos.
Los datos están en python/datos/ace74 (ver revision_comun.py). Uso: python python/ace74_armar.py"""
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer

if __name__ == "__main__":
    (RAIZ / "docs" / "ace74" / "textos").mkdir(parents=True, exist_ok=True)
    aplicar("ace74")
    d = leer(RAIZ / "docs" / "ace74" / "tablas" / "productos_ace_74.csv")
    assert len(d) == 734 and d.CODIGO_NCM_2017.is_unique
    guardar_preferencias("ace74", [[c, x + (f" ({o.rstrip('.')})" if o else ""), 0, g, a, q] for c, x, o, g, a, q in
                                   zip(d.CODIGO_NCM_2017, d.DESCRIPCION, d.OBSERVACION, d.GRUPO, d.ARANCEL_BASE_PARAGUAY, d.REQUISITO_DE_ORIGEN)])

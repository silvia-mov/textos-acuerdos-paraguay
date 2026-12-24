"""Arma docs/ace13: Acuerdo de Complementación Económica N° 13, Argentina–Paraguay, y la lista de 653 productos de su acuerdo automotor.
Los datos están en python/datos/ace13 (ver revision_comun.py). Uso: python python/ace13_armar.py"""
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer

if __name__ == "__main__":
    (RAIZ / "docs" / "ace13" / "textos").mkdir(parents=True, exist_ok=True)
    aplicar("ace13")
    d = leer(RAIZ / "docs" / "ace13" / "tablas" / "productos_ace_13.csv")
    assert len(d) == 653 and d.CODIGO_NCM_2017.is_unique
    guardar_preferencias("ace13", [[c, x + (f" ({o})" if o else ""), 0, g, q] for c, x, o, g, q in
                                   zip(d.CODIGO_NCM_2017, d.DESCRIPCION, d.OBSERVACION, d.GRUPO, d.REQUISITO_DE_ORIGEN)])

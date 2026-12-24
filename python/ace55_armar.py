"""Arma docs/ace55: Acuerdo de Complementación Económica N° 55, MERCOSUR–México (sector automotor).
Los datos están en python/datos/ace55 (ver revision_comun.py). Uso: python python/ace55_armar.py"""
from revision_comun import RAIZ, aplicar, leer

if __name__ == "__main__":
    (RAIZ / "docs" / "ace55" / "textos").mkdir(parents=True, exist_ok=True)
    aplicar("ace55")
    assert len(leer(RAIZ / "docs" / "ace55" / "tablas" / "productos_anexo_i_ace_55.csv")) == 51

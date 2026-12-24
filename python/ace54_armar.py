"""Arma docs/ace54: Acuerdo de Complementación Económica N° 54, MERCOSUR–México (acuerdo marco, sin listas).
Los datos están en python/datos/ace54 (ver revision_comun.py). Uso: python python/ace54_armar.py"""
from revision_comun import RAIZ, aplicar

if __name__ == "__main__":
    (RAIZ / "docs" / "ace54" / "textos").mkdir(parents=True, exist_ok=True)
    aplicar("ace54")

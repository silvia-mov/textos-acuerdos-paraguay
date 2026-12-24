"""Arma docs/ace18: Acuerdo de Complementación Económica N° 18 (Argentina, Brasil, Paraguay y Uruguay).
Los datos están en python/datos/ace18 (ver revision_comun.py). Uso: python python/ace18_armar.py"""
from revision_comun import RAIZ, aplicar, leer

if __name__ == "__main__":
    (RAIZ / "docs" / "ace18" / "textos").mkdir(parents=True, exist_ok=True)
    aplicar("ace18")
    tablas = RAIZ / "docs" / "ace18" / "tablas"
    assert len(leer(tablas / "requisitos_especificos_de_origen_ncm_2022.csv")) == 585
    assert len(leer(tablas / "protocolos_ace_18.csv")) == 466

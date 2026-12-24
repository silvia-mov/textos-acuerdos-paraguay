"""Arma docs/ace76: Acuerdo de Complementación Económica N° 76, MERCOSUR–Panamá (acuerdo marco, sin listas), y las dos adhesiones de Panamá
que sí dan preferencias con Paraguay (AR.AM N° 3 y AR.PAR N° 4). Los datos están en python/datos/ace76 (ver revision_comun.py).
Uso: python python/ace76_armar.py"""
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer

if __name__ == "__main__":
    (RAIZ / "docs" / "ace76" / "textos").mkdir(parents=True, exist_ok=True)
    aplicar("ace76")
    d = leer(RAIZ / "docs" / "ace76" / "tablas" / "panama_libera_a_paraguay_ar_am_3.csv")
    guardar_preferencias("ace76", [[f"{c[:4]}.{c[4:6]}.{c[6:]}", x + (f" ({o})" if o else ""), 0, "100%"]
                                   for c, x, o in zip(d.NALADISA_2007, d.DESCRIPCION, d.OBSERVACION)])

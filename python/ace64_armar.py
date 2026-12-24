"""Arma docs/ace64: Acuerdo de Alcance Parcial entre Venezuela y Paraguay (AAP.CE N° 64) y su lista de productos.
Los datos están en python/datos/ace64 (ver revision_comun.py). Uso: python python/ace64_armar.py"""
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer


def punto(c):
    return ".".join(x for x in (c[:4], c[4:6], c[6:8], c[8:]) if x)


if __name__ == "__main__":
    (RAIZ / "docs" / "ace64" / "textos").mkdir(parents=True, exist_ok=True)
    aplicar("ace64")
    d = leer(RAIZ / "docs" / "ace64" / "tablas" / "venezuela_a_paraguay_ace_64.csv")
    guardar_preferencias("ace64", [[punto(c), x, 0, q, punto(v)] for c, v, x, q in zip(d.NALADISA_96, d.CODIGO_VENEZUELA, d.DESCRIPCION, d.QUE_PREVE_LA_LISTA)])

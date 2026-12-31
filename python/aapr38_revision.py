"""Página del AAP.R N° 38 (México–Paraguay): copia los textos y las tablas de python/datos/aapr38 a docs/aapr38 y arma el buscador.
Los datos están en python/datos/aapr38/ (ver revision_comun.py).

    python python/aapr38_revision.py
"""
import json

from revision_comun import RAIZ, aplicar, leer

# el número de cada lista es el que usa el buscador (python/paginas.py)
LISTAS = [("mexico_a_paraguay_tarifa_2022.csv", "FRACCION_TIGIE_2022", "DESCRIPCION"),
          ("mexico_a_paraguay_naladisa_1993.csv", "NALADISA_1993", "PRODUCTO"),
          ("paraguay_a_mexico_naladisa_1993.csv", "NALADISA_1993", "PRODUCTO")]


def preferencias():
    """preferencias.json: [rubros, filas], y cada fila es [código, número de rubro, producto, observaciones, lista, preferencia]."""
    rubros, filas = {}, []
    for n, (tabla, codigo, producto) in enumerate(LISTAS):
        d = leer(RAIZ / "docs" / "aapr38" / "tablas" / tabla)
        assert d[codigo].str.fullmatch(r"\d{8}").all() and d.PREFERENCIA_PCT.str.fullmatch(r"\d+(,\d+)?").all()
        for c, r, x, o, p in zip(d[codigo], d.RUBRO, d[producto], d.OBSERVACIONES, d.PREFERENCIA_PCT):
            if x.rstrip(". ").lower() == r.split(" › ")[-1].lower():  # el producto ya es el último título del rubro
                x = ""
            filas.append((f"{c[:4]}.{c[4:6]}.{c[6:]}", rubros.setdefault(r, len(rubros)), x, o, n, p))
    filas.sort(key=lambda f: (f[0], f[4]))
    (RAIZ / "docs" / "aapr38" / "preferencias.json").write_text(
        json.dumps([list(rubros), filas], ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("buscador:", len(filas), "filas y", len(rubros), "rubros")


if __name__ == "__main__":
    aplicar("aapr38")
    preferencias()

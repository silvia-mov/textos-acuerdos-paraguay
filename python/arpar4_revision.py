"""Página del AR.PAR N° 4 (Preferencia Arancelaria Regional de la ALADI): copia los textos y las tablas de python/datos/arpar4 a docs/arpar4 y arma el buscador.
Los datos están en python/datos/arpar4/ (ver revision_comun.py).

    python python/arpar4_revision.py
"""
import json

from revision_comun import RAIZ, aplicar, leer

# el orden es el que usa el buscador (python/paginas.py): la posición de cada país en la marca de excepciones
PAISES = ["ARGENTINA", "BRASIL", "MEXICO", "CHILE", "COLOMBIA", "CUBA", "PANAMA", "URUGUAY", "VENEZUELA", "BOLIVIA", "ECUADOR", "PERU", "PARAGUAY"]


def preferencias():
    """preferencias.json: [rubros, filas], y cada fila es [código, número de rubro, producto, posiciones de los países que lo exceptúan]."""
    d = leer(RAIZ / "docs" / "arpar4" / "tablas" / "excepciones_13_paises.csv")
    assert d.NALADI_NCCA.str.fullmatch(r"\d{7}").all() and d.NALADI_NCCA.is_unique and d[PAISES].isin(["", "sí"]).all().all()
    rubros, filas = {}, []
    for r in d.to_dict("records"):
        c, x = r["NALADI_NCCA"], r["PRODUCTO"]
        if x.rstrip(". ").lower() == r["RUBRO"].split(" › ")[-1].lower():  # el producto ya es el último título del rubro
            x = ""
        filas.append((f"{c[:2]}.{c[2:4]}.{c[4]}.{c[5:]}", rubros.setdefault(r["RUBRO"], len(rubros)), x, [i for i, p in enumerate(PAISES) if r[p]]))
    (RAIZ / "docs" / "arpar4" / "preferencias.json").write_text(
        json.dumps([list(rubros), filas], ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("buscador:", len(filas), "filas y", len(rubros), "rubros")


if __name__ == "__main__":
    aplicar("arpar4")
    preferencias()

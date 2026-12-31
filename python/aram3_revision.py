"""Página del AR.AM N° 3 (apertura de mercados en favor de Paraguay, ALADI): copia los textos y las tablas de python/datos/aram3 a docs/aram3 y arma el buscador.
Los datos están en python/datos/aram3/ (ver revision_comun.py).

    python python/aram3_revision.py
"""
import json

from revision_comun import RAIZ, aplicar, leer

# el orden es el que usa el buscador (python/paginas.py)
PAISES = ["Argentina", "Bolivia", "Brasil", "Chile", "Colombia", "Cuba", "Ecuador", "México", "Panamá", "Perú", "Uruguay", "Venezuela"]
VERSIONES = ["1996", "1993", "2007"]


def preferencias():
    """preferencias.json: [rubros, condiciones, filas]. Cada fila es [código, versión de la NALADISA, rubro, producto, [[país, condición o -1], ...]]."""
    d = leer(RAIZ / "docs" / "aram3" / "tablas" / "productos_12_paises.csv")
    assert set(d.PAIS) == set(PAISES) and not d.duplicated(["PAIS", "CODIGO"]).any()
    rubros, condiciones, filas = {}, {}, []
    for (c, v), g in d.groupby(["CODIGO", "NALADISA_VERSION"]):
        assert g.RUBRO.nunique() == 1 and g.DESCRIPCION.str.lower().nunique() == 1, c
        r = g.iloc[0]
        paises = sorted([PAISES.index(p), condiciones.setdefault(o, len(condiciones)) if o else -1] for p, o in zip(g.PAIS, g.OBSERVACION))
        filas.append((f"{c[:4]}.{c[4:6]}.{c[6:]}", VERSIONES.index(v), rubros.setdefault(r.RUBRO, len(rubros)), r.DESCRIPCION, paises))
    assert sum(len(f[4]) for f in filas) == len(d)
    (RAIZ / "docs" / "aram3" / "preferencias.json").write_text(
        json.dumps([list(rubros), list(condiciones), filas], ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("buscador:", len(filas), "filas,", len(rubros), "rubros y", len(condiciones), "condiciones")


if __name__ == "__main__":
    aplicar("aram3")
    preferencias()

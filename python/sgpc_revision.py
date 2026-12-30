"""Página del SGPC: copia los textos y las tablas de python/datos/sgpc a docs/sgpc y arma el buscador de productos.
Los datos están en python/datos/sgpc/ (ver revision_comun.py); las tablas de la Ronda de São Paulo salen de sgpc_armar.py.

    python python/sgpc_revision.py
"""
import json
import re

from revision_comun import RAIZ, aplicar, leer

# el número de cada lista es el que usa el buscador (python/paginas.py)
LISTAS = ["corea", "cuba", "egipto", "india", "indonesia", "malasia", "marruecos", "mercosur"]


def con_puntos(c):
    return ".".join(x for x in (c[:4], c[4:6], c[6:]) if x)


def preferencias():
    """preferencias.json: [rubros, filas], y cada fila es [código, número de rubro, descripción original, lista, arancel, margen, nota].
    Solo van las líneas con preferencia. La lista 8 es la del MERCOSUR aprobada con la adhesión."""
    t = RAIZ / "docs" / "sgpc" / "tablas"
    rubros, filas = {"": 0}, []
    for n, pais in enumerate(LISTAS):
        d = leer(t / f"ronda_sao_paulo_{pais}.csv")
        for r in d[d.ESTADO == "con preferencia"].itertuples():
            des = re.sub(r"^[\s–—-]+", "", r.DESCRIPCION)
            if des.lower().rstrip(".:; ") == r.RUBRO_ES.split(" › ")[-1].lower():   # no se repite el mismo nombre
                des = ""
            filas.append((con_puntos(r.CODIGO), rubros.setdefault(r.RUBRO_ES, len(rubros)), des, n, r.ARANCEL_BASE, r.MARGEN_PREFERENCIA_PCT))
    for r in leer(t / "mercosur_lista_vigente.csv").itertuples():
        filas.append((con_puntos(r.NCM_SA96), rubros.setdefault(r.PARTIDA_Y_SUBPARTIDA, len(rubros)), r.PRODUCTO, 8, r.ARANCEL_BASE_PCT, r.MARGEN_PREFERENCIA_PCT, r.NOTA))
    filas = sorted(dict.fromkeys(filas), key=lambda f: (f[0], f[3]))
    (RAIZ / "docs" / "sgpc" / "preferencias.json").write_text(
        json.dumps([list(rubros), filas], ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("buscador:", len(filas), "filas y", len(rubros), "rubros")


if __name__ == "__main__":
    aplicar("sgpc")
    preferencias()

"""Página del AAP.R N° 38 (México–Paraguay): copia los textos y las tablas de python/datos/aapr38 a docs/aapr38 y arma el buscador.
Los datos están en python/datos/aapr38/ (ver revision_comun.py).

    python python/aapr38_revision.py
"""
import json
import re

from revision_comun import RAIZ, aplicar, leer

# el número de cada lista es el que usa el buscador (python/paginas.py)
LISTAS = [("mexico_a_paraguay_tarifa_2022.csv", "FRACCION_TIGIE_2022", "DESCRIPCION"),
          ("mexico_a_paraguay_naladisa_1993.csv", "NALADISA_1993", "PRODUCTO"),
          ("paraguay_a_mexico_naladisa_1993.csv", "NALADISA_1993", "PRODUCTO")]


def observacion(planilla, firmada):
    """La observación que muestra el buscador. LISTA_FIRMADA está llena solo donde la planilla de la ALADI no dice lo mismo que la lista firmada en 1993."""
    if not firmada:
        return planilla
    if firmada == "Sin observación en la lista firmada":
        return f"ninguna en la lista firmada; la planilla de la ALADI dice «{planilla}»"
    if firmada == "Renglón no encontrado en la lista firmada":
        return (planilla + " " if planilla else "") + "(este renglón está en la planilla de la ALADI y no se encontró en la lista firmada)"
    if not planilla:
        return firmada + " (según la lista firmada; la planilla de la ALADI no trae aclaración)"
    p, f = (re.sub(r"\W", "", t) for t in (planilla, firmada))
    # si la lista firmada es más corta, se muestran las dos
    return firmada + (f" (según la lista firmada; la planilla de la ALADI dice «{planilla}»)" if p.startswith(f) else " (según la lista firmada)")


def preferencias():
    """preferencias.json: [rubros, filas], y cada fila es [código, número de rubro, producto, observaciones, lista, preferencia]."""
    rubros, filas = {}, []
    for n, (tabla, codigo, producto) in enumerate(LISTAS):
        d = leer(RAIZ / "docs" / "aapr38" / "tablas" / tabla)
        assert d[codigo].str.fullmatch(r"\d{8}").all() and d.PREFERENCIA_PCT.str.fullmatch(r"\d+(,\d+)?").all()
        obs = [observacion(*o) for o in zip(d.OBSERVACIONES, d.LISTA_FIRMADA)] if "LISTA_FIRMADA" in d else d.OBSERVACIONES
        for c, r, x, o, p in zip(d[codigo], d.RUBRO, d[producto], obs, d.PREFERENCIA_PCT):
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

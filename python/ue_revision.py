"""Revisión del Acuerdo Interino MERCOSUR–Unión Europea: textos y cronogramas tomados del Diario Oficial de la UE (L 2026/184, en español),
en lugar de los que se leían de los PDF por posición. Los datos están en python/datos/ue (ver revision_comun.py) y con las tablas se arma
el buscador de productos.

Lo llama ue_armar.py al final; también se puede correr solo:
    python python/ue_revision.py
"""
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer

TABLAS = RAIZ / "docs" / "ue" / "tablas"
PROPIAS = {"0/EP": "la parte en porcentaje se elimina desde el inicio; sigue el derecho específico",
           "7/EP": "la parte en porcentaje se elimina el 1 de enero del año 7; sigue el derecho específico",
           "10/EP": "la parte en porcentaje se elimina el 1 de enero del año 10; sigue el derecho específico",
           "FP30 %": "rebaja fija de 30% del arancel", "FP50 %": "rebaja fija de 50% del arancel",
           "50 %": "rebaja de 50% del arancel, que se completa en el año 4", "BA": "75 euros por tonelada",
           "15V": "sin rebaja hasta el año 6; después baja hasta cero el 1 de enero del año 15"}


def categoria(c):
    if c == "0":
        return "libre de arancel desde el inicio"
    if c == "E":
        return "excluido: sin rebaja"
    if c.isdigit():
        return f"baja hasta cero el 1 de enero del año {c}"
    return PROPIAS.get(c.replace("FP ", "FP"), f"regla propia, código {c} (cupo u otra condición): ver el Anexo 2-A")


def revisar():
    aplicar("ue")
    punto = lambda c: f"{c[:4]}.{c[4:6]}.{c[6:]}" if c[:8].isdigit() else c
    pct = lambda v: f"{v}%" if v.replace(",", "").replace(".", "").isdigit() else v
    d = leer(TABLAS / "apendice_2_A_1_cronograma_ue.csv")
    f = [[punto(r.NC), r.DESIGNACION, 0, pct(r.TIPO_BASICO), categoria(r.CATEGORIA) + (f". Nota: {r.NOTAS}" if r.NOTAS else "")] for r in d.itertuples()]
    d = leer(TABLAS / "apendice_2_A_2_cronograma_mercosur.csv")
    f += [[punto(r.NCM), r.DESCRIPCION, 1, pct(r.TIPO_BASICO_PARAGUAY), categoria(r.CATEGORIA) + (f". {r.OBSERVACIONES}" if r.OBSERVACIONES else "")]
          for r in d.itertuples()]
    guardar_preferencias("ue", f)


if __name__ == "__main__":
    revisar()

"""Revisión del acuerdo MERCOSUR–India: Anexos III a V con texto digital (ley de Uruguay) comprobado con la Ley N° 3.317/2007,
Acta de 2005, formulario del certificado de origen y buscador de productos. Los datos están en python/datos/india/ (ver revision_comun.py).

Lo llama india_armar.py al final; también se puede correr solo, sobre lo ya publicado:
    python python/india_revision.py
"""
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer

# Traducción de esta página, solo para el buscador: los tres productos con cupo propio de Paraguay
TRADUCCION = {"15071000": "aceite de soja en bruto", "08011110": "coco seco", "09093000": "semillas de comino"}
CUPO = {"15071000": "30.000 t por año", "08011110": "250 t por año", "09093000": "100 t por año"}


def revisar():
    aplicar("india")
    t = RAIZ / "docs" / "india" / "tablas"
    filas = []
    for sentido, tabla, codigo in ((0, "anexo_2_india_otorga_al_mercosur.csv", "HS_INDIA"), (1, "anexo_1_mercosur_otorga_a_india.csv", "NCM")):
        d = leer(t / tabla)
        for c, x, p, solo in zip(d[codigo], d.DESCRIPTION, d.MARGEN_PREFERENCIA_PCT, d.SOLO_PARAGUAY):
            filas.append([f"{c[:4]}.{c[4:6]}.{c[6:]}", x + (f" ({TRADUCCION[c]})" if solo else ""), sentido, p, CUPO[c] if solo else ""])
    assert sum(bool(f[4]) for f in filas) == len(CUPO)
    guardar_preferencias("india", filas)


if __name__ == "__main__":
    revisar()

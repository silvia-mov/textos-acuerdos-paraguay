"""Revisión del acuerdo MERCOSUR–India: Anexos III a V con texto digital (ley de Uruguay) comprobado con la Ley N° 3.317/2007,
Acta de 2005, formulario del certificado de origen y buscador de productos. A las dos listas les agrega la partida y la subpartida en
español (datos/india/partidas_es_sa2002.csv). Los datos están en python/datos/india/ (ver revision_comun.py).

Lo llama india_armar.py al final; también se puede correr solo, sobre lo ya publicado:
    python python/india_revision.py
"""
from csv_a_excel import convertir
from israel_revision import rubro
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer

CUPO = {"15071000": "30.000 t por año", "08011110": "250 t por año", "09093000": "100 t por año"}


def revisar():
    aplicar("india")
    t = RAIZ / "docs" / "india" / "tablas"
    filas = []
    partidas = {r.CODIGO: r.DESCRIPCION for r in leer(RAIZ / "python" / "datos" / "india" / "partidas_es_sa2002.csv").itertuples()}
    for sentido, tabla, codigo in ((0, "anexo_2_india_otorga_al_mercosur.csv", "HS_INDIA"), (1, "anexo_1_mercosur_otorga_a_india.csv", "NCM")):
        d = leer(t / tabla)
        d["RUBRO_ES"] = [rubro(partidas, c) for c in d[codigo]]
        assert d.RUBRO_ES.ne("").all()
        d.to_csv(t / tabla, index=False, encoding="utf-8-sig")
        convertir(t / tabla)
        for c, x, p, solo, es in zip(d[codigo], d.DESCRIPTION, d.MARGEN_PREFERENCIA_PCT, d.SOLO_PARAGUAY, d.RUBRO_ES):
            filas.append([f"{c[:4]}.{c[4:6]}.{c[6:]}", f"{es} › {x}", sentido, p, CUPO[c] if solo else ""])
    assert sum(bool(f[4]) for f in filas) == len(CUPO)
    guardar_preferencias("india", filas)


if __name__ == "__main__":
    revisar()

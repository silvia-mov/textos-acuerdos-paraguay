"""Revisión del acuerdo MERCOSUR–SACU: textos digitales comprobados con la Ley N° 4.560/2012, listas de preferencias
(Anexos I y II) y requisitos específicos de origen (Apéndice II). A las tres listas les agrega la partida y la subpartida en español
(datos/sacu/partidas_es_sa2007.csv y partidas_es_sa2017.csv). Los datos están en python/datos/sacu/ (ver revision_comun.py).

Lo llama sacu_armar.py al final; también se puede correr solo, sobre lo ya publicado:
    python python/sacu_revision.py
"""
from csv_a_excel import convertir
from israel_revision import rubro
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer


def con_rubro(tabla, codigo, partidas):
    """Agrega RUBRO_ES a una lista ya publicada y vuelve a hacer su Excel."""
    es = {r.CODIGO: r.DESCRIPCION for r in leer(RAIZ / "python" / "datos" / "sacu" / f"{partidas}.csv").itertuples()}
    p = RAIZ / "docs" / "sacu" / "tablas" / f"{tabla}.csv"
    d = leer(p)
    d["RUBRO_ES"] = [rubro(es, c.replace(".", "")) for c in d[codigo]]
    assert d.RUBRO_ES.ne("").all()
    d.to_csv(p, index=False, encoding="utf-8-sig")
    convertir(p)
    return d


def producto(r, descripcion):
    """Partida › subpartida › descripción de la lista, sin repetir la última."""
    return r.RUBRO_ES if r.RUBRO_ES.split(" › ")[-1].lower() == descripcion.lower() else f"{r.RUBRO_ES} › {descripcion}"


def revisar():
    aplicar("sacu")
    con_rubro("anexo_i_mercosur_otorga_a_sacu", "NCM_2007", "partidas_es_sa2007")
    recibe = con_rubro("anexo_ii_sacu_otorga_al_mercosur", "CODIGO_SACU_2007", "partidas_es_sa2007")
    da = con_rubro("anexo_i_mercosur_otorga_a_sacu_ncm_2019", "NCM_2019", "partidas_es_sa2017")
    filas = [[r.CODIGO_SACU_2007, producto(r, r.DESCRIPCION_EN), 0, r.PREFERENCIA_PARAGUAY, r.CUPO_PARAGUAY, r.NOTA_ANEXO_EN] for r in recibe.itertuples()]
    filas += [[r.NCM_2019, producto(r, r.DESCRIPCION), 1, "" if r.PREFERENCIA_PARAGUAY == "0" else r.PREFERENCIA_PARAGUAY, "", r.NOTA] for r in da.itertuples()]
    guardar_preferencias("sacu", filas)


if __name__ == "__main__":
    revisar()

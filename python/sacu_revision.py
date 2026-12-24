"""Revisión del acuerdo MERCOSUR–SACU: textos digitales comprobados con la Ley N° 4.560/2012, listas de preferencias
(Anexos I y II) y requisitos específicos de origen (Apéndice II). Los datos están en python/datos/sacu/ (ver revision_comun.py).

Lo llama sacu_armar.py al final; también se puede correr solo, sobre lo ya publicado:
    python python/sacu_revision.py
"""
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer

# Traducción de esta página, solo para el buscador: productos de la lista de la SACU con un trato propio para Paraguay
TRADUCCION = {"0202.30.00": "carne bovina congelada, deshuesada", "1001.10.00": "trigo duro", "1201.00.00": "soja", "1507.10.00": "aceite de soja",
              "1512.11.00": "aceite de girasol", "6103.22.00": "conjuntos de algodón para hombres o niños, de punto", "6103.42.00": "pantalones de algodón para hombres o niños, de punto",
              "6104.42.00": "vestidos de algodón, de punto", "6105.10.00": "camisas de algodón para hombres o niños, de punto"}


def revisar():
    aplicar("sacu")
    t = RAIZ / "docs" / "sacu" / "tablas"
    recibe, da = leer(t / "anexo_ii_sacu_otorga_al_mercosur.csv"), leer(t / "anexo_i_mercosur_otorga_a_sacu_ncm_2019.csv")
    assert set(TRADUCCION) <= set(recibe.CODIGO_SACU_2007)
    filas = [[r.CODIGO_SACU_2007, r.DESCRIPCION_EN + (f" ({TRADUCCION[r.CODIGO_SACU_2007]})" if r.CODIGO_SACU_2007 in TRADUCCION else ""), 0,
              r.PREFERENCIA_PARAGUAY, r.CUPO_PARAGUAY, r.NOTA_ANEXO_EN] for r in recibe.itertuples()]
    filas += [[r.NCM_2019, r.DESCRIPCION, 1, "" if r.PREFERENCIA_PARAGUAY == "0" else r.PREFERENCIA_PARAGUAY, "", r.NOTA] for r in da.itertuples()]
    guardar_preferencias("sacu", filas)


if __name__ == "__main__":
    revisar()

"""Revisión del acuerdo MERCOSUR–Singapur: textos, listas arancelarias y buscador de productos.
Los datos están en python/datos/singapur (ver revision_comun.py):
- textos/: texto en español de los PDF digitales de la Cancillería de Uruguay (pdfplumber: párrafos unidos, notas al pie en
  superíndice, tablas con « | »), comparado palabra por palabra con dos lecturas con OCR de la copia escaneada del MRE;
- tablas/: Apéndices 2-A-1 y 2-A-2, sacados de los PDF digitales en portugués e inglés, que coinciden código por código.
  La descripción en español del 2-A-1 sale de la NCM 2018: partida › subpartida › descripción del código, con los títulos largos acortados («…»).
  La del 2-A-2 es la traducción que publica la Cancillería de Uruguay (no oficial), al lado del inglés."""
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer


def revisar():
    aplicar("singapur")
    d = leer(RAIZ / "docs" / "singapur" / "tablas" / "apendice_2_A_1_mercosur_otorga_a_singapur.csv")
    assert set(d.CATEGORIA) == {"0", "4", "8", "10", "15", "Excluido"}
    guardar_preferencias("singapur", [[r.NCM_2018, r.DESCRIPCION, 1, r.CATEGORIA, r.ARANCEL_BASE_PARAGUAY] for r in d.itertuples()])


if __name__ == "__main__":
    revisar()

"""Revisión del acuerdo MERCOSUR–Singapur: enlaces, correcciones de lectura, listas arancelarias y buscador de productos.
Los datos están en python/datos/singapur (ver revision_comun.py):
- correcciones.csv: errores del OCR que se ven al comparar los números con la versión digital en portugués (Siscomex);
- tablas/: Apéndices 2-A-1 y 2-A-2, sacados de los PDF digitales en portugués e inglés, que coinciden código por código.
  La descripción en español del 2-A-1 sale de la lista del acuerdo con la Unión Europea o de la NCM 2019 (la columna lo dice).

Lo llama singapur_armar.py al final; solo se puede correr después de él, porque parte de los textos recién armados."""
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer

DATOS = RAIZ / "python" / "datos" / "singapur"
TEXTOS = RAIZ / "docs" / "singapur" / "textos"
TABLA_1 = """Tabla 1: Cronograma de eliminación arancelaria para MERCOSUR (Margen de Preferencia)

Categoría 0: 100% desde el año 0.
Categoría 4: año 0, 20%; año 1, 40%; año 2, 60%; año 3, 80%; año 4, 100%.
Categoría 8: año 0, 11,1%; año 1, 22,2%; año 2, 33,3%; año 3, 44,4%; año 4, 55,6%; año 5, 66,7%; año 6, 77,8%; año 7, 88,9%; año 8, 100%.
Categoría 10: año 0, 9,1%; año 1, 18,2%; año 2, 27,3%; año 3, 36,4%; año 4, 45,5%; año 5, 54,6%; año 6, 63,6%; año 7, 72,7%; año 8, 81,8%; año 9, 90,9%; año 10, 100%.
Categoría 15: año 0, 6,3%; año 1, 12,5%; año 2, 18,8%; año 3, 25,0%; año 4, 31,3%; año 5, 37,5%; año 6, 43,8%; año 7, 50,0%; año 8, 56,3%; año 9, 62,5%; año 10, 68,8%; año 11, 75,0%; año 12, 81,3%; año 13, 87,5%; año 14, 93,8%; año 15, 100%.

"""


def revisar():
    for r in leer(DATOS / "correcciones.csv").itertuples():
        p = TEXTOS / f"{r.ID}.txt"
        t = p.read_text(encoding="utf-8")
        assert t.count(r.LECTURA_OCR) == 1 or r.CORRECCION in t, (r.ID, r.LECTURA_OCR)
        p.write_text(t.replace(r.LECTURA_OCR, r.CORRECCION), encoding="utf-8")
    p = TEXTOS / "anexo_2_a_eliminacion_de_aranceles_aduaneros.txt"
    t = p.read_text(encoding="utf-8")
    p.write_text(t[:t.index("Tabla 1: Cronograma")] + TABLA_1 + t[t.index("6.3. Nose aplicará" if "6.3. Nose" in t else "6.3. No se aplicará"):].replace("Nose aplicará", "No se aplicará"),
                 encoding="utf-8")
    aplicar("singapur")
    d = leer(RAIZ / "docs" / "singapur" / "tablas" / "apendice_2_A_1_mercosur_otorga_a_singapur.csv")
    assert set(d.CATEGORIA) == {"0", "4", "8", "10", "15", "Excluido"}
    guardar_preferencias("singapur", [[r.NCM_2018, r.DESCRIPCION, 1, r.CATEGORIA, r.ARANCEL_BASE_PARAGUAY] for r in d.itertuples()])


if __name__ == "__main__":
    revisar()

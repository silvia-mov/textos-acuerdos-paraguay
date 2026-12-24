"""Revisión del tratado MERCOSUR–Egipto: textos cotejados, listas con la descripción en español y buscador de productos.
Los datos están en python/datos/egipto (ver revision_comun.py):
- descripciones_anexo_1_1.csv y _1_2.csv: descripción de cada línea en la copia en español del expediente del Congreso, en el orden de la lista;
- categorias_de_la_copia_en_espanol.csv: 12 líneas del Anexo I.2 sin categoría para Paraguay en la versión en inglés y con ella en la española.

Lo llama egipto_armar.py al final; también se puede correr solo, sobre lo ya publicado:
    python python/egipto_revision.py
"""
from csv_a_excel import convertir
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer

TABLAS = RAIZ / "docs" / "egipto" / "tablas"
DATOS = RAIZ / "python" / "datos" / "egipto"
CUPO = "cupo de 500 t con rebaja de 30% del arancel general"


def lista(nombre, clave, anexo):
    d = leer(TABLAS / f"{nombre}.csv")
    t = leer(DATOS / f"descripciones_{anexo}.csv")
    assert list(d[clave]) == list(t[clave]), nombre
    d = d.rename(columns={"DESCRIPTION": "DESCRIPCION_EN"}).drop(columns=["DESCRIPCION_ES", "NOTA"], errors="ignore")
    d.insert(1, "DESCRIPCION_ES", t.DESCRIPCION_ES)
    d["NOTA"] = t.NOTA_DE_LECTURA
    return d


def guardar(d, nombre):
    d.to_csv(TABLAS / f"{nombre}.csv", index=False, encoding="utf-8-sig")
    convertir(TABLAS / f"{nombre}.csv")


def revisar():
    m = lista("anexo_1_1_mercosur_otorga_a_egipto", "NCM", "anexo_1_1")
    m["CATEGORIA_PARAGUAY"] = m.CATEGORIA_PARAGUAY.str.replace(" (**)", "", regex=False)   # la llamada es de Argentina (azúcar)
    assert set(m.CATEGORIA_PARAGUAY) == set("ABCDE")
    guardar(m, "anexo_1_1_mercosur_otorga_a_egipto")

    g = lista("anexo_1_2_egipto_otorga_al_mercosur", "HS_CODE", "anexo_1_2")
    for r in leer(DATOS / "categorias_de_la_copia_en_espanol.csv").itertuples():
        i = g.index[g.HS_CODE == r.HS_CODE]
        assert len(i) == 1, r.HS_CODE
        for c in ("CATEGORIA_MERCOSUR", "CATEGORIA_BRASIL_Y_URUGUAY", "CATEGORIA_PARAGUAY_COLUMNA"):
            if getattr(r, c):
                g.loc[i, c] = getattr(r, c)
        g.loc[i, "CATEGORIA_PARAGUAY"] = r.CATEGORIA_PARAGUAY_COLUMNA or r.CATEGORIA_MERCOSUR
        g.loc[i, "NOTA"] = f"categoría tomada de la copia en español, pág. {r.PAGINA}; en blanco en la versión en inglés"
    guardar(g, "anexo_1_2_egipto_otorga_al_mercosur")
    propias = g[(g.CATEGORIA_PARAGUAY_COLUMNA != "") | (g.TRATO_ESPECIAL_PARAGUAY != "")]
    print("con trato propio para Paraguay:", len(propias), "| categorías:", g.CATEGORIA_PARAGUAY.value_counts().to_dict())

    aplicar("egipto")
    filas = [[c, x or y, 0, "Cupo" if k.startswith("Quota") else k, CUPO if k.startswith("Quota") else ""]
             for c, x, y, k in zip(g.HS_CODE, g.DESCRIPCION_ES, g.DESCRIPCION_EN, g.CATEGORIA_PARAGUAY) if c and k]
    n = leer(TABLAS / "anexo_1_1_mercosur_otorga_a_egipto_ncm_2019.csv")
    filas += [[c, x, 1, k, o] for c, x, k, o in zip(n.NCM_2019, n.DESCRIPCION, n.CATEGORIA_PARAGUAY, n.OBSERVACIONES)]
    guardar_preferencias("egipto", filas)


if __name__ == "__main__":
    revisar()

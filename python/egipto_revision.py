"""Revisión del tratado MERCOSUR–Egipto: textos cotejados, listas con la descripción en español y buscador de productos.
Los datos están en python/datos/egipto (ver revision_comun.py):
- descripciones_anexo_1_1.csv y _1_2.csv: descripción de cada línea en la copia en español del expediente del Congreso, en el orden de la lista;
- partidas_es_ncm_2019.csv: títulos de partidas y subpartidas de la NCM 2019 (SAREM, Secretaría del MERCOSUR), para el buscador;
- origen_ncm_2019.csv: códigos del Anexo I.1 (NCM de octubre de 2009) que hoy están en un código de la NCM 2019, cuando el Tratado y la
  lista de la CCM no dan la misma categoría;
- categorias_de_la_copia_en_espanol.csv: 12 líneas del Anexo I.2 sin categoría para Paraguay en la versión en inglés y con ella en la española.

Lo llama egipto_armar.py al final; también se puede correr solo, sobre lo ya publicado:
    python python/egipto_revision.py
"""
import re

from csv_a_excel import convertir
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer

TABLAS = RAIZ / "docs" / "egipto" / "tablas"
DATOS = RAIZ / "python" / "datos" / "egipto"
CUPO = ("500 t. La versión en español dice «con una reducción de 30% del arancel NMF»; la versión en inglés, que es la que prevalece según el "
        "Tratado, dice «with a 30% of the MFN tariff rate»")
# Anexo I.1: la columna de otro país, donde el anexo de la Decisión no coincide con las demás copias. Se deja lo que dice el anexo.
NOTAS_1_1 = {"28151200": "en la columna de Brasil, el anexo de la Decisión CMC N° 26/10 que se usó dice 4; la planilla que publica Brasil, la copia en español "
                         "(pág. 97) y la lista de la CCM en NCM 2019 dicen D"}


def lista(nombre, clave, anexo):
    d = leer(TABLAS / f"{nombre}.csv")
    t = leer(DATOS / f"descripciones_{anexo}.csv")
    assert list(d[clave]) == list(t[clave]), nombre
    d = d.rename(columns={"DESCRIPTION": "DESCRIPCION_EN"}).drop(columns=["DESCRIPCION_ES", "NOTA"], errors="ignore")
    d.insert(1, "DESCRIPCION_ES", t.DESCRIPCION_ES)
    d["NOTA"] = t.NOTA_DE_LECTURA
    return d


def corto(x):
    return x if len(x) <= 200 else x[:200].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"


def con_rubro(titulos, codigo, texto):
    """Partida › subpartida › descripción del código, sin repetir y sin los títulos «Los demás»."""
    c, t = re.sub(r"\D", "", codigo), []
    for n in range(4, len(c)):
        x = titulos.get(c[:n], "").rstrip(".,:; ")
        if x and x not in t and x.lower() != texto.rstrip(".,:; ").lower() and not re.fullmatch(r"(?i)(l[oa]s demás|l[oa]s otr[oa]s|otr[oa]s)", x):
            t.append(x)
    return " › ".join([corto(x) for x in t] + [texto])


def notas_2019(n, anexo):
    """Códigos en los que la categoría de la lista de la CCM no es la única que dan los códigos de origen del Anexo I.1."""
    cat, nota = dict(zip(anexo.NCM, anexo.CATEGORIA_PARAGUAY)), {}
    for r in leer(DATOS / "origen_ncm_2019.csv").itertuples():
        v = r.CODIGOS_NCM_2009.split("; ")
        if len(v) == 1:
            nota[r.NCM_2019] = f"en el Anexo I.1 del Tratado, el código de origen {v[0]} tiene categoría {cat[v[0]]}"
        elif len(v) <= 6:
            nota[r.NCM_2019] = "en el Anexo I.1 del Tratado, sus códigos de origen tienen distinta categoría: " + ", ".join(f"{x} ({cat[x]})" for x in v)
        else:
            letras = sorted({cat[x] for x in v})
            nota[r.NCM_2019] = f"en el Anexo I.1 del Tratado, sus {len(v)} códigos de origen tienen distinta categoría: {', '.join(letras[:-1])} y {letras[-1]}"
    assert set(nota) <= set(n.NCM_2019)
    return n.NCM_2019.map(nota).fillna("")


def guardar(d, nombre):
    d.to_csv(TABLAS / f"{nombre}.csv", index=False, encoding="utf-8-sig")
    convertir(TABLAS / f"{nombre}.csv")


def revisar():
    m = lista("anexo_1_1_mercosur_otorga_a_egipto", "NCM", "anexo_1_1")
    m["CATEGORIA_PARAGUAY"] = m.CATEGORIA_PARAGUAY.str.replace(" (**)", "", regex=False)   # la llamada es de Argentina (azúcar)
    assert set(m.CATEGORIA_PARAGUAY) == set("ABCDE")
    for c, x in NOTAS_1_1.items():
        i = m.index[m.NCM == c]
        assert len(i) == 1 and (m.NOTA[i] == "").all(), c
        m.loc[i, "NOTA"] = x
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
    titulos = {re.sub(r"\D", "", c): x for c, x in zip(g.HS_CODE, g.DESCRIPCION_ES) if c and x}
    filas = [[c, con_rubro(titulos, c, x or y), 0, "Cupo" if k.startswith("Quota") else k,
              CUPO if k.startswith("Quota") else n if n.startswith("categoría tomada") else ""]
             for c, x, y, k, n in zip(g.HS_CODE, g.DESCRIPCION_ES, g.DESCRIPCION_EN, g.CATEGORIA_PARAGUAY, g.NOTA) if c and k]
    n = leer(TABLAS / "anexo_1_1_mercosur_otorga_a_egipto_ncm_2019.csv")
    n["NOTA"] = notas_2019(n, m)
    guardar(n, "anexo_1_1_mercosur_otorga_a_egipto_ncm_2019")
    print("NCM 2019:", n.NOTA.ne("").sum(), "líneas con nota;", n.duplicated().sum(), "repetidas en la planilla de la CCM")
    titulos = dict(leer(DATOS / "partidas_es_ncm_2019.csv").itertuples(index=False))
    # la planilla de la CCM repite filas iguales: en el buscador, una sola vez
    filas += [[c, con_rubro(titulos, c, x), 1, k, "; ".join(t for t in (o, q) if t)]
              for c, x, k, o, q in n.drop_duplicates()[["NCM_2019", "DESCRIPCION", "CATEGORIA_PARAGUAY", "OBSERVACIONES", "NOTA"]].itertuples(index=False)]
    guardar_preferencias("egipto", filas)


if __name__ == "__main__":
    revisar()

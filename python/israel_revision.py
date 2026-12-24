"""Revisión del tratado MERCOSUR–Israel: enlaces, controles y buscador de productos. Los datos están en python/datos/israel/revision.csv
(ver revision_comun.py). A las dos listas les agrega la categoría que rige para Paraguay y su condición, en español.

Lo llama israel_armar.py al final; también se puede correr solo, sobre lo ya publicado:
    python python/israel_revision.py
"""
import re

from csv_a_excel import convertir
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer

TABLAS = RAIZ / "docs" / "israel" / "tablas"


def categoria(c):
    """«B (By Argentina and Paraguay: D)» o «C (For Paraguay:A)»: vale la letra de Paraguay; si no se lo nombra, la general."""
    m = re.search(r"\(([^)]*Paraguay[^)]*):\s*([A-E])\)", c)
    return m.group(2) if m else c.split(" ")[0]


def num(x):
    return re.sub(r"\B(?=(\d{3})+$)", ".", x.replace(",", ""))


def parte(s):
    """Una condición, en español (cupo, rebaja o arancel fijo)."""
    s = s.strip(" .")
    m = re.fullmatch(r"(\d+)% [Rr]eduction of MFN [Tt]ariff rate(?: \(To be reviewed 5 years after .*\))?", s)
    if m:
        return f"rebaja de {m[1]}% del arancel general" + (" (a revisar 5 años después de la vigencia)" if "reviewed" in s else "")
    m = re.fullmatch(r"(?:combined )?[Qq]uota of ([\d,]+) tons (?:duty free|at (\d+)% reduction of MFN tariff rate)"
                     r"(?: with an annual quota increase of 3% for a (four|ten) year period .*)?", s)
    if m:
        return (f"cupo de {num(m[1])} t " + (f"con rebaja de {m[2]}%" if m[2] else "libre de arancel") +
                ("" if not m[3] else f", que subió 3% por año durante {'4' if m[3] == 'four' else '10'} años"))
    m = re.fullmatch(r"Tariff rate of ([\d.]+) NIS per Kg", s)
    assert m, s
    return f"arancel de {m[1].replace('.', ',')} séqueles por kg"


def condicion(s, obs):
    """Lo que la condición significa para Paraguay."""
    out = ""
    if s:
        m = re.match(r"For tariff lines ([\d, ]+?)\s*:\s*(.*)", s)
        lineas, s = (m[1].split(","), m[2]) if m else ([], s)
        s = s.strip(" .")
        if re.search(r"for Paraguay 400 tons", s):
            out = parte("combined quota of 600 tons duty free")
        elif s.startswith("For Paraguay: "):
            out = parte(re.split(r"\. For ", s[14:])[0])
            otras = re.search(r"For all Signatory Parties: (.*)", s)
            out += f"; {parte(otras[1])} para todos" if otras else ""
        elif s.startswith("For Uruguay: "):
            out = parte(re.search(r"For other Signatory Parties: (.*)", s)[1])
        elif s.endswith("for Uruguay"):
            return "la condición es solo para Uruguay"
        else:
            out = ("solo para Paraguay, " if "Paraguay" in s else "") + parte(re.sub(r" for Paraguay(?= with|$)", "", s))
        if lineas:
            out += f" en conjunto para {len(lineas)} códigos"
    if "KOSHER" in obs:
        out += ("; " if out else "") + "requisitos kosher"
    return out


def lista_2019(anexo):
    """Lo que otorga el MERCOSUR, pasado a la NCM 2019 (datos/israel/mercosur_ncm_2019.csv, planilla publicada por Siscomex).
    La planilla no trae las excepciones de Paraguay: cuando el código no cambió, se toman del Anexo I."""
    propia = {r.CUSTOMS_HEADING: r for r in anexo.itertuples()}
    d = leer(RAIZ / "python" / "datos" / "israel" / "mercosur_ncm_2019.csv")
    cat, nota = [], []
    for r in d.itertuples():
        a = propia.get(r.NCM_2019.replace(".", ""))
        c, n = r.CATEGORIA_LISTA, ""
        if "not included for MERCOSUR" in r.COMENTARIO_EN:
            c, n = "Sin preferencia", "no está incluido en la lista del MERCOSUR"
        elif a and "Paraguay" in a.TARIFF_REDUCTION_CATEGORY:
            c, n = a.CATEGORIA_PARAGUAY, "categoría propia de Paraguay, tomada del Anexo I"
        elif c.startswith("Exclu"):
            quien = "la Argentina" if "Argentine" in r.COMENTARIO_EN else "Brasil"
            c, n = (a.CATEGORIA_PARAGUAY, "") if a else ("Sin indicar", f"preferencia de 100%; {quien} lo excluye y la planilla no dice la categoría de los demás")
        elif c == "E":
            n = "rebaja de 30% del arancel general (a revisar 5 años después de la vigencia)"
        elif "E" in c:
            n = "reúne productos de varias categorías; una parte tiene solo una rebaja de 30%"
        elif "," in c:
            n = "reúne productos de varias categorías, todas ya libres de arancel"
        cat.append(c)
        nota.append(n)
    d["CATEGORIA_PARAGUAY"], d["NOTA"] = cat, nota
    d.to_csv(TABLAS / "anexo_I_concesiones_del_mercosur_ncm_2019.csv", index=False, encoding="utf-8-sig")
    convertir(TABLAS / "anexo_I_concesiones_del_mercosur_ncm_2019.csv")
    print("NCM 2019:", len(d), d.CATEGORIA_PARAGUAY.value_counts().to_dict())
    return [[c, x, 1, k, o] for c, x, k, o in zip(d.NCM_2019, d.DESCRIPCION, d.CATEGORIA_PARAGUAY, d.NOTA)]


def revisar():
    filas = []
    for sentido, nombre in ((0, "anexo_II_concesiones_de_israel"), (1, "anexo_I_concesiones_del_mercosur")):
        d = leer(TABLAS / f"{nombre}.csv")
        d["CATEGORIA_PARAGUAY"] = d.TARIFF_REDUCTION_CATEGORY.map(categoria)
        assert set(d.CATEGORIA_PARAGUAY) <= set("ABCDE")
        d["CONDICION_PARAGUAY_ES"] = [condicion(s, r) for s, r in zip(d.SPECIFIED_CONDITIONS, d.REMARKS)]
        d.to_csv(TABLAS / f"{nombre}.csv", index=False, encoding="utf-8-sig")
        convertir(TABLAS / f"{nombre}.csv")
        print(nombre, d.CATEGORIA_PARAGUAY.value_counts().to_dict(), d.CONDICION_PARAGUAY_ES.ne("").sum())
        if not sentido:
            p = TABLAS / "israel_condiciones_para_paraguay.csv"
            py = leer(p)
            d[d.CUSTOMS_HEADING.isin(py.CUSTOMS_HEADING)].to_csv(p, index=False, encoding="utf-8-sig")
            convertir(p)
        if sentido:
            filas += lista_2019(d)
            continue
        filas += [[f"{c[:4]}.{c[4:6]}.{c[6:]}", x, sentido, k, o]
                  for c, x, k, o in zip(d.CUSTOMS_HEADING, d.DESCRIPTION, d.CATEGORIA_PARAGUAY, d.CONDICION_PARAGUAY_ES)]
    aplicar("israel")
    guardar_preferencias("israel", filas)


if __name__ == "__main__":
    revisar()

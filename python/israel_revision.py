"""Revisión del tratado MERCOSUR–Israel: enlaces, controles y buscador de productos. Los datos están en python/datos/israel/revision.csv
(ver revision_comun.py). A las dos listas les agrega la categoría que rige para Paraguay y su condición, en español, y la partida y la
subpartida en español (datos/israel/partidas_es_sa2002.csv, de la NCM de julio de 2004, completada con
datos/palestina/partidas_es_sa2002.csv, de la NALADISA 2002: las dos siguen el Sistema Armonizado de 2002).

Lo llama israel_armar.py al final; también se puede correr solo, sobre lo ya publicado:
    python python/israel_revision.py
"""
import re

from csv_a_excel import convertir
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer

TABLAS = RAIZ / "docs" / "israel" / "tablas"


# Avisos por código (0 = lista de Israel): donde las versiones oficiales no coinciden se muestran las dos, y donde la lista repite en una fila
# la condición de otros códigos se aclara cuáles son.
NOTAS = {0: {"16043000": "la versión en portugués dice C; la inglesa dice E y es la que prevalece, según el Tratado",
             "16041420": "la nota que la lista repite en esta fila solo nombra 1604.13.20, 1604.13.90 y 1604.14.90 para el cupo conjunto de 300 t"}}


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


def condicion(s, obs, codigo=""):
    """Lo que la condición significa para Paraguay. Si la condición enumera códigos y el de la fila no está, no se le atribuye."""
    out = ""
    if s:
        m = re.match(r"For tariff lines ([\d, ]+?)\s*:\s*(.*)", s)
        lineas, s = (m[1].split(","), m[2]) if m else ([], s)
        if lineas and codigo and codigo not in [x.strip() for x in lineas]:
            assert codigo in NOTAS[0], codigo
            return ""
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


def rubro(partidas, codigo):
    """Partida y subpartida en español de un código de las listas en inglés (la subpartida «Los demás» no agrega nada)."""
    t = []
    for n in (4, 5, 6):
        x = partidas.get(codigo[:n], "")
        if x and x not in t and not re.fullmatch(r"L[oa]s demás|L[oa]s otr[oa]s|Otr[oa]s", x):
            t.append(x if len(x) <= 200 else x[:200].rsplit(" ", 1)[0].rstrip(" ,;:") + "…")
    return " › ".join(t)


def lista_2019(anexo):
    """Lo que otorga el MERCOSUR, pasado a la NCM 2019 (datos/israel/mercosur_ncm_2019.csv, planilla publicada por Siscomex, con la
    partida y la subpartida de la NCM 2019 delante de cada descripción).
    La planilla no trae las excepciones de Paraguay y a veces pone la categoría de la Argentina: en esos códigos la de Paraguay sale del
    Anexo I, por los códigos de origen de datos/israel/origen_ncm_2019.csv (correlaciones oficiales entre la NCM de 2004 y la de 2019)."""
    propia = {r.CUSTOMS_HEADING: r for r in anexo.itertuples()}
    origen = {r.NCM_2019: r.CODIGOS_NCM_2004.split("; ") for r in leer(RAIZ / "python" / "datos" / "israel" / "origen_ncm_2019.csv").itertuples()}
    d = leer(RAIZ / "python" / "datos" / "israel" / "mercosur_ncm_2019.csv")
    cat, nota = [], []
    for r in d.itertuples():
        a = propia.get(r.NCM_2019.replace(".", ""))
        c, n = r.CATEGORIA_LISTA, ""
        viejos = origen.get(r.NCM_2019, [])
        letras = sorted({propia[x].CATEGORIA_PARAGUAY for x in viejos if x in propia})
        fuera = [x for x in viejos if x not in propia]
        if "not included for MERCOSUR" in r.COMENTARIO_EN:
            c, n = "Sin preferencia", "no está incluido en la lista del MERCOSUR"
            if letras:
                con = [f"{x} ({propia[x].CATEGORIA_PARAGUAY})" for x in viejos if x in propia]
                n = ("la planilla de la NCM 2019 dice que no está incluido, pero parte del código viene de códigos que el Anexo I sí incluye: " +
                     ", ".join(con))
        elif viejos and not c.startswith("Exclu"):
            c = ", ".join(letras)
            n = ("categoría de Paraguay, tomada del Anexo I; la planilla de la NCM 2019 pone la de la Argentina" if len(viejos) == 1 else
                 "reúne productos de varias categorías, todas ya libres de arancel; las de Paraguay se tomaron del Anexo I")
        elif a and "Paraguay" in a.TARIFF_REDUCTION_CATEGORY:
            c, n = a.CATEGORIA_PARAGUAY, "categoría propia de Paraguay, tomada del Anexo I"
        elif c.startswith("Exclu"):
            quien = "la Argentina" if "Argentine" in r.COMENTARIO_EN else "Brasil"
            if a:
                c = a.CATEGORIA_PARAGUAY
            elif len(letras) == 1 and not fuera:
                c, n = letras[0], f"categoría tomada del Anexo I; {quien} lo excluye y la planilla no dice la de los demás"
            else:
                c, n = "Sin indicar", (f"preferencia de 100%; {quien} lo excluye y la planilla no dice la categoría de los demás; "
                                       f"en el Anexo I, sus códigos de origen tienen {' y '.join(letras)}" + (" o no están incluidos" if fuera else ""))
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
    partidas = {r.CODIGO: r.DESCRIPCION for pais in ("israel", "palestina") for r in leer(RAIZ / "python" / "datos" / pais / "partidas_es_sa2002.csv").itertuples()}
    for sentido, nombre in ((0, "anexo_II_concesiones_de_israel"), (1, "anexo_I_concesiones_del_mercosur")):
        d = leer(TABLAS / f"{nombre}.csv")
        d["CATEGORIA_PARAGUAY"] = d.TARIFF_REDUCTION_CATEGORY.map(categoria)
        assert set(d.CATEGORIA_PARAGUAY) <= set("ABCDE")
        d["CONDICION_PARAGUAY_ES"] = [condicion(s, r, c) for s, r, c in zip(d.SPECIFIED_CONDITIONS, d.REMARKS, d.CUSTOMS_HEADING)]
        d["RUBRO_ES"] = [rubro(partidas, c) for c in d.CUSTOMS_HEADING]
        assert d.RUBRO_ES.ne("").all()
        notas = d.CUSTOMS_HEADING.map(NOTAS.get(sentido, {})).fillna("")
        if notas.any():
            d["NOTA"] = notas
        d.to_csv(TABLAS / f"{nombre}.csv", index=False, encoding="utf-8-sig")
        convertir(TABLAS / f"{nombre}.csv")
        print(nombre, d.CATEGORIA_PARAGUAY.value_counts().to_dict(), d.CONDICION_PARAGUAY_ES.ne("").sum())
        if not sentido:
            p = TABLAS / "israel_condiciones_para_paraguay.csv"
            py = leer(p)
            d[d.CUSTOMS_HEADING.isin(py.CUSTOMS_HEADING)].drop(columns="NOTA").to_csv(p, index=False, encoding="utf-8-sig")
            convertir(p)
        if sentido:
            filas += lista_2019(d)
            continue
        filas += [[f"{c[:4]}.{c[4:6]}.{c[6:]}", f"{es} › {x}" if es else x, sentido, k, "; ".join(t for t in (o, n) if t)]
                  for c, es, x, k, o, n in zip(d.CUSTOMS_HEADING, d.RUBRO_ES, d.DESCRIPTION, d.CATEGORIA_PARAGUAY, d.CONDICION_PARAGUAY_ES, notas)]
    aplicar("israel")
    guardar_preferencias("israel", filas)


if __name__ == "__main__":
    revisar()

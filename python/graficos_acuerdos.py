"""Gráficos de Datawrapper de las páginas de los acuerdos (uno por acuerdo), con su tabla en CSV y Excel.

Tres clases:
- calendario: qué parte de los productos tiene 100% de preferencia cada año (línea con escalones);
- margen por grupo de productos: ACE 35 y ACE 36, cuyos calendarios están escritos por anexo (línea con escalones);
- preferencia fija: qué parte de los productos está en cada nivel de preferencia (barras).
Los números salen de las tablas y los textos ya publicados en docs/<acuerdo>/. Un producto con cupo, con preferencia fija menor a 100%,
con nota que suspende el programa o sin dato no se cuenta como 100%.

Uso: python python/graficos_acuerdos.py [--subir] [acuerdo ...]
Sin --subir solo escribe docs/<acuerdo>/tablas/grafico_<acuerdo>.csv y .xlsx.
"""
import json
import re
import sys

import pandas as pd

import graficos_datawrapper as g
from csv_a_excel import convertir

DOCS = g.RAIZ / "docs"
SITIO = "https://silvia-mov.github.io/textos-acuerdos-paraguay/"
AZUL, VERDE, ROSA, GRIS = "#284b63", "#3c6e71", "#a4546b", "#8a8284"
NUNCA = 9999


def leer(ruta):
    return pd.read_csv(DOCS / ruta, dtype=str, encoding="utf-8-sig").fillna("")


def n(x):
    return f"{x:,}".replace(",", ".")


def p(x):
    t = f"{x:.1f}".rstrip("0").rstrip(".") if x != int(x) else str(int(x))
    return t.replace(".", ",") + "%"


def pt(x):
    """Para los títulos: sin decimales, salvo que redondear diga 0% o 100% cuando no lo es."""
    e = int(x + 0.5)
    return p(x) if e != x and e in (0, 100) else f"{e}%"


def acumulado(series, desde, hasta, columna="AÑO"):
    """series: {nombre: lista con el año en que cada producto llega a 100%, o NUNCA}."""
    return pd.DataFrame([{columna: a, **{k: round(100 * sum(x <= a for x in v) / len(v), 1) for k, v in series.items()}}
                         for a in range(desde, hasta + 1)])


def niveles(series, orden):
    """series: {nombre: lista de niveles}. Una fila por quién da la preferencia y una columna por nivel, en % de productos."""
    filas = []
    for k, v in series.items():
        s = pd.Series(v)
        assert set(s) <= set(orden), set(s) - set(orden)
        filas.append({"LISTA": k, "PRODUCTOS": len(s), **{o: round(100 * (s == o).mean(), 1) for o in orden}})
    return pd.DataFrame(filas)


# ---------------------------------------------------------------- calendarios
def egipto():
    ano = {"A": 2017, "B": 2020, "C": 2024, "D": 2026, "E": NUNCA}
    eg = leer("egipto/tablas/anexo_1_2_egipto_otorga_al_mercosur.csv").CATEGORIA_PARAGUAY
    eg = [ano.get(c, NUNCA) for c in eg if c]
    py = [ano[c] for c in leer("egipto/tablas/anexo_1_1_mercosur_otorga_a_egipto.csv").CATEGORIA_PARAGUAY]
    t = acumulado({"Lo que Egipto le abrió a Paraguay": eg, "Lo que Paraguay le abrió a Egipto": py}, 2017, 2027)
    u = t.iloc[-1]
    return dict(tabla=t, titulo=f"Con Egipto, casi todo quedó libre en 2026: {pt(u.iloc[1])} de los productos que entran a Egipto y {pt(u.iloc[2])} de los que entran a Paraguay",
                intro=f"% de los productos de cada lista con 100% de preferencia al 31 de diciembre de cada año ({n(len(eg))} en la lista de Egipto y {n(len(py))} en la del MERCOSUR).",
                fuente="TLC MERCOSUR–Egipto, artículo 11 y Anexos I.1 e I.2", notas="El último escalón es del 1 de septiembre de 2026 (categoría D). No llegan a 100% los productos de categoría E ni el pollo entero, que entra a Egipto con cupo.")


def israel():
    ano = {"A": 2010, "B": 2013, "C": 2017, "D": 2019, "E": NUNCA}
    il, py = ([ano[c] for c in leer(f"israel/tablas/{f}.csv").CATEGORIA_PARAGUAY] for f in ("anexo_II_concesiones_de_israel", "anexo_I_concesiones_del_mercosur"))
    t = acumulado({"Lo que Israel le abrió a Paraguay": il, "Lo que Paraguay le abrió a Israel": py}, 2010, 2020)
    u = t.iloc[-1]
    return dict(tabla=t, titulo=f"Israel le abrió a Paraguay {pt(t.iloc[0, 1])} de los productos el primer día; Paraguay abrió {pt(t.iloc[0, 2])} y completó su calendario en 2019",
                intro=f"% de los productos de cada lista con 100% de preferencia cada año ({n(len(il))} en la lista de Israel y {n(len(py))} en la del MERCOSUR).",
                fuente="TLC MERCOSUR–Israel, Capítulo III, artículo 3, y Anexos I y II",
                notas=f"El acuerdo rige para Paraguay desde el 24/03/2010. No llegan a 100% los productos de categoría E, con rebajas parciales o con cupo: {p(round(100 - u.iloc[1], 1))} de la lista de Israel y {p(round(100 - u.iloc[2], 1))} de la del MERCOSUR.")


def ue():
    ano = {"0": 2026, "4": 2030, "4-EG": 2030, "7": 2033, "8": 2034, "10": 2036, "15": 2041, "15V": 2041, "SW/12": 2038, "CH1": 2035, "CH2": 2040, "T1": 2035}
    eu, py = ([ano.get(c, NUNCA) for c in leer(f"ue/tablas/{f}.csv").CATEGORIA] for f in ("apendice_2_A_1_cronograma_ue", "apendice_2_A_2_cronograma_mercosur"))
    t = acumulado({"Lo que la Unión Europea abre": eu, "Lo que el MERCOSUR abre": py}, 2026, 2042)
    u = t.iloc[-1]
    return dict(tabla=t, titulo=f"La Unión Europea abre {pt(t.iloc[0, 1])} de sus productos desde el primer año; el MERCOSUR empieza con {pt(t.iloc[0, 2])} y llega a {pt(u.iloc[2])} en 2041",
                intro=f"% de los productos de cada cronograma libres de arancel cada año, según el calendario del Acuerdo ({n(len(eu))} líneas de la Unión Europea y {n(len(py))} del MERCOSUR).",
                fuente="Acuerdo Interino de Comercio MERCOSUR–Unión Europea, Anexo 2-A y sus apéndices",
                notas="El año 0 es 2026 (aplicación provisional desde el 01/05/2026). No se cuentan como libres los productos excluidos, con cupo, con rebaja parcial o que mantienen un derecho específico. Los vehículos eléctricos, híbridos y de hidrógeno tienen calendarios más largos.")


def singapur():
    ano = {"0": 2026, "4": 2030, "8": 2034, "10": 2036, "15": 2041, "Excluido": NUNCA}
    sg, py = ([ano[c] for c in leer(f"singapur/tablas/{f}.csv").CATEGORIA] for f in ("apendice_2_A_2_singapur_otorga_al_mercosur", "apendice_2_A_1_mercosur_otorga_a_singapur"))
    t = acumulado({"Lo que Singapur le abre a Paraguay": sg, "Lo que Paraguay le abre a Singapur": py}, 2026, 2042)
    return dict(tabla=t, titulo=f"Singapur abrió todo el primer día; Paraguay abre {pt(t.iloc[0, 2])} de los productos en 2026 y llega a {pt(t.iloc[-1, 2])} en 2041",
                intro=f"% de los productos de cada lista libres de arancel cada año, según el calendario del Tratado ({n(len(sg))} en la lista de Singapur y {n(len(py))} en la del MERCOSUR).",
                fuente="TLC MERCOSUR–Singapur, Anexo 2-A y sus apéndices",
                notas=f"El año 0 de Paraguay es 2026: el Tratado rige para el país desde el 01/02/2026. {n(sum(x == NUNCA for x in py))} productos de la lista del MERCOSUR están excluidos.")


def efta():
    ano = {"0": 0, "4": 4, "8": 8, "10": 10, "15": 15, "15(*)": 15}
    cat = leer("efta/tablas/anexo_ii_mercosur_otorga_a_la_aelc.csv").CATEGORIA
    py = [ano.get(c, NUNCA) for c in cat]
    t = acumulado({"Lo que el MERCOSUR abriría": py}, 0, 16, "AÑO_DESDE_LA_VIGENCIA")
    return dict(tabla=t, titulo=f"Con la EFTA, el MERCOSUR abriría {pt(t.iloc[0, 1])} de los productos el primer día y {pt(t.iloc[-1, 1])} al cabo de 15 años",
                intro=f"% de los {n(len(py))} productos de la lista del MERCOSUR libres de arancel, según los años desde que el Tratado entra en vigor en cada país (año 0).",
                fuente="TLC MERCOSUR–EFTA, Anexo II, Tabla 1 y lista de compromisos (expediente S-2603906 del Senado de Paraguay)",
                notas="El Tratado todavía no rige para Paraguay. No se cuentan los productos excluidos, con cupo o con rebaja parcial. Islandia, Noruega y Suiza aplican lo que dan desde el primer día, sin calendario por año: por eso no están en el gráfico.")


def ace74():
    d = leer("ace74/tablas/productos_ace_74.csv")
    cols = {2020: "PREFERENCIA_PARAGUAY_2020", 2021: "PREFERENCIA_PARAGUAY_2021", 2022: "PREFERENCIA_PARAGUAY_2022", 2023: "PREFERENCIA_PARAGUAY_DESDE_2023"}
    t = pd.DataFrame([{"AÑO": a, "Lo que Brasil le abrió a Paraguay": 100.0,
                       "Lo que Paraguay le abrió a Brasil": round(100 * (d[cols[min(a, 2023)]] == "100").mean(), 1)} for a in range(2020, 2025)])
    return dict(tabla=t, titulo=f"En el sector automotor, Brasil abrió todo en 2020; Paraguay abrió {pt(t.iloc[0, 2])} de los productos y completó en 2023",
                intro=f"% de los {n(len(d))} productos automotores del ACE 74 con 100% de preferencia cada año.", fuente="ACE 74, Primer Protocolo Adicional, Anexos I y II (ALADI)",
                notas="Rige desde el 28/09/2020. Para usar la preferencia, el producto tiene que cumplir su requisito de origen.")


def _filas(archivo):
    for l in open(DOCS / "ace59" / "textos" / archivo, encoding="utf-8"):
        c = [x.strip() for x in l.rstrip("\n").split("\t")]
        if re.fullmatch(r"\d{8}", c[0]):
            yield c + [""] * 8


def _codigo(c):
    """«A 12», «B5. e», «b11.i», «B.5d» y «B11,j» son A12, B5.e, B11.i, B5.d y B11.j."""
    s = re.sub(r"[ .,]", "", c).lower()
    m = re.fullmatch(r"([a-d])(\d+)([a-k]?)", s)
    return m and m[1].upper() + m[2] + ("." + m[3] if m[3] else "")


def _ano_ace59():
    """Año en que cada cronograma del Anexo II llega a 100%: la última columna de su fila de porcentajes."""
    t = (DOCS / "ace59" / "textos" / "anexo_ii.txt").read_text(encoding="utf-8")
    t = t[t.index("Programa de Liberación Comercial Colombia, Paraguay y Venezuela"):t.index("Programa de Liberación Comercial Colombia, Uruguay y Venezuela")] \
        + t[t.index("Programa de Liberación Comercial Ecuador y Paraguay"):t.index("Programa de Liberación Comercial Ecuador y Uruguay")]
    ano, actual = {"D6": 2005, "D7": 2005, "D14": 2005, "D15": 2005}, None
    for l in t.splitlines():
        m = re.search(r"como ([A-D]\d+)", l)
        if m:
            actual = m[1]
        c = l.split("\t")
        if re.fullmatch(r"[A-D]\d+\.[a-k]", c[0]):
            v = [x for x in c[2:] if re.match(r"\d+", x)]
            assert v[-1].startswith("100"), l
            ano[c[0]] = max(2005, 2003 + next(i for i, x in enumerate(v, 1) if x.startswith("100")))
        elif actual and len(c) > 3 and c[-1] == "100" and all(x.isdigit() for x in c):
            ano[actual] = 2003 + len(c)
    return ano


def _ace59(lista, col, apendice):
    ano, ap = _ano_ace59(), {}
    ultimo = None
    for c in _filas(apendice):
        cod, nota = _codigo(c[3]), c[4].lower()
        if not nota:
            a = ano[cod] if cod else NUNCA
        elif "continuar" in nota and "fija" not in nota:
            f = [int(x) for x in re.findall(r"20\d\d", nota)]
            a = max(ano[cod], max(f))
        else:
            a = NUNCA                              # preferencia fija, cupo o programa que no se aplica
        ap[c[0]] = max(ap.get(c[0], 0), a)
    out, sin = {}, []
    for c in _filas(lista):
        k, nota = c[col], c[col + 1].strip(".")
        if k.lower().startswith("ver ap"):
            if c[0] not in ap:
                sin.append(c[0])
            out[c[0]] = ap.get(c[0], NUNCA)
        else:
            out[c[0]] = NUNCA if nota == "(1)" else ano[_codigo(k)]
    return out, sin


def ace59():
    listas = {"Ecuador a Paraguay": ("anexo_ii_ap_1_ec.txt", 6, "anexo_ii_ap_3_7.txt"), "Venezuela a Paraguay": ("anexo_ii_ap_1_ve.txt", 6, "anexo_ii_ap_3_11.txt"),
              "Paraguay a Ecuador": ("anexo_ii_ap_2_py.txt", 4, "anexo_ii_ap_4_8.txt"), "Paraguay a Venezuela": ("anexo_ii_ap_2_py.txt", 6, "anexo_ii_ap_4_9.txt")}
    d = {k: _ace59(*v) for k, v in listas.items()}
    for k, (v, sin) in d.items():
        assert len(v) == 6524
        if sin:
            print("  ACE 59,", k, "sin fila en el apéndice:", sin)
    t = acumulado({k: list(v.values()) for k, (v, _) in d.items()}, 2005, 2019)
    u = t.iloc[-1]
    return dict(tabla=t, datos=d, titulo=f"Con Ecuador y Venezuela, el gran salto a 100% fue entre 2013 y 2018; Ecuador le abrió a Paraguay {pt(u.iloc[1])} de los productos",
                intro="% de los 6.524 productos de cada lista (NALADISA 1996) con 100% de preferencia cada año, según los cronogramas del Acuerdo.",
                fuente="ACE 59, Anexo II y sus Apéndices 1, 2, 3.7, 3.11, 4.8 y 4.9 (ALADI)",
                notas="Rige con Paraguay desde el 19/04/2005. No llegan a 100% los productos con preferencia fija, con cupo, que no se desgravan (artículo 24) o cuyo programa quedó sin fecha. Colombia no está: tiene su propio acuerdo, el ACE 72.")


# ---------------------------------------------------------------- margen por grupo de productos
def ace35():
    v = {"Calendario general": {1996: 40, 1997: 48, 1998: 55, 1999: 63, 2000: 70, 2001: 78, 2002: 85, 2003: 93, 2004: 100},
         "Anexo 3": {1996: 0, 2000: 14, 2001: 28, 2002: 43, 2003: 57, 2004: 72, 2005: 86, 2006: 100},
         "Anexo 8": {1996: 0, 2007: 17, 2008: 33, 2009: 50, 2010: 67, 2011: 83, 2012: 100},
         "Trigo y harina de trigo (Anexo 9)": {1996: 0, 2008: 8.3, 2009: 16.6, 2010: 24.9, 2011: 33.3, 2012: 49.9, 2013: 66.6, 2014: 83.3, 2015: 100}}
    return dict(tabla=escalera(v, 1996, 2016), titulo="Con Chile, el calendario general llegó a 100% en 2004; el trigo y la harina de trigo fueron los últimos, en 2015",
                intro="Preferencia (% de rebaja del arancel) por año, según el grupo de productos.", fuente="ACE 35, artículo 2, y Protocolo 44, artículo 2 (ALADI)",
                notas="Son cuatro de los calendarios del Acuerdo. El Anexo 2 llegó a 100% en 2006 y el Anexo 6, en 2011. Los Anexos 1, 5, 7 y 10 tienen preferencias por producto. Varios protocolos adelantaron la rebaja de algunos productos. Las mercaderías usadas quedan fuera.")


def ace36():
    v = {"Calendario general": {1997: 30, 1998: 35, 1999: 40, 2000: 45, 2001: 50, 2002: 60, 2003: 70, 2004: 80, 2005: 90, 2006: 100},
         "Anexo 4": {1997: 10, 2002: 20, 2003: 40, 2004: 60, 2005: 80, 2006: 100},
         "Anexo 5": {1997: 0, 2005: 10, 2006: 20, 2007: 30, 2008: 40, 2009: 60, 2010: 80, 2011: 100},
         "Anexo 6": {1997: 0, 2005: 10, 2009: 20, 2010: 30, 2011: 40, 2012: 60, 2013: 80, 2014: 100}}
    return dict(tabla=escalera(v, 1997, 2015), titulo="Con Bolivia, casi todo llegó a 100% en 2006; los productos del Anexo 6 fueron los últimos, en 2014",
                intro="Preferencia (% de rebaja del arancel) por año, según el grupo de productos.", fuente="ACE 36, artículo 2 (ALADI)",
                notas="El calendario empieza el 28/02/1997. Los Anexos 1, 2 y 3 parten de otro porcentaje y también llegan a 100% en 2006; el Anexo 7 tiene 100% desde el inicio. El Protocolo 14 (2002) adelantó la rebaja de algunos productos y Bolivia eliminó la de seis códigos.")


def escalera(v, desde, hasta):
    return pd.DataFrame([{"AÑO": a, **{k: x[max(y for y in x if y <= a)] for k, x in v.items()}} for a in range(desde, hasta + 1)])


# ---------------------------------------------------------------- preferencia fija
def _bandas(s):
    s = pd.to_numeric(s.str.replace(",", "."))
    return ["100%" if x == 100 else "De 50% a 99%" if x >= 50 else "De 1% a 49%" if x > 0 else "0%" for x in s]


BANDAS = ["100%", "De 50% a 99%", "De 1% a 49%", "0%"]


def ace62():
    cu = leer("ace62/tablas/anexo_ii_cuba_otorga_al_mercosur.csv").PARAGUAY_PREFERENCIA_FINAL
    py = leer("ace62/tablas/anexo_i_mercosur_otorga_a_cuba.csv").PARAGUAY_PREFERENCIA_FINAL
    print("  ACE 62 sin preferencia escrita:", (cu == "").sum(), (py == "").sum())
    t = niveles({"Cuba a Paraguay": _bandas(cu[cu != ""]), "Paraguay a Cuba": _bandas(py[py != ""])}, BANDAS)
    return dict(tabla=t, titulo=f"Cuba le da 100% a Paraguay en {pt(t.loc[0, '100%'])} de los productos de su lista; Paraguay a Cuba, en {pt(t.loc[1, '100%'])} de la suya",
                intro=f"% de los productos de cada lista según su preferencia final ({n(t.PRODUCTOS[0])} en la de Cuba y {n(t.PRODUCTOS[1])} en la de Paraguay).",
                fuente="ACE 62, Anexos I, II y III (ALADI)", notas="Los calendarios terminaron en 2011. Los productos que no están en las listas no tienen preferencia. Un producto de la lista de Paraguay no tiene porcentaje escrito y no se cuenta.")


def _col(cod, nota, det):
    if cod in "ABCDE" and cod:
        return "Fuera del programa" if nota == "(1)" else "100%"
    if not cod.startswith("Ver Ap"):
        return "Fuera del programa"
    r = set()
    for x in det.split(" | "):
        if re.search(r"preferencia fija", x) and not re.search("tonelada|kilo|contingente", x, re.I):
            r.add("Fija, menos de 100%")
        elif re.search("tonelada|kilo|contingente|cuando las Partes|Ver nota", x, re.I):
            r.add("Distinta según el producto o con cupo")
        else:
            assert re.search(r"(: |^)[A-E]$", x.strip()), x
            r.add("100%")
    return r.pop() if len(r) == 1 else "Distinta según el producto o con cupo"


def ace72():
    d = leer("ace72/tablas/preferencias_paraguay_colombia.csv")
    orden = ["100%", "Fija, menos de 100%", "Distinta según el producto o con cupo", "Fuera del programa"]
    t = niveles({"Colombia a Paraguay": [_col(*x) for x in zip(d.COLOMBIA_A_PARAGUAY, d.COLOMBIA_NOTA, d.COLOMBIA_DETALLE)],
                 "Paraguay a Colombia": [_col(*x) for x in zip(d.PARAGUAY_A_COLOMBIA, d.PARAGUAY_NOTA, d.PARAGUAY_DETALLE)]}, orden)
    return dict(tabla=t, titulo=f"Con Colombia, más de nueve de cada diez productos tienen 100% de preferencia en los dos sentidos",
                intro=f"% de los {n(len(d))} productos (NALADISA 1996) según la preferencia que tienen hoy: {p(t.loc[0, '100%'])} con 100% al entrar a Colombia y {p(t.loc[1, '100%'])} al entrar a Paraguay.", fuente="ACE 72, Anexo II y sus apéndices (ALADI)",
                notas="Cuando el Acuerdo entró en vigor para Paraguay (29/01/2019), las categorías A a E ya daban 100%. Algunas notas dejan afuera autopartes reconstruidas, vehículos que no son nuevos y desechos farmacéuticos. Las mercaderías usadas quedan fuera del programa.")


def india():
    a = leer("india/tablas/anexo_2_india_otorga_al_mercosur.csv").MARGEN_PREFERENCIA_PCT + "%"
    b = leer("india/tablas/anexo_1_mercosur_otorga_a_india.csv").MARGEN_PREFERENCIA_PCT + "%"
    t = niveles({"India al MERCOSUR": list(a), "MERCOSUR a India": list(b)}, ["100%", "20%", "10%"])
    return dict(tabla=t, titulo=f"India da sobre todo 20% de rebaja ({pt(t.loc[0, '20%'])} de su lista) y el MERCOSUR, 10% ({pt(t.loc[1, '10%'])} de la suya)",
                intro=f"% de los productos de cada lista según su preferencia ({n(len(a))} productos en la de India y {n(len(b))} en la del MERCOSUR).",
                fuente="Acuerdo MERCOSUR–India, Anexos I y II", notas="Son preferencias fijas: no aumentan con los años. Los productos que no están en las listas no tienen preferencia. Unos pocos productos con cupo son solo para Paraguay.")


def sacu():
    a, b = (leer(f"sacu/tablas/{f}.csv").PREFERENCIA_PARAGUAY for f in ("anexo_ii_sacu_otorga_al_mercosur", "anexo_i_mercosur_otorga_a_sacu"))
    f = lambda s: [x + "%" if x else "Sin preferencia con Paraguay" for x in s]
    t = niveles({"SACU a Paraguay": f(a), "Paraguay a la SACU": f(b)}, ["100%", "50%", "25%", "10%", "Sin preferencia con Paraguay"])
    return dict(tabla=t, titulo=f"La SACU le da 100% a Paraguay en {pt(t.loc[0, '100%'])} de los productos de su lista; Paraguay a la SACU, en {pt(t.loc[1, '100%'])} de la suya",
                intro=f"% de los productos de cada lista según su preferencia ({n(len(a))} productos en la de la SACU y {n(len(b))} en la del MERCOSUR).",
                fuente="Acuerdo MERCOSUR–SACU, Anexos I y II", notas="Son preferencias fijas: no aumentan con los años. Los productos que no están en las listas no tienen preferencia. SACU: Sudáfrica, Botsuana, Esuatini, Lesoto y Namibia.")


def aapr38():
    a, b = (leer(f"aapr38/tablas/{f}.csv").PREFERENCIA_PCT for f in ("mexico_a_paraguay_naladisa_1993", "paraguay_a_mexico_naladisa_1993"))
    t = niveles({"México a Paraguay": _bandas(a), "Paraguay a México": _bandas(b)}, BANDAS)
    return dict(tabla=t, titulo=f"México le da 100% a Paraguay en {pt(t.loc[0, '100%'])} de los productos de su lista; Paraguay a México, en {pt(t.loc[1, '100%'])} de la suya",
                intro=f"% de los productos de cada lista según su preferencia ({n(len(a))} productos en la de México y {n(len(b))} en la de Paraguay).",
                fuente="AAP.R N° 38, listas de preferencias en NALADISA 1993 (ALADI)",
                notas="Son preferencias fijas. Se cuenta cada fila de la lista: un mismo código puede tener varias, según el producto. Los productos que no están en las listas no tienen preferencia.")


def sgpc():
    s = pd.to_numeric(leer("sgpc/tablas/mercosur_lista_vigente.csv").MARGEN_PREFERENCIA_PCT)
    c = s.value_counts().sort_index()
    t = pd.DataFrame({"PREFERENCIA": [f"Rebaja de {x}%" for x in c.index], "PRODUCTOS": c.values})
    return dict(tabla=t, clase="barras", titulo=f"En el SGPC, el MERCOSUR da rebajas de 10% a 100%; la más común es de {c.idxmax()}%",
                intro=f"Cantidad de productos de la lista vigente del MERCOSUR según su preferencia ({len(s)} productos en total).", fuente="SGPC, lista de concesiones del MERCOSUR",
                notas="Es lo que da el MERCOSUR. Las listas de los demás países son de 1988 y están enlazadas en esta página. Los resultados de la Ronda de São Paulo no están en vigor.")


def arpar4():
    d = leer("arpar4/tablas/porcentajes_paraguay.csv")
    t = pd.DataFrame({"PAÍS": d.PAIS, "Paraguay recibe": pd.to_numeric(d.PARAGUAY_RECIBE_PCT), "Paraguay da": pd.to_numeric(d.PARAGUAY_OTORGA_PCT)})
    t = t.sort_values(["Paraguay recibe", "PAÍS"], ascending=[False, True])
    rige = t[~t["PAÍS"].isin(["Bolivia", "Chile", "Perú"])]          # con esos tres no se aplica, según la ficha descriptiva de la ALADI
    assert len(rige) == 9 and (rige["Paraguay recibe"] > rige["Paraguay da"]).all()
    return dict(tabla=t, clase="dobles", titulo="En la Preferencia Arancelaria Regional, Paraguay recibe más de lo que da en los nueve países con los que se aplica, según la ficha de la ALADI",
                intro="Rebaja del arancel en %, por país, para los productos que cada país no exceptúa.", fuente="AR.PAR N° 4 y Segundo Protocolo (ALADI)",
                notas="Según la ficha de la ALADI, la PAR no se aplica entre Paraguay y Bolivia, Chile ni Perú; están en el gráfico porque el consolidado de la ALADI de 2023 los muestra; con Colombia, Ecuador y Venezuela se usa solo si es mayor que la de los otros acuerdos.")


def aram3():
    d = leer("aram3/tablas/resumen_por_pais.csv")
    t = pd.DataFrame({"PAÍS": d.PAIS, "PRODUCTOS": pd.to_numeric(d.PRODUCTOS)}).sort_values("PRODUCTOS", ascending=False)
    assert t.PRODUCTOS.iloc[0] > t.PRODUCTOS.iloc[1:].sum()
    return dict(tabla=t, clase="barras", titulo=f"Brasil tiene la lista más larga para Paraguay: {n(t.PRODUCTOS.iloc[0])} productos, más que los otros once países juntos",
                intro="Cantidad de productos en la lista de cada país. Es una preferencia en un solo sentido: Paraguay no da nada a cambio.", fuente="AR.AM N° 3 y sus protocolos (ALADI)",
                notas="Una parte de los productos tiene cupo o condiciones. Las listas usan distintas versiones de la nomenclatura, así que las cantidades son una referencia.")


def taiwan():
    d = leer("taiwan/tablas/productos_del_acuerdo.csv")
    f = d.VIGENCIA.str.extract(r"(\d{4})$")[0]
    x = d[f.notna()].assign(A=pd.to_numeric(f))
    tw, general = x.QUIEN_APLICA_EL_ARANCEL == "Taiwán", x.ARANCEL_SEGUN_EL_TEXTO.str.contains("NMF")
    t = pd.DataFrame([{"AÑO": a, "Taiwán": int((tw & (x.A <= a)).sum()),
                       "Paraguay, con el arancel general": int((~tw & general & (x.A <= a)).sum()),
                       "Paraguay, con arancel fijado en el acuerdo": int((~tw & ~general & (x.A <= a)).sum())} for a in range(2018, 2027)])
    u = t.iloc[-1]
    falta = d[f.isna()]
    assert list(falta.QUIEN_APLICA_EL_ARANCEL) == ["Paraguay"] and not (tw & general).any()
    repetidos = int(d[d.QUIEN_APLICA_EL_ARANCEL == "Taiwán"].CODIGO.duplicated().sum())
    assert repetidos == 1
    return dict(tabla=t, clase="cuenta", titulo=f"Taiwán incluyó {u.iloc[1]} productos en el acuerdo; Paraguay fijó el arancel de {u.iloc[3]} y mantiene el general en otros {u.iloc[2]}",
                intro="Cantidad acumulada de productos incluidos en el acuerdo, por año, según quién aplica el arancel.", fuente="Ley 5.932/2017 y decisiones del Comité Conjunto",
                notas=f"Con el arancel general (NMF) no hay rebaja. Falta {len(falta)} producto con arancel fijado por Paraguay, de la Decisión N° 5: el MIC no publica su fecha de vigencia. Un código de Taiwán está dos veces. Las listas usan distintas nomenclaturas, así que las cantidades son una referencia.")


TODOS = dict(ace35=ace35, ace36=ace36, ace59=ace59, ace62=ace62, ace72=ace72, ace74=ace74, aapr38=aapr38, aram3=aram3, arpar4=arpar4, efta=efta, egipto=egipto,
             india=india, israel=israel, sacu=sacu, sgpc=sgpc, singapur=singapur, taiwan=taiwan, ue=ue)

SECCION = dict(ace35="Cuánto tardó el libre comercio con Chile", ace36="Cuánto tardó el libre comercio con Bolivia", ace59="Cuánto tardó el libre comercio con Ecuador y Venezuela",
               ace62="Cuánta preferencia se dan Cuba y Paraguay", ace72="Cuánta preferencia se dan Colombia y Paraguay", ace74="Cuánto tardó la apertura del sector automotor",
               aapr38="Cuánta preferencia se dan México y Paraguay", aram3="Cuántos productos abre cada país", arpar4="Cuánto recibe y cuánto da Paraguay", efta="Cuánto tardaría la apertura del MERCOSUR",
               egipto="Cuánto tardó el libre comercio con Egipto", india="Cuánta preferencia se dan India y el MERCOSUR", israel="Cuánto tardó el libre comercio con Israel",
               sacu="Cuánta preferencia se dan la SACU y Paraguay", sgpc="Cuánta preferencia da el MERCOSUR en el SGPC", singapur="Cuánto tarda la apertura con Singapur",
               taiwan="Cómo creció la lista de productos", ue="Cuánto tarda la apertura con la Unión Europea")
PAGINA = g.RAIZ / "python" / "datos" / "graficos_acuerdos.json"      # lo que necesita python/paginas.py


def tamano(r):
    return {"calendario": 440, "niveles": 330, "barras": 440, "dobles": 470}[r["tipo"]]


def clasificar(r):
    """Completa el tipo de gráfico y sus opciones, con los mismos colores en todas las páginas."""
    t, clase = r["tabla"], r.get("clase")
    if clase == "barras":
        r.update(tipo="barras", dw="d3-bars", ver={"base-color": AZUL, "value-label-format": "0,0", "value-label-alignment": "left", "thick": True, "rules": False})
    elif clase == "dobles":
        r.update(tipo="dobles", dw="d3-range-plot", ver={"range-extent": "custom", "custom-range": ["0", "50"], "range-value-labels": "both", "x-grid-format": "0%", "label-first-range": True,
                                                       "show-color-key": True, "base-color": ROSA, "base-color2": AZUL, "range-color": "fixed", "fixed-range-color": "#cfc5c7"})
    elif "LISTA" in t:
        cols = list(t.columns[2:])
        tonos = [AZUL, "#4f7a97", "#86a3b8", "#b3c6d3"]
        usar = tonos[:len(cols) - 1] + ["#b0a5a7"] if cols[-1] != "10%" else tonos[:len(cols)]
        r.update(tipo="niveles", dw="d3-bars-stacked", ver={"custom-colors": dict(zip(cols, usar)), "value-label-format": "0", "show-color-key": True, "thick": True,
                                                         "stack-percentages": False, "label-alignment": "left"})
    else:
        cols = list(t.columns[1:])
        colores = [AZUL, VERDE, ROSA, GRIS][:len(cols)]
        ver = {"custom-colors": dict(zip(cols, colores)), "lines": {c: {"width": "style2"} for c in cols}, "interpolation": "step-after", "labeling": "right" if len(cols) < 4 else "top",
               "label-colors": True, "label-margin": 150, "x-tick-format": "YYYY", "tooltip-x-format": "YYYY"}
        if clase != "cuenta":
            ver.update({"custom-range-y": ["0", "100"], "y-grid-format": "0%", "tooltip-number-format": "0.[0]%"})
        else:
            ver.update({"custom-range-y": ["0", ""], "y-grid-format": "0", "tooltip-number-format": "0"})
        if t.columns[0] != "AÑO":
            ver.update({"x-tick-format": "0", "tooltip-x-format": "0"})
        r.update(tipo="calendario", dw="d3-lines", ver=ver)
    return r


def alternativo(r):
    """Texto para lectores de pantalla: el hallazgo y qué muestra."""
    return f"{r['titulo']}. {r['intro']}"


def escribir(k, r):
    carpeta = DOCS / k / "tablas"
    carpeta.mkdir(exist_ok=True)
    ruta = carpeta / f"grafico_{k}.csv"
    r["tabla"].to_csv(ruta, index=False, encoding="utf-8-sig")
    convertir(ruta)


def subir(k, r):
    w = r["tabla"].drop(columns=[c for c in ("PRODUCTOS",) if "LISTA" in r["tabla"]])
    w = w.rename(columns={"AÑO": "Año", "AÑO_DESDE_LA_VIGENCIA": "Año desde la vigencia", "LISTA": "Lista", "PAÍS": "País", "PREFERENCIA": "Preferencia", "PRODUCTOS": "Productos"})
    if w.columns[0] == "Año":
        w["Año"] = w["Año"].astype(str)
    numero = {} if r["tipo"] in ("barras", "dobles") or r.get("clase") == "cuenta" else {"number-format": "0.[0]"}
    g.grafico(k, r["dw"], r["titulo"], w,
              {"intro": r["intro"], "source-name": r["fuente"] + ". Cálculo de esta página", "source-url": f"{SITIO}{k}/", "aria-description": alternativo(r), **numero},
              r["ver"], r["notas"])


if __name__ == "__main__":
    pedidos = [a for a in sys.argv[1:] if not a.startswith("--")] or list(TODOS)
    for k in pedidos:
        r = clasificar(TODOS[k]())
        escribir(k, r)
        print("##", k, "|", r["titulo"])
        if "--subir" in sys.argv:
            subir(k, r)
            d = json.loads(PAGINA.read_text(encoding="utf-8")) if PAGINA.exists() else {}
            d[k] = {"id": json.loads(g.IDS.read_text())[k], "seccion": SECCION[k], "titulo": r["titulo"], "alternativo": alternativo(r), "alto": tamano(r)}
            PAGINA.write_text(json.dumps(dict(sorted(d.items())), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

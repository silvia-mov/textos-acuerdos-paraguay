"""Sección «El arancel de … para los demás países» con los aranceles de la OMC (Tariff & Trade Data): arancel NMF
aplicado por subpartida de 6 dígitos y arancel consolidado. Muestra el promedio, cuántos productos entran libres,
dónde se concentran los aranceles altos (por capítulo del Sistema Armonizado) y el techo consolidado."""
import html
from pathlib import Path

import pandas as pd

DATOS = Path(__file__).resolve().parent / "datos" / "omc"
CAP = {"01": "Animales vivos", "02": "Carne", "03": "Pescado", "04": "Lácteos, huevos y miel", "05": "Otros productos animales",
       "06": "Plantas y flores", "07": "Hortalizas", "08": "Frutas", "09": "Café, té y especias", "10": "Cereales",
       "11": "Harinas y almidones", "12": "Semillas oleaginosas", "13": "Gomas y resinas", "14": "Materias trenzables",
       "15": "Grasas y aceites", "16": "Preparaciones de carne y pescado", "17": "Azúcar y confitería", "18": "Cacao",
       "19": "Preparaciones de cereales", "20": "Preparaciones de hortalizas y frutas", "21": "Preparaciones alimenticias diversas",
       "22": "Bebidas y alcohol", "23": "Residuos y alimentos para animales", "24": "Tabaco", "25": "Sal, piedras y cemento",
       "26": "Minerales metalíferos", "27": "Combustibles", "28": "Químicos inorgánicos", "29": "Químicos orgánicos",
       "30": "Medicamentos", "31": "Abonos", "32": "Tintas y pinturas", "33": "Perfumería y cosméticos", "34": "Jabones y ceras",
       "35": "Albúminas y colas", "36": "Explosivos y fósforos", "37": "Productos fotográficos", "38": "Productos químicos diversos",
       "39": "Plásticos", "40": "Caucho", "41": "Cueros", "42": "Artículos de cuero y bolsos", "43": "Peletería", "44": "Madera",
       "45": "Corcho", "46": "Cestería", "47": "Pasta de papel", "48": "Papel y cartón", "49": "Libros e impresos", "50": "Seda",
       "51": "Lana", "52": "Algodón", "53": "Otras fibras vegetales", "54": "Filamentos sintéticos", "55": "Fibras sintéticas",
       "56": "Guata y cordeles", "57": "Alfombras", "58": "Tejidos especiales", "59": "Tejidos técnicos", "60": "Tejidos de punto",
       "61": "Prendas de punto", "62": "Prendas que no son de punto", "63": "Otros artículos textiles", "64": "Calzado",
       "65": "Sombreros", "66": "Paraguas", "67": "Plumas y flores artificiales", "68": "Manufacturas de piedra",
       "69": "Cerámica", "70": "Vidrio", "71": "Joyería", "72": "Hierro y acero", "73": "Manufacturas de hierro y acero",
       "74": "Cobre", "75": "Níquel", "76": "Aluminio", "78": "Plomo", "79": "Cinc", "80": "Estaño", "81": "Otros metales",
       "82": "Herramientas", "83": "Manufacturas de metal diversas", "84": "Máquinas", "85": "Material eléctrico",
       "86": "Ferrocarriles", "87": "Vehículos", "88": "Aeronaves", "89": "Barcos", "90": "Instrumentos", "91": "Relojes",
       "92": "Instrumentos musicales", "93": "Armas", "94": "Muebles", "95": "Juguetes", "96": "Manufacturas diversas",
       "97": "Obras de arte"}
e = html.escape


def num(x, d=1):
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def seccion(pais, socio, carpeta, docs, contexto="", textos=None):
    """textos: función opcional (a, b) que devuelve {número de tarjeta: texto} para cambiar la explicación de un país."""
    a = pd.read_csv(DATOS / f"{pais}_nmf_aplicado_2026.csv", dtype={"product_code": str})
    b = pd.read_csv(DATOS / f"{pais}_consolidado.csv", dtype={"product_code": str})
    v = a.value.dropna()
    anio = int(a.year.max())
    libres, n = int((v == 0).sum()), len(v)
    altos = int((v >= 20).sum())
    techo = b.value.median()
    a["cap"] = a.product_code.str[:2]
    g = a.groupby("cap").value.agg(["mean", "count"]).query("count >= 5").sort_values("mean", ascending=False).head(8)
    mx = g["mean"].max()
    barras = "".join(f'<div class="gb"><div class="gt"><span><span class="chica">Cap. {c} ·</span> {e(CAP.get(c, c))}</span>'
                     f'<b>{num(r["mean"])}%</b></div><div class="gk"><div style="width:{100 * r["mean"] / mx:.0f}%"></div></div></div>'
                     for c, r in g.iterrows())
    out = a[["product_code", "value"]].rename(columns={"product_code": "SA_6_DIGITOS", "value": "NMF_APLICADO"}).merge(
        b[["product_code", "value"]].rename(columns={"product_code": "SA_6_DIGITOS", "value": "CONSOLIDADO_OMC"}), on="SA_6_DIGITOS", how="outer")
    out["CONSOLIDADO_OMC"] = out.CONSOLIDADO_OMC.round(2)
    out["NMF_APLICADO"] = out.NMF_APLICADO.round(2)
    # cada columna dice en qué edición del Sistema Armonizado están sus códigos
    ed_a, ed_b = ("_y_".join("SA_20" + x[2:] for x in sorted(t.classification_version.unique())) for t in (a, b))
    (docs / carpeta / "tablas").mkdir(exist_ok=True)
    out.sort_values("SA_6_DIGITOS").rename(columns={"NMF_APLICADO": f"NMF_APLICADO_{anio}_{ed_a}", "CONSOLIDADO_OMC": f"CONSOLIDADO_OMC_{ed_b}"}).to_csv(docs / carpeta / "tablas" / f"aranceles_{pais}_omc.csv", index=False, encoding="utf-8-sig")
    tarjetas = [
        (f"{num(v.mean())}%", f"Arancel general (NMF) promedio en {anio}", f"Promedio simple de {num(n, 0)} subpartidas. Con el acuerdo, Paraguay entra con 0% en casi todo."),
        (f"{num(100 * libres / n, 0)}%", "Productos que entran libres para todos", f"{num(libres, 0)} subpartidas con arancel 0. En el resto, la rebaja del acuerdo reduce lo que se paga."),
        (f"{num(100 * altos / n, 0)}%", "Productos con arancel de 20% o más", f"{num(altos, 0)} de {num(n, 0)} subpartidas."),
        (f"{num(techo, 0)}%", "Techo consolidado en la OMC", "Es el valor más frecuente. Cada producto tiene su propio techo: lo máximo que se puede cobrar a quienes no tienen acuerdo."),
    ]
    for i, t in (textos(out.NMF_APLICADO, out.CONSOLIDADO_OMC) if textos else {}).items():
        tarjetas[i] = (*tarjetas[i][:2], t)
    cards = "".join(f'<div class="card"><div class="v">{v_}</div><h3>{h}</h3><p>{p}</p><div class="src">OMC, Tariff &amp; Trade Data</div></div>'
                    for v_, h, p in tarjetas)
    return (f'<h2>El arancel de {socio} para los demás países</h2>\n<p>{contexto}</p>\n<div class="disp dos">{cards}</div>\n'
            f'<h3>Los capítulos con el promedio más alto</h3>\n<div class="card"><div class="grupos">{barras}</div>'
            '<p class="note">Arancel NMF aplicado promedio por capítulo del Sistema Armonizado (capítulos con 5 subpartidas o más). '
            f'Aranceles por subpartida: <a href="tablas/aranceles_{pais}_omc.csv" download>CSV</a> · <a href="tablas/aranceles_{pais}_omc.xlsx" download>Excel</a>. '
            'Fuente: OMC, Tariff &amp; Trade Data (descargado el 26/11/2026). El arancel aplicado de la OMC no incluye las preferencias de los acuerdos.</p></div>\n'
            + competidores(pais, socio))


TRAD = [("Comprehensive and Progressive Agreement for Trans-Pacific Partnership (CPTPP)", "CPTPP (Acuerdo Transpacífico)"),
        ("Common Market for Eastern and Southern Africa (COMESA) - Accession of Seychelles", "COMESA (adhesión de Seychelles)"),
        ("Chile- Tariff preferences for Least developed countries (LDC)", "Preferencias para países menos adelantados"),
        ("EU - Colombia and Peru - Accession of Ecuador", "Unión Europea"), ("United Kingdom - Colombia, Ecuador and Peru", "Reino Unido"),
        ("Colombia - Northern Triangle (El Salvador, Guatemala, Honduras)", "Triángulo Norte (El Salvador, Guatemala, Honduras)"),
        ("Chile - Guatemala (Chile - Central America)", "Guatemala"), ("Chile - Nicaragua (Chile - Central America)", "Nicaragua"),
        ("Chile - Honduras under Chile - Central America trade agreement", "Honduras"), ("Pacific Alliance", "Alianza del Pacífico"),
        ("EU-", "Unión Europea -"), ("United States", "Estados Unidos"), ("United Kingdom", "Reino Unido"), ("Korea, Republic of", "Corea del Sur"),
        ("Hong Kong, China", "Hong Kong"), ("Viet Nam", "Vietnam"), ("Türkiye", "Turquía"), ("Mexico", "México"), ("Peru", "Perú"),
        ("Japan", "Japón"), ("Thailand", "Tailandia"), ("Malaysia", "Malasia"), ("Panama", "Panamá"), ("Canada", "Canadá"),
        ("free trade agreement", ""), ("trade agreement", "")]


def nombre_es(t, pais_es):
    for a, b in TRAD:
        t = t.replace(a, b)
    partes = [p.strip() for p in t.split(" - ")]
    otros = [p for p in partes if p and p != pais_es] or partes
    return " - ".join(otros).strip(" -")


FALTAN = {"chile": " y los de Chile con Estados Unidos, la Unión Europea, Canadá y México"}


def competidores(pais, socio):
    """Quién más entra con preferencia al mercado del socio (indicadores de la OMC, promedio simple)."""
    p = DATOS / f"{pais}_preferenciales.csv"
    if not p.exists():
        return ""
    d = pd.read_csv(p).drop_duplicates("duty_scheme_name")
    d["N"] = [nombre_es(t, socio) for t in d.duty_scheme_name]
    d = d.sort_values("simple_average")
    filas = "".join(f'<tr><td>{e(r.N)}</td><td>{num(r.simple_average, 2)}%</td></tr>' for r in d.itertuples())
    return (f'<h3>Quién más entra a {socio} con preferencia</h3>\n<p class="chica">Acuerdos de {socio} notificados a la OMC y el promedio '
            'simple de sus aranceles preferenciales: cuenta igual cada producto y no mide lo que se pagó. La lista es la que trae esa base y no está completa: faltan, por ejemplo, los acuerdos del '
            f'MERCOSUR{FALTAN.get(pais, "")}.</p>\n<div class="tw"><table class="num"><thead><tr><th>Socio</th><th>Arancel preferencial, promedio simple</th></tr></thead><tbody>'
            + filas + '</tbody></table></div><p class="note">Fuente: OMC, Tariff &amp; Trade Data, indicadores de aranceles preferenciales (2026).</p>')

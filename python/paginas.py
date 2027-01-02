"""Genera las páginas de cada acuerdo (docs/aceNN/index.html), la portada (docs/index.html) y el sitemap.

El contenido que Google tiene que leer (resumen, fechas, disposiciones para Paraguay, lista de documentos) se escribe
en el HTML; los buscadores (texto y productos) cargan los JSON de cada carpeta.
Uso: python3 python/paginas.py   (las páginas del ACE 72 y del SGP son aparte: docs/ace72/index.html y docs/sgp/index.html)
"""
import html
import json
import re
from pathlib import Path

import pandas as pd

import uso
import linea_svg
import aranceles
from csv_a_excel import convertir

RAIZ = Path(__file__).resolve().parent.parent
DOCS = RAIZ / "docs"
URL = "https://silvia-mov.github.io/textos-acuerdos-paraguay/"
e = html.escape


def preferencias_ace58():
    """Buscador del ACE 58: una fila por código, con todos sus tratamientos (Apéndices VII y VIII) y la NCM actual."""
    tab = DOCS / "ace58/tablas"
    lee = lambda n: pd.read_csv(tab / f"{n}.csv", dtype=str, encoding="utf-8-sig").fillna("")
    d, v, n = lee("preferencias_paraguay_peru"), lee("tratamientos_apendices_VII_VIII"), lee("correlacion_naladisa96_ncm")
    v = v[v.EN_LISTA_ACTUALIZADA == "sí"]
    ncm = dict(zip(n.NALADISA_96, zip(n.CODIGOS_NCM, n.NCM_A_CONFIRMAR)))
    filas = []
    for r in d.itertuples():
        lados = []
        for pre, pais in (("PERU", "Perú"), ("PARAGUAY", "Paraguay")):
            sub = v[(v.NALADISA_96 == r.NALADISA_96) & (v.OTORGANTE == pais)] if getattr(r, f"{pre}_CATEGORIA").startswith("Remisión") else v[:0]
            lados.append([getattr(r, f"{pre}_{c}") for c in ("CRONOGRAMA", "TRATAMIENTO", "CIEN_DESDE", "PROTOCOLO", "NOTA")] +
                         [[[s.DESCRIPCION_ESPECIFICA, s.CRONOGRAMA, s.MARGEN_INICIAL, s.OBSERVACIONES] for s in sub.itertuples()],
                          [getattr(r, f"{pre}_ALADI_{c}") for c in ("PREFERENCIA", "OBSERVACION", "COINCIDE")]] +
                         ([[r.PERU_SUNAT_PREFERENCIA, r.PERU_SUNAT_ARANCEL_GENERAL, r.PERU_SUNAT_COINCIDE] + ([r.PERU_SUNAT_COBERTURA_ARANCEL] if ":" in r.PERU_SUNAT_COBERTURA_ARANCEL else [])] if pre == "PERU" else []))
        variantes = " ".join(" ".join(s) for lado in lados for s in lado[5])
        notas = " ".join(dict.fromkeys(x for lado in lados for x in (lado[1], lado[4], "no coincide" if {"no", "la ALADI registra preferencia"} & {x[2] for x in lado[6:]} else "", "cobertura parcial" if len(lado) > 7 and "".join(lado[7][3:]).startswith("cobertura parcial") else "") if x))
        filas.append([r.NALADISA_96, f"{r.DESCRIPCION} {variantes} {notas}", r.DESCRIPCION, *lados, *ncm[r.NALADISA_96]])
    (DOCS / "ace58/preferencias.json").write_text(json.dumps(filas, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return filas


def cifras_ace58():
    """Cifras de la página del ACE 58, contadas en las mismas tablas que se descargan."""
    lee = lambda n: pd.read_csv(DOCS / "ace58" / f"{n}.csv", dtype=str, encoding="utf-8-sig").fillna("")
    d, cat = lee("tablas/preferencias_paraguay_peru"), lee("catalogo")
    t = d[d.TEXTIL != ""]
    con = t[t.TEXTIL == "con requisito de origen"]
    sus, usado = t[t.PERU_TRATAMIENTO == "Programa suspendido"], t[t.PERU_TRATAMIENTO == "Bien usado"]
    assert len(con) + len(sus) + len(usado) == len(t) and len(usado) == 1 and (sus.PARAGUAY_TRATAMIENTO == "Programa suspendido").all()
    cob, sin_aladi = d.PERU_SUNAT_COBERTURA_ARANCEL, sus.PERU_ALADI_PREFERENCIA == "sin preferencia"
    disputa, sunat = con[con.PERU_ALADI_COINCIDE == "no"], sus.PERU_SUNAT_PREFERENCIA == "100%"
    con_pref = lambda p: (d[f"{p}_ALADI_PREFERENCIA"] != "sin preferencia").sum()
    crono = {(d[f"{p}_CIEN_DESDE"] != "").sum() for p in ("PERU", "PARAGUAY")}
    assert len(crono) == 1 and (disputa.PARAGUAY_ALADI_COINCIDE == "no").all()
    parcial = d[cob.str.startswith("cobertura parcial")]
    indice = json.loads((DOCS / "ace58/indice.json").read_text(encoding="utf-8"))
    fuera = [x for x in indice if not x["buscable"]]
    c = dict(textiles=len(t), con=len(con), sus=len(sus), disputa=len(disputa), disputa_sunat=(disputa.PERU_SUNAT_PREFERENCIA == "100%").sum(),
             sus_aladi_pe=(sus.PERU_ALADI_PREFERENCIA == "100%").sum(), sus_aladi_py=sus.PARAGUAY_ALADI_PREFERENCIA.str.startswith("100%").sum(),
             sus_sunat=sunat.sum(), sus_sunat_sin=(sunat & sin_aladi).sum(), sus_ambas=(sunat & ~sin_aladi).sum(),
             sin_fila=(d.PERU_SUNAT_PREFERENCIA != "100%").sum(), codigos=len(d), aladi_pe=con_pref("PERU"), aladi_py=con_pref("PARAGUAY"),
             crono=crono.pop(), parcial=len(parcial), sin_dato=cob.str.startswith("sin dato").sum(), docs=len(cat), busca=len(indice) - len(fuera), fuera_n=len(fuera))
    c = {k: aranceles.num(v, 0) for k, v in c.items()}
    corto = lambda t: "planilla " + t.split("preferencias ")[1].replace(" (en portugués)", "") if t.startswith("Siscomex") else re.split(r":| –", t)[0]
    return c | {"usado_cod": usado.NALADISA_96.iloc[0], "ambas_cod": ", ".join(sus[sunat & ~sin_aladi].NALADISA_96), "parcial_cod": " y ".join(parcial.NALADISA_96),
                "fuera": "; ".join(f'<a href="textos/{x["id"]}.txt">{e(corto(x["titulo"]))}</a>' for x in fuera)}


def con_cifras(x, c):
    """Pone las cifras en los {huecos} de los textos."""
    if isinstance(x, str):
        return re.sub(r"\{(\w+)\}", lambda m: c[m[1]], x)
    return type(x)(con_cifras(y, c) for y in x)


def tarjetas_peru(nmf, consolidado):
    n, c = aranceles.num, consolidado.dropna()
    modo = c.mode()[0]
    return {0: f"Promedio simple de {n(nmf.notna().sum(), 0)} subpartidas con arancel informado, de {n(len(nmf), 0)} de la tabla ({n(nmf.isna().sum(), 0)} no traen arancel aplicado). No incluye las preferencias del acuerdo.",
            1: f"{n((nmf == 0).sum(), 0)} subpartidas con arancel 0. En los demás casos puede haber ventaja si la mercancía cumple las condiciones y la preferencia resulta aplicable.",
            3: f"Es el valor más frecuente: {n((c == modo).sum(), 0)} de {n(len(c), 0)} subpartidas con techo informado. No es un máximo general: cada producto tiene su techo y el más alto es {n(c.max(), 0)}%."}


def tarjetas_ecuador(nmf, consolidado):
    n, c = aranceles.num, consolidado.dropna()
    modo = c.mode()[0]
    return tarjetas_peru(nmf, consolidado) | {
        2: f"{n((nmf >= 20).sum(), 0)} de {n(nmf.notna().sum(), 0)} subpartidas con arancel informado.",
        3: f"Es la mediana: la mitad de los techos está en ese valor o por debajo. El más frecuente es {n(modo, 0)}% ({n((c == modo).sum(), 0)} de {n(len(c), 0)} subpartidas con techo informado), el promedio es {n(c.mean(), 2)}% y el más alto, {n(c.max(), 1)}%. Cada producto tiene su propio techo."}


def productos_json():
    """JSON livianos para los buscadores de productos."""
    d = preferencias_ace58()
    g = pd.read_csv(DOCS / "ace35/tablas/requisitos_especificos_origen.csv", dtype=str).fillna("")
    p = pd.read_csv(DOCS / "ace35/tablas/origen_diferenciado_paraguay_a_chile.csv", dtype=str).fillna("")
    filas = [[r.NALADISA_2012, r.DESCRIPCION, r.OBSERVACIONES, r.REQUISITO_ESPECIFICO, "Todas las Partes (Apéndice 1)"]
             for r in g.itertuples()]
    filas += [[r.NALADISA_2012, r.DESCRIPCION, "", r.REQUISITO_DE_ORIGEN, "Paraguay a Chile (Apéndice 2)"]
              for r in p.itertuples() if r.REQUISITO_DE_ORIGEN]
    (DOCS / "ace35/origen.json").write_text(json.dumps(filas, ensure_ascii=False), encoding="utf-8")
    return len(d), len(filas)


def lista_documentos(carpeta, orden):
    cat = pd.read_csv(DOCS / carpeta / "catalogo.csv", dtype=str).fillna("")
    out = []
    for g in orden:
        ds = cat[cat.GRUPO == g]
        if ds.empty:
            continue
        li = []
        for r in ds.itertuples():
            meta = " · ".join(x for x in [r.FECHA, f"{r.PAGINAS} pág." if r.PAGINAS else "", "OCR" if r.LECTURA == "OCR" else "",
                                          "lista" if r.LISTA else ""] if x)
            revision = getattr(r, "REVISION", "")
            if r.LECTURA.startswith("no transcripta"):
                li.append(f'<li><span>{e(r.TITULO)}</span><span class="m">no transcripta</span></li>')
                continue
            sin = f'<div class="det">{e(r.SINTESIS)}</div>' if r.SINTESIS else ""
            sin += f'<div class="det">{"OCR" if r.LECTURA == "OCR" else "Texto"}: {e(revision)}.</div>' if revision else ""
            destino = r.ENLACE if "ENLACE" in cat.columns and r.ENLACE else f"textos/{r.ID}.txt"
            li.append(f'<li><span><a href="{destino}">{e(r.TITULO)}</a>{sin}</span><span class="m">{e(meta)}</span></li>')
        abierto = " open" if g == orden[0] else ""
        out.append(f'<details{abierto}><summary>{e(g)} ({len(ds)})</summary><ul class="docs">' + "".join(li) + "</ul></details>")
    return "\n".join(out)


TABLAS_ACE58 = {"anexo_ii_apendice_1_b": "tablas/paraguay_a_peru", "anexo_ii_apendice_2_b": "tablas/peru_a_paraguay",
                "anexo_ii_apendice_7": "tablas/tratamientos_apendices_VII_VIII", "anexo_ii_apendice_8": "tablas/tratamientos_apendices_VII_VIII",
                "anexo_v_apendice_2": "tablas/requisitos_origen_paraguay_peru"}


ROTULO_ACE58 = {"antecedente_iii_reunion_2003": "documento en el SICE", "antecedente_vii_reunion_2003": "documento en el SICE",
                "nota_prensa_peru_uruguay_2025": "copia en el SICE", "paraguay_decreto_7110_2006": "original en la Presidencia (PDF)",
                "paraguay_decreto_7111_2006": "original en la Presidencia (PDF)"}


def documentos_ace58(orden):
    """Documentos del ACE 58: texto, original oficial, tabla, fechas, vigencia y rectificaciones de cada uno."""
    cat = pd.read_csv(DOCS / "ace58" / "catalogo.csv", dtype=str, encoding="utf-8-sig").fillna("")
    out = []
    for g in orden:
        ds, li = cat[cat.GRUPO == g], []
        comun = g in ("Programa de Liberación", "Anexos")
        for r in ds.itertuples():
            tabla = TABLAS_ACE58.get(r.ID) or (f"tablas/listas/{r.ID}" if (DOCS / "ace58/tablas/listas" / f"{r.ID}.csv").exists() else "")
            nombre = f'<span class="oculto"> {e(r.TITULO)}</span>'
            enlaces = [f'<a href="textos/{r.ID}.txt">Abrir TXT{nombre}</a>', f'<a href="textos/{r.ID}.txt" download>Descargar TXT{nombre}</a>',
                       f'<a href="{e(r.ENLACE_ORIGINAL)}">{ROTULO_ACE58.get(r.ID, "original")}</a>'] + ([f'<a href="{tabla}.csv" download>CSV</a>', f'<a href="{tabla}.xlsx" download>Excel</a>'] if tabla else [])
            datos = [r.SINTESIS] + ([] if comun else [f"Firma: {r.FECHA_SUSCRIPCION}" if r.FECHA_SUSCRIPCION else "",
                                                    f"Protocolizado en la ALADI: {r.FECHA_PROTOCOLIZACION}" if r.FECHA_PROTOCOLIZACION else "",
                                                    f"En vigor: {r.FECHA_VIGENCIA}" if r.FECHA_VIGENCIA else "", r.ESTADO])
            datos.append(f"{r.PAGINAS} pág." if r.PAGINAS else "")
            nota = "" if not r.RECTIFICACION else ("" if r.RECTIFICACION.startswith("Lista") else "Rectificación: ") + r.RECTIFICACION
            aviso = "<b>OCR sin revisar.</b> " + e(r.VERIFICACION) if "sin revisar" in r.VERIFICACION else ""
            aviso = aviso or e("".join(re.findall(r"Enlace al original: .*", r.VERIFICACION)))
            fuente = f"Texto tomado de: {r.FUENTE_TEXTO}" if r.LISTA else ""
            det = "<br>".join(x for x in (" · ".join(e(x.rstrip(".") if x != datos[-1] else x) for x in datos if x), e(fuente), e(nota), aviso, " · ".join(enlaces)) if x)
            li.append(f'<li><span><a href="textos/{r.ID}.txt">{e(r.TITULO)}</a><div class="det">{det}</div></span></li>')
        out.append(f'<details{" open" if g == orden[0] else ""}><summary>{e(g)} ({len(ds)})</summary><ul class="docs">' + "".join(li) + "</ul></details>")
    return "\n".join(out)


ROTULOS = (("eur-lex.europa.eu", "Diario Oficial de la UE"), ("aladi.org", "Original ALADI (PDF)"), ("sice.oas.org", "Página del SICE"), ("tlc.gov.co", "Página del Ministerio de Comercio de Colombia"),
           ("gacetaoficial", "Gaceta Oficial"), ("arquivos/dwnla_129", "Planilla en Siscomex (Excel)"), ("gov.br", "Página de Siscomex"), ("segob.gob.mx", "Diario Oficial de la Federación de México"), ("treaties.un.org", "Colección de tratados de las Naciones Unidas (PDF)"), ("justia.com", "Texto en Justia Paraguay"),
           ("impo.com.uy", "Publicación en Uruguay (IMPO)"), ("gub.uy", "Ministerio de Economía de Uruguay (PDF)"), ("mre.gov.py", "Original en el MRE"), ("silpy.congreso.gov.py/web/descarga/resolucion", "Ley sancionada, en el Congreso de Paraguay (parte 1 de 4)"), ("silpy.congreso.gov.py/web/descarga/dictamen", "Dictamen en el Congreso de Paraguay (PDF)"), ("silpy.congreso.gov.py", "Proyecto de ley en el Congreso de Paraguay"), ("bacn.gov.py", "Página de la BACN"), ("decretos.presidencia.gov.py", "Original en la Presidencia (PDF)"), ("mic.gov.py", "Original en el MIC (PDF)"), ("fta.trade.gov.tw", "Original en el Ministerio de Asuntos Económicos de Taiwán (PDF)"))


def documentos_ace59(orden, cat=None, rotulos=()):
    """Documentos del ACE 59 (y del 62 y 72): texto, original, fechas con su nombre, vigencia y advertencias."""
    if cat is None:
        cat = pd.read_csv(DOCS / "ace59" / "catalogo.csv", dtype=str, encoding="utf-8-sig").fillna("")
    out = []
    for g in orden:
        ds, li = cat[cat.GRUPO == g], []
        for r in ds.itertuples():
            nombre = f'<span class="oculto"> {e(r.TITULO)}</span>'
            rotulo = next((n for d, n in (*rotulos, *ROTULOS) if d in r.ENLACE_ORIGINAL), "")
            if "aladi.org" in r.ENLACE_ORIGINAL and r.ENLACE_ORIGINAL.lower().endswith((".xls", ".xlsx")):
                rotulo = rotulo.replace("(PDF)", "(Excel)")
            original = f'<a href="{e(r.ENLACE_ORIGINAL)}">{rotulo}{nombre}</a>' if r.ENLACE_ORIGINAL else ""
            ficha = f'<a href="{e(r.ENLACE_FICHA)}">Ficha de la ALADI{nombre}</a>' if r.ENLACE_FICHA else ""
            pag = f"{r.PAGINAS} pág." if r.PAGINAS else ""
            if r.LECTURA.startswith("no transcripta"):
                det = " · ".join(x for x in ("no transcripta", e(r.VIGENCIA), original, ficha if r.VIGENCIA else "") if x)
                li.append(f'<li><span>{e(r.TITULO)}<div class="det">{det}</div></span></li>')
                continue
            if r.LECTURA.startswith("en tabla: "):
                f = "tablas/" + r.LECTURA.removeprefix("en tabla: ")
                li.append(f'<li><span><a href="{f}.xlsx" download>{e(r.TITULO)}</a><div class="det">{e(r.SINTESIS)}<br>lista{f" · {r.PAGINAS} pág." if r.PAGINAS else ""} · Tabla: {e(r.REVISION)}<br>'
                          f'<a href="{f}.csv" download>Descargar CSV{nombre}</a> · <a href="{f}.xlsx" download>Descargar Excel{nombre}</a> · {original}</div></span></li>')
                continue
            fechas = " · ".join(f"{n}: {v}" for n, v in (("Firma", r.FECHA_FIRMA), ("Depósito en la ALADI", r.FECHA_DEPOSITO),
                                                         ("Fecha del encabezado", r.FECHA_ENCABEZADO)) if v)
            vig = f"Vigencia para Paraguay: {r.VIGENCIA_PARAGUAY}" if r.VIGENCIA_PARAGUAY else ""
            if r.VIGENCIA and not vig:
                vig = f"Vigencia: {r.VIGENCIA}"
            enlaces = " · ".join(x for x in (f'<a href="textos/{r.ID}.txt">Abrir TXT{nombre}</a>', f'<a href="textos/{r.ID}.txt" download>Descargar TXT{nombre}</a>', original, ficha) if x)
            meta = " · ".join(x for x in ("lista" if r.LISTA else "", pag, f"Texto: {r.REVISION}" if r.REVISION else "") if x)
            aviso = f"<b>Nota:</b> {e(r.AVISO)}" if r.AVISO else ""
            # un enlace largo escrito en la nota ensancha la página en el celular
            aviso = re.sub(r"https://decretos\.presidencia[^\s)]+", lambda m: f'<a href="{m[0]}">abrir</a>', aviso)
            det = "<br>".join(x for x in (e(r.SINTESIS), e(fechas), e(vig), e(meta), aviso, enlaces) if x)
            li.append(f'<li><span><a href="textos/{r.ID}.txt">{e(r.TITULO)}</a><div class="det">{det}</div></span></li>')
        out.append(f'<details{" open" if g == orden[0] else ""}><summary>{e(g)} ({len(ds)})</summary><ul class="docs">' + "".join(li) + "</ul></details>")
    return "\n".join(out)


def pagina(a):
    carpeta = a["carpeta"]
    # las fechas ya están en la línea de tiempo: no se repiten en los círculos
    datos = [(v, l) for v, l in a["kpis"] if not (a.get("linea") and re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}|\d{4}", v))]
    kpis = "".join(f'<div class="kpi"><div class="v">{v}</div><div class="l">{l}</div></div>' for v, l in datos)
    tl = linea_svg.svg(a["linea"], a.get("socio", ""), **({"leyenda": a["leyenda"]} if "leyenda" in a else {}), vigencia=a.get("barra_vigencia", True)) + linea_svg.tabla(a["linea"])
    disp = "".join(f'<div class="card"><div class="v">{v}</div><h3>{h}</h3><p>{p}</p><div class="src">{s}</div></div>'
                   for v, h, p, s in a["disposiciones"])
    descargas = "".join(f'<li>{t}: <a href="{f}.csv" download>CSV</a> · <a href="{f}.xlsx" download>Excel</a></li>'
                        for t, f in a["descargas"])
    titulos = ""
    if (DOCS / carpeta / "estructura.json").exists():
        est = json.loads((DOCS / carpeta / "estructura.json").read_text(encoding="utf-8"))
        titulos = ('<h2>Qué dice el Acuerdo, título por título</h2><ul class="titulos">' +
                   "".join(f'<li><b>{e(t["titulo"].replace("TÍTULO ", ""))}.</b> {e(t["nombre"])}</li>' for t in est) + "</ul>")
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(a["titulo"])}</title>
<meta name="description" content="{e(a["descripcion"])}">
<link rel="icon" href="../favicon.svg" type="image/svg+xml"><link rel="icon" href="../favicon-32.png" sizes="32x32" type="image/png"><link rel="apple-touch-icon" href="../apple-touch-icon.png">
<link rel="canonical" href="{URL}{carpeta}/">
<meta property="og:type" content="website">
<meta property="og:locale" content="es_PY">
<meta property="og:title" content="{e(a["titulo"])}">
<meta property="og:description" content="{e(a["descripcion"])}">
<meta property="og:url" content="{URL}{carpeta}/">
<meta property="og:image" content="{URL}img/tarjeta_light.png">
<meta name="twitter:card" content="summary_large_image">
<script>(function(){{try{{var x=localStorage.getItem("tema");if(x==="light"||x==="dark")document.documentElement.setAttribute("data-theme",x);}}catch(e){{}}}})();</script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Public+Sans:ital,wght@0,400..700;1,400&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../comun.css">
</head>
<body>
<div class="aviso-top">Proyecto independiente. No representa ni cuenta con el respaldo de la ALADI, del MERCOSUR ni de ningún gobierno.</div>
<header>
  <div class="wrap">
    <p class="migas"><a href="../">← Todos los acuerdos</a></p>
    <div class="marca"><span><b>Textos de los acuerdos comerciales de Paraguay</b><br><small>Ordenados, sin duplicados y buscables</small></span></div>
    <h1>{a["h1"]}</h1>
    <p class="lead">{a["lead"]}</p>
    <div class="kpis">{kpis}</div>
  </div>
</header>
<main class="wrap">
{a.get("antes", "")}
<h2>{a.get("titulo_linea", "De la firma al libre comercio")}</h2>
{tl}

<h2>{a.get("titulo_disp", "Disposiciones especiales para Paraguay")}</h2>
<div class="disp">{disp}</div>
{a.get("uso", "")}
{f'<p class="note">{uso.NOTA}</p>' if a.get("uso") else ""}
{a.get("despues_uso", "")}
{grafico(a["carpeta"])}{a.get("aranceles", "")}
{a.get("productos", "")}
{titulos}
<h2>Buscá en el texto</h2>
<p class="chica">{a.get("nota_busca", "Busca en el Acuerdo, los anexos de texto corrido y los protocolos (no en las listas de productos).")}</p>
<input type="search" id="q-txt" placeholder="{e(a["ejemplo"])}" aria-label="Buscar en los textos">
<div id="r-txt" class="res"></div>

<h2>Los documentos</h2>
<p class="chica">{a.get("nota_docs", "Cada protocolo lleva su fecha y lo que dispone su primer artículo. Los marcados «OCR» estaban escaneados: su texto puede tener errores de lectura; ante cualquier duda, vale el original de la ALADI.")}</p>
{documentos_ace58(a["grupos"]) if carpeta == "ace58" else documentos_ace59(a["grupos"], pd.read_csv(DOCS / carpeta / "catalogo.csv", dtype=str, encoding="utf-8-sig").fillna(""), a.get("rotulos", ())) if carpeta in ("ace18", "ace35", "ace36", "ace54", "ace55", "ace59", "ace62", "ace64", "ace13", "ace74", "ace76", "sacu", "india", "israel", "egipto", "efta", "ue", "singapur", "palestina", "taiwan", "sgpc", "aapr38", "arpar4", "aram3") else lista_documentos(carpeta, a["grupos"])}

<h2>Cómo se armó</h2>
<div class="card">{a["como"]}
<p class="note">Catálogo: <a href="catalogo.csv" download>CSV</a> · <a href="catalogo.xlsx" download>Excel</a>. Código en <a href="https://github.com/silvia-mov/textos-acuerdos-paraguay">GitHub</a>. {a.get("nota_pdf", f'Los PDF originales no se publican aquí: están en la ALADI ({e(a["sigla"])}).')}</p>
</div>

<h2>Descargas</h2>
<ul>{descargas}<li>Catálogo de documentos: <a href="catalogo.csv" download>CSV</a> · <a href="catalogo.xlsx" download>Excel</a></li></ul>
</main>
<footer>
  <div class="wrap">Fuente: {a.get("fuente_pie", f'ALADI (textos oficiales, {e(a["sigla"])})')}. Código con licencia MIT en <a href="https://github.com/silvia-mov/textos-acuerdos-paraguay">GitHub</a>. Proyecto independiente: no representa ni cuenta con el respaldo de la ALADI, del MERCOSUR ni de ningún gobierno. Más proyectos en <a href="https://silvia-mov.github.io/">silvia-mov.github.io</a>.</div>
</footer>
{a.get("script", "")}
<script src="../acuerdo.js"></script>
<script src="../tema.js"></script>
</body>
</html>
"""


CATEGORIAS = """<script>
const cat = {A: "Libre desde la entrada en vigor", B: "Se eliminó en 4 etapas", C: "Se eliminó en 8 etapas", D: "Se eliminó en 10 etapas", E: "%s"};
window.PRODUCTOS = {archivo: "preferencias.json",
  columnas: ["Código", "Producto", "Quién da la preferencia", "Categoría para Paraguay"],
  fila: r => [r[0], esc(r[1]), r[2] ? "Paraguay a %s" : "%s a Paraguay",
    `<b>${esc(r[3])}</b><br><span class="chica">${cat[r[3]] || ""}${r[4] ? (cat[r[3]] ? ": " : "") + esc(r[4]) : ""}</span>`]};
</script>"""

BUSCA = """<h2>Buscá un producto</h2>
<p class="chica">{texto}</p>
<input type="search" id="q-prod" placeholder="Escribí un código o un nombre, por ejemplo: {ej}" aria-label="Buscar un producto">
<div class="tw"><table id="t-prod"></table></div>"""

OTROS_ACUERDOS = {"Argentina": [("ACE 18", "ace18"), ("ACE 13", "ace13")], "Bolivia": [("ACE 36", "ace36")], "Brasil": [("ACE 18", "ace18"), ("ACE 74", "ace74")], "Chile": [("ACE 35", "ace35")],
                  "Colombia": [("ACE 72", "ace72"), ("ACE 59", "ace59")], "Cuba": [("ACE 62", "ace62")], "Ecuador": [("ACE 59", "ace59")], "México": [("AAP.R N° 38", "aapr38")], "Panamá": [("ACE 76", "ace76")],
                  "Perú": [("ACE 58", "ace58")], "Uruguay": [("ACE 18", "ace18")], "Venezuela": [("ACE 64", "ace64"), ("ACE 59", "ace59")]}


def tabla_par():
    """AR.PAR N° 4: qué recibe y qué da Paraguay con cada país, y las páginas de los otros acuerdos."""
    d = pd.read_csv(DOCS / "arpar4" / "tablas" / "porcentajes_paraguay.csv", dtype=str, encoding="utf-8-sig").fillna("")
    assert set(OTROS_ACUERDOS) == set(d.PAIS)
    filas = "".join(f'<tr><td>{e(r.PAIS)}</td><td><b>{r.PARAGUAY_RECIBE_PCT}%</b></td><td>{r.PARAGUAY_OTORGA_PCT}%{" (ver la nota)" if r.NOTA_DE_LA_ALADI else ""}</td><td>{int(r.PRODUCTOS_QUE_EXCEPTUA):,}{f" ({int(r.PRODUCTOS_QUE_EXCEPTUA_SEGUN_FICHA_2026):,} según la ficha)" if r.PRODUCTOS_QUE_EXCEPTUA_SEGUN_FICHA_2026 != r.PRODUCTOS_QUE_EXCEPTUA else ""}</td>'.replace(",", ".") +
                    f"<td>{e(r.APLICACION_SEGUN_FICHA_2026)}</td><td>" + ", ".join(f'<a href="../{c}/">{n}</a>' for n, c in OTROS_ACUERDOS[r.PAIS]) + "</td></tr>" for r in d.itertuples())
    return ("""<h2>Qué recibe y qué da Paraguay, país por país</h2>
<div class="tw"><table><thead><tr><th>País</th><th>Rebaja que da a Paraguay</th><th>Rebaja que recibe de Paraguay</th><th>Productos que exceptúa</th><th>Cuándo se aplica, según la ficha de la ALADI</th><th>Otro acuerdo con Paraguay</th></tr></thead><tbody>""" + filas + """</tbody></table></div>
<p class="note"><b>La ALADI publica dos datos distintos para Chile, Bolivia y Perú.</b> Su <a href="http://www2.aladi.org/SitioALADI/documentos/FichasDescriptivasAcuerdos/FD_AR.PAR_4_Regional_Preferencia_Arancelaria.pdf">ficha descriptiva</a> (13/02/2026) dice que la preferencia no se aplica entre ellos y Paraguay; su consolidado de 2023 la muestra con los porcentajes de la tabla.
Fuente: consolidado de preferencias (2023), planilla de excepciones y ficha descriptiva de la ALADI. Paraguay exceptúa 1.912 productos, los mismos para todos los países. Perú: el 15% es el porcentaje del Primer Protocolo (1987); la ALADI no tiene información de que ese país haya puesto en vigor el de 1990, y la planilla de Paraguay lleva la nota «preferencia no aplicable a Perú».
Descargar: <a href="tablas/porcentajes_paraguay.csv" download>CSV</a> · <a href="tablas/porcentajes_paraguay.xlsx" download>Excel</a>.</p>
""")


def tabla_aram():
    """AR.AM N° 3: cuántos productos libera cada país a Paraguay, y las páginas de los otros acuerdos."""
    d = pd.read_csv(DOCS / "aram3" / "tablas" / "resumen_por_pais.csv", dtype=str, encoding="utf-8-sig").fillna("")
    assert set(OTROS_ACUERDOS) == set(d.PAIS)
    filas = "".join(f'<tr><td>{e(r.PAIS)}</td><td><b>{int(r.PRODUCTOS):,}</b></td>'.replace(",", ".") + f'<td>{r.CON_OBSERVACION}</td><td>{r.CON_CUPO if r.CON_CUPO != "0" else "Ninguno"}</td>'
                    "<td>" + ", ".join(f'<a href="../{c}/">{n}</a>' for n, c in OTROS_ACUERDOS[r.PAIS]) + "</td></tr>" for r in d.itertuples())
    return ("""<h2>Cuántos productos libera cada país</h2>
<div class="tw"><table><thead><tr><th>País</th><th>Productos sin arancel para Paraguay</th><th>De esos, con alguna condición</th><th>De esos, con cupo</th><th>Otro acuerdo con Paraguay</th></tr></thead><tbody>""" + filas + """</tbody></table></div>
<p class="note"><b>Bolivia: la ALADI publica dos datos distintos.</b> El artículo 2 del <a href="../ace36/">ACE 36</a> (1996) deja sin efecto las preferencias negociadas antes en acuerdos parciales o regionales; el consolidado de 2023 sigue mostrando los 41 productos de Bolivia en este Acuerdo.
Los acuerdos posteriores tratan esta lista de distinta forma: el <a href="../ace35/">ACE 35</a> (Chile, artículo 50) la mantiene; el <a href="../ace59/">ACE 59</a> (Ecuador y Venezuela) y el <a href="../ace72/">ACE 72</a> (Colombia), en su artículo 3, dejan aplicar las preferencias que ya regían al firmarse, si son más favorables.</p>
<p class="note"><b>Cupos de Uruguay:</b> van del 1 de enero al 31 de diciembre, el saldo no se acumula y cuenta la fecha de embarque (Octavo Protocolo, artículo 2).</p>
<p class="note">Fuente: consolidado de preferencias de la ALADI (2023) y listas firmadas por cada país. Son códigos de la NALADISA: un código puede abarcar más de un producto. La condición dice qué parte del código está incluida, qué queda afuera o qué cupo tiene; sale del consolidado o de la lista que firmó cada país. Hay además acuerdos regionales que alcanzan a los 12 países, como la <a href="../arpar4/">Preferencia Arancelaria Regional</a>.
Descargar: <a href="tablas/resumen_por_pais.csv" download>CSV</a> · <a href="tablas/resumen_por_pais.xlsx" download>Excel</a>.</p>
""")


def normas_paraguay(carpeta, nota):
    d = pd.read_csv(Path(__file__).resolve().parent / "datos" / f"{carpeta}_normas_paraguay.csv", dtype=str).fillna("")
    filas = "".join(f'<tr><td>{e(r.NORMA)}</td><td>{e(r.FECHA)}</td><td>{e(r.QUE_INCORPORA)}</td><td class="chica">{e(r.FUENTE)}</td></tr>' for r in d.itertuples())
    return ('<h2>Las normas con las que Paraguay incorporó el Acuerdo</h2>\n'
            f'<p class="chica">{nota}</p>\n'
            '<div class="tw"><table><thead><tr><th>Norma</th><th>Fecha</th><th>Qué incorpora</th><th>Fuente</th></tr></thead><tbody>' + filas +
            '</tbody></table></div><p class="note">Descargar: <a href="tablas/normas_paraguay.csv" download>CSV</a> · <a href="tablas/normas_paraguay.xlsx" download>Excel</a>.</p>')


def normas_bolivia():
    d = pd.read_csv(Path(__file__).resolve().parent / "datos" / "ace36_normas_bolivia.csv", dtype=str).fillna("")
    filas = "".join(f'<tr><td>{e(r.NORMA)}</td><td>{e(r.FECHA)}</td><td>{e(r.QUE_INCORPORA)}</td><td class="chica"><a href="{e(r.ENLACE)}">{e(r.FUENTE)}</a></td></tr>' for r in d.itertuples())
    return ('<h2>Los decretos con los que Bolivia puso en vigor el Acuerdo</h2>\n'
            '<p class="chica">Lista armada con las circulares de la Aduana Nacional de Bolivia que traen la Gaceta Oficial de ese país. Es la norma interna de Bolivia: '
            'la fecha en que cada protocolo rige con Paraguay está en la tabla de vigencia. En las circulares revisadas no se encontró el decreto de los Protocolos 18, 25, 26 y 30 a 34.</p>\n'
            '<div class="tw"><table><thead><tr><th>Norma</th><th>Fecha</th><th>Qué pone en vigor</th><th>Fuente</th></tr></thead><tbody>' + filas +
            '</tbody></table></div><p class="note">Las circulares están escaneadas: los números, las fechas y los protocolos se leyeron dos veces y se comprobaron con la imagen. '
            'Descargar: <a href="tablas/normas_bolivia.csv" download>CSV</a> · <a href="tablas/normas_bolivia.xlsx" download>Excel</a>.</p>')


def kpi_uso(codigo, socio):
    """Dato del encabezado: qué parte de lo exportado al socio salió declarado con un acuerdo (último año completo, DNIT)."""
    a, exp, pct = uso.resumen(codigo, 2011)
    return f"{uso.pct_uso(pct)}%", f"de lo que Paraguay exportó a {socio} en {a} salió declarado con un acuerdo comercial (USD {uso.num(exp)} millones exportados)"


def vigencia_protocolos(carpeta, socio, desde, nota):
    """Vigencia entre Paraguay y el socio de cada protocolo: los recientes (desde el número dado) a la vista y los anteriores plegados."""
    d = pd.read_csv(Path(__file__).resolve().parent / "datos" / f"{carpeta}_vigencia.csv", dtype=str).fillna("")
    d = d.iloc[::-1]
    reciente = d.PROTOCOLO.astype(float) >= desde

    def tabla(x):
        filas = "".join(f'<tr><td>{r.PROTOCOLO}</td><td>{e(r.SINTESIS)}</td><td>{e(r.FECHA_FIRMA)}</td><td>{e(getattr(r, "VIGENCIA_PARAGUAY_" + socio.upper()))}</td><td class="chica">{e(r.NORMA_PARAGUAY)}</td><td class="chica">{e(r.OTRAS_VIGENCIAS)}</td></tr>'
                        for r in x.itertuples())
        return ('<div class="tw"><table><thead><tr><th>Protocolo</th><th>Qué dispone</th><th>Firma</th><th>Vigente entre Paraguay y ' + socio + '</th><th>Norma de Paraguay</th><th>Otros países y notas</th></tr></thead><tbody>'
                + filas + "</tbody></table></div>")
    return ('<h2>Los protocolos: cuáles rigen para Paraguay y desde cuándo</h2>\n'
            f'<p class="chica">Según las fichas de la ALADI (consultadas el 24/12/2026): firma, entrada en vigor entre Paraguay y {socio} y norma con la que Paraguay lo incorporó. {nota}</p>\n'
            + tabla(d[reciente]) + f'<details><summary>Protocolos 1 a {desde - 1}</summary>' + tabla(d[~reciente]) + '</details>'
            '<p class="note">Fuente: ALADI. Descargar: <a href="tablas/vigencia_protocolos.csv" download>CSV</a> · <a href="tablas/vigencia_protocolos.xlsx" download>Excel</a>.</p>')


def bilaterales(clave, socio, carpeta, nota="No forman parte del acuerdo, pero lo complementan.", titulo="Otros acuerdos bilaterales"):
    """Acuerdos bilaterales de Paraguay con el socio ligados al comercio (consulta de tratados del MRE, solo títulos)."""
    d = pd.read_csv(Path(__file__).resolve().parent / "datos" / f"{clave}_bilaterales_mre.csv", dtype=str).fillna("")
    nombre = f"acuerdos_bilaterales_paraguay_{clave.split('_')[1]}"
    (DOCS / carpeta / "tablas").mkdir(exist_ok=True)
    d.drop(columns="N_MRE").to_csv(DOCS / carpeta / "tablas" / f"{nombre}.csv", index=False, encoding="utf-8-sig")   # N_MRE es el orden en la consulta y cambia
    convertir(DOCS / carpeta / "tablas" / f"{nombre}.csv")
    filas = "".join(f'<tr><td>{e(r.FECHA)}</td><td>{e(r.ACUERDO)}</td><td class="chica">{e(r.TEMA)}</td></tr>' for r in d.itertuples())
    return (f'<h2>{titulo} de Paraguay con {socio} ligados al comercio</h2>\n'
            f'<p class="chica">{nota} Fuente: consulta de tratados del Ministerio de Relaciones Exteriores del Paraguay (solo los títulos; los textos no están aquí).</p>\n'
            '<div class="tw"><table><thead><tr><th>Fecha</th><th>Acuerdo</th><th>Tema</th></tr></thead><tbody>' + filas +
            f'</tbody></table></div><p class="note">Descargar: <a href="tablas/{nombre}.csv" download>CSV</a> · <a href="tablas/{nombre}.xlsx" download>Excel</a>.</p>')


VIG35 = vigencia_protocolos("ace35", "Chile", 61, "«No corresponde»: el protocolo es entre Chile y otro país. Los Protocolos 27, 28, 39 y 46 no entraron en vigor, y el 45 y el 47 no entraron en vigor entre Paraguay y Chile.") + normas_paraguay(
    "ace35", "El Acuerdo se aprobó por ley (Ley N° 1.038/1997, cuyo texto está en «Los documentos»); los protocolos entran por decreto. "
    "Lista armada con las fichas de la ALADI, el buscador de decretos de la Presidencia de la República, la Gaceta Oficial y la ficha del MIC. Donde la única fuente es la ficha de la ALADI, el decreto no se encontró en el buscador de la Gaceta Oficial.") + bilaterales("ace35_chile", "Chile", "ace35", "No forman parte del ACE 35, pero lo complementan: depósitos francos en puertos, inversiones, doble imposición y promoción de exportaciones.")
VIG36 = vigencia_protocolos("ace36", "Bolivia", 28, "«No corresponde»: es un acuerdo entre Bolivia y otro país. «Sin fecha en la ALADI»: la ficha no dice cuándo entró en vigor. El Protocolo 18 no entró en vigor, y el 19 y el 21 no entraron en vigor entre Paraguay y Bolivia.") + normas_paraguay(
    "ace36", 'Lista armada con las fichas de la ALADI. Los protocolos que no están aquí no tienen norma de Paraguay en su ficha. '
             'Las fichas llaman «Ley» a las normas 17.339, 17.492 y 17.493; que son decretos lo dice el '
             '<a href="http://www.ccpci.economia.gob.mx/swb/work/models/montevideo/Template/1/1/boletines_integracion/2002/integracion_julio.pdf">Informe de Integración de julio de 2002</a> '
             'de la oficina de la Secretaría de Economía de México en Montevideo.') + normas_bolivia() + bilaterales(
    "ace36_bolivia", "Bolivia", "ace36", "No forman parte del ACE 36, pero lo complementan: depósitos francos en Villeta, energía, inversiones, aduanas y fronteras.")
ARANCELES_CHILE_BASE = """<h2>El arancel de Chile para los demás países</h2>
<p>Casi todos los productos pagan 6%. Con el ACE 35, los productos originarios de Paraguay tienen 100% de preferencia: no lo pagan. No la tienen las mercaderías usadas, y para los neumáticos recauchutados los registros de la ALADI no coinciden: hay 100% y 0% (el detalle está en «Cómo se armó»).</p>
<div class="disp">
<div class="card"><div class="v">6%</div><h3>Arancel general (NMF) en 2026</h3><p>Lo paga el 99,4% de los productos (5.572 de 5.604 subpartidas). Promedio simple: 5,98%.</p><div class="src">OMC, base de datos integrada, SA 2022</div></div>
<div class="card"><div class="v">Menos de 6%</div><h3>Las pocas excepciones</h3><p>Son 32 subpartidas: 11 pagan 0% y 21 tienen un promedio de más de 0% y menos de 6%. Sobre todo aeronaves, drones y barcos, y algunos libros e impresos.</p><div class="src">OMC, base de datos integrada</div></div>
<div class="card"><div class="v">31,5%</div><h3>Techo consolidado en la OMC</h3><p>Chile puede subir hasta 25% casi todo y hasta 31,5% lácteos, trigo, harina y semillas oleaginosas, entre otros. Hoy aplica mucho menos.</p><div class="src">OMC, lista de concesiones de Chile</div></div>
<div class="card"><div class="v">98%</div><h3>Azúcar: el techo más alto</h3><p>Para el azúcar (partida 1701) el techo es 98%, por el sistema de bandas de precios. En el Artículo 24 del ACE 35, Chile se compromete a no incluir productos nuevos en ese sistema y a no modificarlo ni aplicarlo de forma que empeore el acceso del MERCOSUR.</p><div class="src">OMC; ACE 35, Artículo 24</div></div>
</div>
<!--comp-->
<p class="note">Aranceles por subpartida de 6 dígitos (aplicado 2026 y consolidado): <a href="tablas/aranceles_chile_omc.csv" download>CSV</a> · <a href="tablas/aranceles_chile_omc.xlsx" download>Excel</a>. Fuente: OMC, Tariff &amp; Trade Data (descargado el 26/11/2026). El arancel aplicado de la OMC no incluye las preferencias del ACE 35. El arancel aplicado usa los códigos del Sistema Armonizado de 2022 y el techo consolidado, los de 2017: en algunos códigos el alcance cambió, así que las dos cifras pueden no ser de los mismos productos.</p>"""

ARANCELES_CHILE = ARANCELES_CHILE_BASE + "\n" + aranceles.competidores("chile", "Chile")


GRAFICOS = json.loads((Path(__file__).resolve().parent / "datos" / "graficos_acuerdos.json").read_text(encoding="utf-8"))


def grafico(carpeta):
    """Gráfico de la página, si el acuerdo tiene uno (los arma python/graficos_acuerdos.py)."""
    g = GRAFICOS.get(carpeta)
    if not g:
        return ""
    datos = f'Datos: <a href="tablas/grafico_{carpeta}.csv" download>CSV</a> · <a href="tablas/grafico_{carpeta}.xlsx" download>Excel</a>.'
    return f"<h2>{g['seccion']}</h2>\n" + dw(g["id"], html.escape(g["titulo"]), g["alto"], datos, g["alternativo"]) + "\n"


def dw(cid, titulo, alto=480, nota="", alternativo="Gráfico interactivo"):
    """Gráfico de Datawrapper: interactivo, con alto automático y modo oscuro sincronizado (tema.js)."""
    pie = f'<p class="note">{nota}</p>' if nota else ""
    return (f'<div class="card"><iframe class="dw-embed" data-dw="https://datawrapper.dwcdn.net/{cid}/" title="{titulo} (gráfico interactivo)" '
            f'aria-label="{html.escape(alternativo)}" src="https://datawrapper.dwcdn.net/{cid}/" scrolling="no" frameborder="0" '
            f'style="width:0;min-width:100% !important;border:none;" height="{alto}" loading="lazy"></iframe>{pie}</div>')


ACUERDOS = [
    dict(
        carpeta="ace18", sigla="ALADI/AAP.CE/18", nombre="MERCOSUR (Argentina, Brasil, Paraguay y Uruguay)", socio="MERCOSUR", titulo_linea="De la firma al régimen de origen de hoy",
        titulo="ACE 18: el acuerdo del MERCOSUR en la ALADI, reglas de origen y protocolos",
        descripcion="El ACE 18 entre Argentina, Brasil, Paraguay y Uruguay: texto del acuerdo, régimen de origen vigente, requisitos por producto en NCM 2022 e índice de sus protocolos.",
        h1="El acuerdo del <em>MERCOSUR</em> en la ALADI y sus reglas de origen",
        lead="El ACE 18 registra en la ALADI el libre comercio entre Argentina, Brasil, Paraguay y Uruguay. "
             "<b>Hoy la preferencia es del 100% para todos los productos, menos el azúcar y el sector automotor.</b> Para usarla, el producto tiene que cumplir el régimen de origen.",
        kpis=[("29/11/1991", "se firma y entra en vigor"), ("100%", "de preferencia, menos en el azúcar y el sector automotor"),
              ("60%", "de materiales de afuera del MERCOSUR puede usar Paraguay en los productos con asterisco, hasta 2038"),
              ("222", "protocolos adicionales en el índice de la ALADI")],
        linea=[("29/11/1991", "Entra en vigor el ACE 18, suscrito ese mismo día.", False),
               ("31/12/1994", "El programa de rebajas llega al 100%, salvo las listas de excepciones.", False),
               ("31/12/1995", "Fin previsto de la lista de excepciones de Paraguay.", True),
               ("27/06/2015", "Empieza a regir el Protocolo 77, que reúne las normas de origen anteriores.", False),
               ("04/03/2024", "Decreto N° 1.271: Paraguay incorpora el nuevo régimen de origen.", True),
               ("18/07/2024", "Empiezan a regir los Protocolos 218 y 219: es el régimen de origen de hoy.", False),
               ("20/12/2025", "Empieza a regir el Protocolo 221: la lista de requisitos pasa a la NCM 2022.", False)],
        titulo_disp="Qué hay que saber hoy",
        disposiciones=[
            ("60%", "margen especial para Paraguay", "En los productos marcados con asterisco, Paraguay puede usar hasta 60% de materiales no originarios, hasta el 31/12/2038. Para Uruguay es 50% hasta el 31/12/2032.", "Protocolo N° 219, artículo 1 de la Decisión CMC N° 06/23"),
            ("585", "renglones con requisito de origen", "La lista dice qué debe cumplir cada producto: cambiar de clasificación, no pasar un máximo de materiales importados o seguir un proceso. Está en Excel, con códigos NCM 2022.", "Protocolo N° 221"),
            ("12 meses", "vale la prueba de origen", "Puede ser un certificado, en papel o digital, o una declaración de origen del exportador o productor.", "Protocolo N° 218, artículos 27 y 30"),
            ("Azúcar", "sigue afuera", "El sector azucarero no tiene la preferencia del 100%. El Protocolo N° 9, de 1994, encarga a un grupo de trabajo definir un régimen de adecuación.", "Ficha descriptiva de la ALADI y Protocolo N° 9"),
            ("Autos", "tienen sus propias reglas", "Paraguay comercia vehículos y autopartes con Argentina por el <a href=\"../ace13/\">ACE 13</a> y con Brasil por el <a href=\"../ace74/\">ACE 74</a>.", "Ficha descriptiva de la ALADI"),
            ("Tres", "protocolos esperan entrar en vigor", "El N° 223 cambia dos renglones de la lista de origen, el N° 224 cambia las rebajas por abastecimiento y el N° 225 los certificados derivados.", "Fichas de la ALADI, consultadas el 24/12/2026")],
        ejemplo="Por ejemplo: declaración de origen, zona franca, acumulación",
        grupos=["Acuerdo y administración", "Régimen de origen", "Firmados y todavía sin vigencia", "Otros protocolos de origen, incluidos los derogados", "Zonas francas y depósitos",
                "Rebajas de arancel por abastecimiento", "Regímenes especiales de importación", "Otros temas"],
        nota_busca="Busca en el acuerdo, los protocolos, las actas y el decreto de Paraguay. En los protocolos escaneados no busca en las listas de productos.",
        nota_docs="Cada protocolo tiene su texto, su enlace al original y lo que informa la ficha de la ALADI. En algunos protocolos escaneados de 1992 a 2001, las listas de productos están solo en el original: la nota de cada uno lo dice.",
        descargas=[("Requisitos específicos de origen por producto: 585 renglones, NCM 2022 (Protocolo N° 221)", "tablas/requisitos_especificos_de_origen_ncm_2022"),
                   ("Índice del ACE 18: 222 protocolos, 9 actas y 234 apéndices, con norma del MERCOSUR, tema, fechas, incorporación de Paraguay y enlaces", "tablas/protocolos_ace_18")],
        fuente_pie="ALADI (textos oficiales, fichas de vigencia y ficha descriptiva) y Ministerio de Industria y Comercio (Decreto N° 1.271/2024), consultados el 24/12/2026",
        como="<p>Los protocolos salen de los PDF digitales de la <b>ALADI</b>, depositaria del acuerdo. Se leyeron dos veces con métodos distintos y se compararon palabra por palabra. El texto de 1991, el protocolo N° 18 y el decreto están escaneados: se transcribieron mirando la imagen y se compararon con lecturas con OCR. Otros 40 documentos de 1992 a 2024 también están escaneados: se leyeron tres veces con OCR o se transcribieron de la imagen, y las partes dudosas se comprobaron mirando el original. Sus listas largas de códigos no se transcribieron, para no publicar un código mal leído.</p>"
             "<p><b>Preferencia:</b> la dice la <a href=\"http://www2.aladi.org/SitioALADI/documentos/FichasDescriptivasAcuerdos/FD_AAP.CE_18_Argentina_Brasil_Paraguay_Uruguay.pdf\">ficha descriptiva de la ALADI</a>, actualizada el 13/02/2026: 100% para todos los productos, menos el sector azucarero y el automotor.</p>"
             "<p><b>Vigencia:</b> es la de la <a href=\"https://www2.aladi.org/nsfaladi/textacdos.nsf/0f226c9002f6aebf03257491004226fe/40195bdb96bbb527032577420060ee26?OpenDocument\">ficha de la ALADI</a> de cada protocolo. Muchas fichas antiguas no la informan, y el índice lo dice. No encontré los protocolos N° 10, 15 y 29 en la ALADI ni en la <a href=\"https://tratados.cancilleria.gob.ar/busqueda.php\">Biblioteca Digital de Tratados de Argentina</a>.</p>"
             "<p><b>Decreto N° 1.271:</b> está en la <a href=\"https://www.mic.gov.py/wp-content/uploads/2025/06/DECRETO1271_compressed-1_compressed.pdf\">página del Ministerio de Industria y Comercio</a>.</p>"),
    dict(
        carpeta="ace35", uso=uso.seccion("CL", "Chile", 2011, texto_extra=" La serie empieza en 2011."), sigla="ALADI/AAP.CE/35", nombre="MERCOSUR–Chile", socio="Chile",
        titulo="ACE 35 MERCOSUR–Chile: texto completo, protocolos y régimen de origen para Paraguay",
        descripcion="El ACE 35 (MERCOSUR–Chile) ordenado y buscable: texto del Acuerdo, 15 anexos, 69 protocolos adicionales, "
                    "el régimen de origen de 2025 y la lista especial de origen para las exportaciones de Paraguay a Chile.",
        h1="ACE 35: el acuerdo del MERCOSUR con <em>Chile</em>, completo y en un solo lugar",
        lead="El texto del Acuerdo de 1996, sus anexos y los 69 protocolos adicionales, tomados de la ALADI y pasados a texto, incluido el "
             "Acuerdo Comercial Chile–Paraguay de 2021. Y un buscador con el régimen de origen vigente, que tiene una lista propia para lo que Paraguay le vende a Chile.",
        kpis=[("25/06/1996", "firmado en Potrero de los Funes (Argentina)"), ("1/10/1996", "empezó la desgravación"),
              ("2015", "último cronograma: desde entonces, 100% de preferencia para los productos originarios, salvo las mercaderías usadas"), kpi_uso("CL", "Chile")],
        linea=[("25/06/1996", "Firma del Acuerdo.", False),
               ("1/10/1996", "Empiezan las preferencias: 40% para los productos que no están en ningún anexo. Los Anexos 3, 4, 6, 8 y 9 arrancan en 0% y se desgravan más tarde.", False),
               ("13/04/2004", "Entra en vigor el Protocolo 37, firmado el 02/07/2003: trato Chile–Paraguay de las autopartes del Anexo 4 (100% en 2006; un listado, en 2008).", True),
               ("2004", "100% para el cronograma general y el Anexo 1.", False),
               ("2006", "100% para los Anexos 2 y 3.", False),
               ("2011 y 2012", "100% para los productos sensibles (Anexos 6 y 8). Entre Paraguay y Chile, el Protocolo 51 adelantó el Anexo 6 al 100% desde el 1/1/2009.", False),
               ("2015", "100% para el Anexo 9 (trigo y harina de trigo), según el cronograma del Protocolo 44: termina el Programa de Liberación. El Acuerdo de 1996 preveía 2014. Las mercaderías usadas quedan fuera.", False),
                              ("05/11/2019", "Protocolo 63: entra en vigor un nuevo Régimen de Origen (Paraguay: Decreto N° 1.274/2019).", True),
               ("1/12/2021", "Paraguay y Chile firman en Santiago un Acuerdo Comercial bilateral de 19 capítulos.", True),
               ("15/02/2022", "Protocolo 66: ese Acuerdo Comercial Chile–Paraguay se incorpora al ACE 35 (rige solo entre los dos países).", True),
               ("24/01/2024", "Entran en vigor entre Paraguay y Chile los Protocolos 67 (drawback) y 68 (origen diferenciado hasta 2038).", True),
               ("14/02/2024", "Entra en vigor el Acuerdo Comercial Chile–Paraguay (Protocolo 66; Paraguay: Decreto N° 9.560/2023).", True),
               ("24/11/2025", "Entra en vigor entre Paraguay y Chile el Protocolo 69, con el Régimen de Origen actual (Paraguay: Decreto N° 4.638/2025).", True),
               ("19/03/2026", "Chile publica el Decreto N° 172 y su aduana empieza a aplicar el Protocolo 69 a Paraguay. El importador que no pidió la preferencia para un producto que calificaba puede solicitar la devolución de los derechos dentro de los 6 meses de la importación.", True)],
        disposiciones=[
            ("19", "capítulos del Acuerdo Comercial Chile–Paraguay", "Facilitación del comercio, buenas prácticas regulatorias, medidas sanitarias, obstáculos técnicos, servicios, comercio electrónico, competencia, mipymes, cadenas de valor, asuntos laborales, medio ambiente, género, cooperación, transparencia y anticorrupción, administración y solución de controversias.", "Protocolo 66, vigente desde el 14/02/2024"),
            ("194", "productos con origen diferenciado", "Para lo que Paraguay exporta a Chile hay requisitos de origen propios (Apéndice 2 del Régimen de Origen), 152 piden salto de partida y 50% de contenido regional; 38, una de las dos cosas; 3, 40% de contenido regional, y 1, 50%.", "Protocolos 68 y 69"),
            ("2038", "plazo del origen diferenciado", "Vence el 31/12/2038 y se extiende de a cinco años, salvo que Paraguay o Chile avisen con nueve meses de anticipación.", "Protocolo 69, Anexo, art. 4.7"),
            ("6 meses", "devolución en Chile por el Protocolo 69", "El Protocolo rige entre los dos países desde el 24/11/2025, pero Chile publicó su decreto el 19/03/2026 y desde ese día lo aplica su aduana. Para las importaciones del período anterior, la preferencia se puede reconocer con la devolución de los derechos pagados: el plazo para pedirla es de 6 meses desde la importación y hay que presentar el certificado de origen original.", 'Aduanas de Chile, <a href="https://www.aduana.cl/aduana/site/docs/20070711/20070711131941/n__51_circular___19_03_2026.pdf">Oficio Circular N° 51</a> (19/03/2026) y <a href="https://www.aduana.cl/aduana/site/docs/20070711/20070711131941/n__1287_resolucion___23_03_2026.pdf">Resolución N° 1287</a> (23/03/2026)'),
            ("Puertos", "valor de los materiales para Paraguay", "Para calcular el valor de los materiales no originarios, Paraguay puede tomar como destino cualquier puerto marítimo o fluvial de las Partes, incluidos depósitos y zonas francas.", "Protocolo 69, Anexo, definiciones"),
            ("Autopartes", "trato Chile–Paraguay del Anexo 4", "Sin preferencia hasta el 31/12/1999. Después, cronograma propio: 100% en 2006 y, para un listado de autopartes, en 2008.", "Protocolo 37, vigente desde el 13/04/2004"),
            ("Carne", "cupos de Chile a Paraguay", "El Anexo 7 fijó cupos de carne bovina. El Protocolo 2 (1997) sumó toneladas por una sola vez. El Protocolo 29 (2002) no cambió el cupo de 3.500 toneladas de carne congelada: permitió usarlo para carne fresca o refrigerada mientras durara la restricción sanitaria de Chile.", "Protocolos 2 y 29"),
            ("306", "productos con arancel residual de Paraguay", "Paraguay cobraba a Chile un arancel propio (Lista de Adecuación) para 306 productos, por ejemplo 27% para la carne en 1996; bajó año a año hasta 0% en 2006.", "Anexo 12, Paraguay"),
            ("50%", "márgenes iniciales de 1996", "En el Anexo 10, Chile dio a Paraguay márgenes iniciales de 50% o 34% para 243 productos (aves, huevos, tomates, avena y otros); Paraguay dio a Chile 30% o 12% para 96. Otros 82 están al 30% en la lista del MERCOSUR sin nombrar a ningún país; la tabla los marca aparte. Hoy todos tienen 100%, menos los artículos de prendería (6309.00.00), que son usados.", "Anexo 10"),
            ("0%", "mercaderías usadas", "No se benefician del Programa de Liberación. La ALADI registra sin preferencia los neumáticos usados (4012.20.00) y la ropa y otros artículos usados (6309.00.00). Para cuatro códigos de neumáticos recauchutados sus registros no coinciden: hay 100% y 0%.", "Acuerdo, artículo 2, literal l; consolidado de preferencias de la ALADI")],
        despues_uso=VIG35, aranceles=ARANCELES_CHILE,
        productos=BUSCA.format(texto="Requisitos específicos de origen del régimen vigente (Protocolo 69): los que valen para todas las Partes y los especiales para lo que Paraguay exporta a Chile.", ej="soja, 3923, prendas"),
        script="""<script>
window.PRODUCTOS = {archivo: "origen.json", columnas: ["Código", "Producto", "Lista", "Requisito de origen"],
  fila: r => [r[0], esc(r[1]) + (r[2] ? `<div class="det">${esc(r[2])}</div>` : ""), `<span class="chica">${esc(r[4])}</span>`, esc(r[3])]};
</script>""",
        ejemplo="Por ejemplo: drawback, certificado de origen, salvaguardia, Paraguay",
        grupos=["Acuerdo", "Normas de Paraguay", "Anexos del Programa de Liberación", "Origen y controversias", "Protocolos adicionales", "Guías de otros países"],
        descargas=[("Requisitos específicos de origen (805)", "tablas/requisitos_especificos_origen"),
                   ("Origen diferenciado Paraguay a Chile (194 productos)", "tablas/origen_diferenciado_paraguay_a_chile"),
                   ("Vigencia de los 69 protocolos entre Paraguay y Chile", "tablas/vigencia_protocolos"),
                   ("Normas con las que Paraguay incorporó el Acuerdo y sus protocolos", "tablas/normas_paraguay"),
                   ("Márgenes iniciales de Chile a Paraguay en 1996 (Anexo 10, 243 productos)", "tablas/chile_a_paraguay_margenes_iniciales_1996"),
                   ("Márgenes iniciales de Paraguay a Chile en 1996 (Anexo 10, 96 productos, y 82 de la lista del MERCOSUR sin país)", "tablas/paraguay_a_chile_margenes_iniciales_1996"),
                   ("Lista de Adecuación de Paraguay: arancel para Chile año por año, 1996–2006 (Anexo 12, 306 productos)", "tablas/paraguay_lista_adecuacion_anexo12"),
                   ("Nomenclatura NALADISA 2012 del Protocolo 60 con la preferencia de Chile: 6.811 códigos con 100% (planilla de Brasil, descripciones en portugués; una columna aclara los 2 de mercaderías usadas)", "tablas/naladisa_2012_preferencias_chile")],
        nota_docs="Cada documento lleva sus fechas (firma, depósito y la del encabezado), su vigencia según la ALADI, cómo se obtuvo el texto y el enlace al original. Los que dicen «escaneado; texto comprobado» se leyeron con OCR y se comprobaron con el original; ante cualquier duda, vale el original de la ALADI.",
        como="<p>Los textos salen de los archivos que publica la <b>ALADI</b> para el ACE 35, sin copias repetidas. Los que tienen texto se leyeron con <code>pdftotext</code> y se compararon con el PDF. Los demás son imágenes escaneadas, sobre todo los de 1996 a 1998.</p>"
             "<p><b>Escaneados con doble control:</b> el Acuerdo, las notas complementarias a los artículos 5, 6 y 7, los Anexos 9, 13 y 14, el Protocolo sobre Integración Física, los Protocolos 1 a 14, las actas de rectificación 1 a 3 del Acuerdo, las páginas escaneadas de otras cinco, el Anexo 15 en portugués y la Decisión N° 02/2024 Brasil–Chile se leyeron dos veces con OCR y se comprobaron con la imagen de cada página. Los Acuerdos Comerciales Chile–Argentina (Protocolo 61) y Chile–Paraguay (Protocolo 66) también están escaneados en la ALADI: se usan las copias digitales que publica el World Trade Institute, comparadas página por página con dos lecturas del original. El Acuerdo de Libre Comercio Chile–Brasil (Protocolo 64) se leyó tres veces con OCR y se comprobaron con la imagen las palabras, los números y los títulos dudosos.</p>"
             "<p><b>Listas de 1996:</b> los Anexos 1 a 8, 10 y 11 se leyeron dos veces con OCR y un programa aparte volvió a leer los códigos y los números por la forma de cada cifra. Todo lo que no coincidía se miró en la imagen. Al final se comparó la descripción de cada producto entre un anexo y otro.</p>"
             "<p>Las tablas del Régimen de Origen se leyeron celda por celda (<code>pdfplumber</code>): los 805 requisitos del Apéndice 1 están numerados del 1 al 805 sin huecos. Las fechas, la vigencia y la síntesis de cada protocolo salen de las fichas de la ALADI.</p>"
             "<p>Del <b>SICE de la OEA</b> se tomaron los textos de las listas de Adecuación del Anexo 12 de los cuatro países, las notas complementarias de Paraguay y el Anexo 15. La tabla de la lista de Paraguay (306 productos) se controló y se completó con las 107 hojas escaneadas de la ALADI. Las dos tablas del Anexo 10 entre Chile y Paraguay salen del texto de la ALADI. El Anexo 15 enumera las normas del MERCOSUR sobre transporte vigentes en 1996; la Comisión Administradora debía identificar cuáles aplicar también con Chile (Artículo 38 del Acuerdo).</p>"
             "<p>De la página del ACE 35 en <b>Siscomex</b> (Brasil) son la ficha técnica y el manual del régimen de origen (en portugués), la Decisión N° 02/2024 de la Comisión Administradora del Acuerdo de Libre Comercio Brasil–Chile y la planilla de preferencias en NALADISA 2012, que pone 100% en sus 6.811 códigos. La consulta en línea de la ALADI (30/12/2026) registra 100% en todos menos seis, que figuran con 0% y la nota «Exceptuado del programa de liberación»: los dos de mercaderías usadas (4012.20.00 y 6309.00.00) y los cuatro de neumáticos recauchutados (4012.11.00, 4012.12.00, 4012.13.00 y 4012.19.00). Para estos cuatro, la ALADI no dice el motivo, y su planilla de 2023 trae a la vez 100% y 0%.</p>"
             "<p>De los Protocolos 21, 31, 39, 52 y 53 está la versión rectificada, que es la que publica la ALADI. Aparte, la ALADI tiene actas de rectificación que solo corrigen la versión en portugués de los Protocolos 1, 46 y 52: no cambian el texto en español y no están en esta lista.</p>"),
    dict(
        carpeta="ace58", aranceles=aranceles.seccion("peru", "Perú", "ace58", DOCS, "El arancel general de Perú promedia 2,3%. Dos de cada tres productos entran libres para todos y el más alto es 11%: lo pagan casi todas las prendas, el calzado y los demás artículos textiles de los capítulos 61 a 64, y una parte de los hilados y tejidos. Entre Perú y Paraguay, los textiles sin requisito de origen tienen el programa en suspenso (ver «Qué dice el Acuerdo»). El arancel aplicado es de 2025 y usa los códigos del Sistema Armonizado de 2022; el techo consolidado usa los de 2017. En algunos códigos el alcance cambió entre las dos ediciones, así que las dos cifras pueden no ser de los mismos productos.", tarjetas_peru), despues_uso=bilaterales("ace58_peru", "Perú", "ace58") + "\n<h2>Cuánto tardó el libre comercio con Perú</h2>\n" + dw("qr1AB", "Desgravación del acuerdo con Perú", 520, 'Datos: <a href="../tablas/desgravacion_peru.csv" download>CSV</a> · <a href="../tablas/desgravacion_peru.xlsx" download>Excel</a>.'), uso=uso.seccion("PE", "Perú", 2011, texto_extra=" El ACE 58 solo es el 22,8%; el resto se declaró con la Preferencia Arancelaria Regional (<a href=\"../arpar4/\">AR.PAR N° 4</a>). La serie empieza en 2011."), sigla="ALADI/AAP.CE/58", nombre="MERCOSUR–Perú", socio="Perú",
        titulo="ACE 58 MERCOSUR–Perú: texto completo y preferencias producto por producto para Paraguay",
        descripcion="El ACE 58 (MERCOSUR–Perú) ordenado y buscable: texto del Acuerdo, 10 anexos, 6 protocolos y un buscador "
                    "con el cronograma de desgravación de cada producto entre Paraguay y Perú.",
        h1="ACE 58: el acuerdo del MERCOSUR con <em>Perú</em>, completo y en un solo lugar",
        lead="El texto del Acuerdo de 2005, sus 10 anexos y los 6 protocolos adicionales, tomados de la ALADI y pasados a texto. "
             "Y un buscador para ver, producto por producto, cuándo llegó al 100% la preferencia entre Paraguay y Perú.",
        kpis=[("30/11/2005", "firmado en Montevideo"), ("06/02/2006", "en vigor entre Paraguay y Perú"), ("6.524", "productos en cada lista Paraguay–Perú"),
              kpi_uso("PE", "Perú")],
        linea=[("30/11/2005", "Firma del Acuerdo; se protocoliza en la ALADI el 7/12/2005. Reemplaza al AAP.R N° 20.", False),
               ("02/01/2006", "En vigor entre Argentina y Perú.", False),
               ("02/01/2006", "En vigor entre Brasil y Perú.", False),
               ("02/01/2006", "En vigor entre Uruguay y Perú.", False),
               ("06/02/2006", "En vigor entre Paraguay y Perú (Decreto 7.110 de Paraguay).", True),
               ("08/02/2006", "Protocolo 2 en vigor entre Brasil y Perú: productos de zonas francas.", False),
               ("07/01/2007", "Protocolo 3 en vigor entre Perú y Uruguay: «tops» de lana.", False),
               ("30/11/2006", "Acta de Rectificación N° 1: corrige la versión en portugués del Acuerdo.", False),
               ("19/12/2006", "Acta de Rectificación del Protocolo 2: corrige la versión en portugués.", False),
               ("05/03/2007", "Acta de Rectificación N° 2: corrige dos ítems del Anexo II-A.", False),
               ("16/10/2007", "Protocolo 4 en vigor entre Paraguay y Perú (firmado el 11/04/2007): maíz amarillo duro y 100% de Paraguay para 10 productos.", True),
               ("28/01/2011", "Protocolo 5 en vigor entre Argentina y Perú.", False),
               ("1/1/2012", "100% para el cronograma general (B3 de Paraguay, B4 de Perú) y el patrimonio histórico (C3.a a C3.g). El C3.h ya tenía 100% desde 2006.", True),
               ("1/1/2017", "100% para los cronogramas más largos (D5 y D6).", True),
               ("27/03/2018", "Firma del Protocolo 6 entre Perú y Brasil: sin fecha de vigencia informada.", False)],
        disposiciones=[
            ("95% o 100%", "maíz amarillo duro", "De Perú a Paraguay (ítem 1005.90.20), la ALADI registra 95% con un cupo anual de 60.000 toneladas, y la aduana de Perú, 100% desde 2017 y sin marca de cupo. El Protocolo 4 fija el 95% como margen inicial, con cronograma D6. El arancel general de Perú para este maíz es 0% en 2026.", "Protocolo 4, artículo 4; ALADI (23/12/2026) y SUNAT (22/12/2026)"),
            ("100%", "10 productos para Perú", "Paraguay otorga 100% de preferencia en fosfato dicálcico, maquillaje y cosméticos, y accesorios de tubería de hierro o acero.", "Protocolo 4, artículo 5"),
            ("{sus} de {textiles}", "textiles en suspenso", "Entre Perú y Paraguay, el programa está en suspenso para los textiles (capítulos 50 a 63) sin requisito de origen en el Apéndice 2 del Anexo V. Solo se mantienen las preferencias del AAP.R N° 20. De los {textiles} códigos textiles, {con} tienen requisito de origen, {sus} están en suspenso y uno es ropa usada ({usado_cod}). En la lista consolidada de ese acuerdo, Perú no dio textiles a Paraguay y Paraguay dio 44% en tres códigos, solo para chompas, sacos o suéteres de fibras acrílicas, de punto no elástico y sin cauchutar.", "Anexo II-B y Protocolo de Adecuación del AAP.R N° 20"),
            ("D5 y D6", "márgenes iniciales de Perú", "En lo que da Perú, los productos de estas categorías mantienen su margen inicial hasta que el cronograma lo alcanza; llegan a 100% en 2017.", "Anexo II-B y Apéndice VIII"),
            ("Zonas francas", "fuera del programa", "El Programa de Liberación no comprende las mercaderías elaboradas en zonas francas o áreas aduaneras especiales, ni las que vienen de ellas. Brasil y Perú tienen un régimen propio en el Protocolo 2.", "Anexo II-B y Protocolo 2"),
            ("Origen", "requisitos Paraguay–Perú", "El Anexo V tiene un apéndice propio con los requisitos específicos de origen entre Paraguay y Perú.", "Anexo V, Apéndice 2"),
            ("Medidas", "especiales", "Para ciertos productos, las Partes pueden suspender o reducir la preferencia si las importaciones causan o amenazan causar daño a la producción propia. El daño se presume cuando se pasan los límites de volumen o de precio del Anexo X, y se tiene que evaluar dentro de los 90 días de aplicada la medida.", "Anexo X, artículos 3 a 5")],
        antes="""<h2>Qué tan rápido llegó cada lado al 100%</h2>
<div class="card"><div class="barras" id="barras"></div><div class="ley" id="ley"></div>
<p class="note">Categorías del Anexo II-B: A = inmediata; B = cronograma general (100% en 2012); C3 = patrimonio histórico (100% en 2012, y el C3.h desde 2006); D5 y D6 = 100% en 2017. Cada producto se cuenta en la categoría de la lista original: los 10 que Paraguay adelantó al 100% el 16/10/2007 (Protocolo 4) siguen en la suya, 8 en B y 2 en «Otros». «Otros»: productos con dos o más tratamientos (Apéndices VII y VIII), excluidos o usados. Es el cronograma escrito en la lista, con los cambios del Protocolo 4: no descuenta los textiles en suspenso.</p></div>""",
        productos=BUSCA.format(texto="Cronograma de cada producto en las listas del Anexo II-B, con los cambios del Protocolo 4 y todos los tratamientos de los productos que tienen más de uno. Los códigos son de la NALADISA 1996, la nomenclatura del Acuerdo. Para buscar por la NCM actual, escribí «ncm» antes del código. La NCM es una referencia: no es la nomenclatura de Perú ni reemplaza el texto legal. Si un código lleva a varios de la NCM, la correspondencia es parcial y depende del producto; «a confirmar» avisa que ese paso sale de una sola ruta o es solo posible. Debajo de cada cronograma está la preferencia que registra la ALADI y, en lo que da Perú, la que registra su aduana (SUNAT). Para ver solo los casos en que las fuentes no coinciden, marcá la casilla: se puede combinar con un código o un nombre. «Cobertura parcial» avisa que falta el arancel general de algunas subpartidas.", ej="maíz, 1005, carne, cupo, ncm 10059010"),
        script="""<script>
const GC = {A:"var(--s1)", B:"var(--s4)", C:"var(--s3)", D:"#a4546b", N:"var(--line)"};
const GT = {A:"var(--bg)", B:"#1d1a1c", C:"var(--bg)", D:"#fff", N:"inherit"};
const NG = {A:"A: inmediata", B:"B: cronograma general, 2012", C:"C3: patrimonio histórico", D:"D5 y D6: 100% en 2017", N:"Otros"};
const gr = c => /^(A|B[34]|C3\\.[a-h]|D[56])( ?\\(1\\))?$/.test(c) ? c[0] : "N";
const cat = c => `<span class="cat" style="background:${GC[gr(c)]};color:${GT[gr(c)]}">${esc(c)}</span>`;
const aladi = ([p, o, k], s) => `<div class="det">${k === "no" || k === "la ALADI registra preferencia" || (s && s[2] === "no") ? "<b>Las fuentes no coinciden.</b> " : ""}Según la ALADI: ${esc(p)}${k === "no" && o ? ". «" + esc(o) + "»" : ""}</div>` + (s ? `<div class="det">Según la SUNAT: ${esc(s[0])}${s[1] ? " (arancel general de Perú: " + esc(s[1]) + ")" : ""}${s[3] ? ". Arancel general, " + esc(s[3]) : ""}</div>` : "");
const verNcm = (t, dudas) => { const l = t ? t.split(" ") : [], m = document.getElementById("q-prod").value.match(/^\\s*ncm[^\\d]*(\\d[\\d.\\s-]*)/i), b = m ? m[1].replace(/\\D/g, "") : "";
  if (b) l.sort((x, y) => y.startsWith(b) - x.startsWith(b));
  const d = dudas ? dudas.split(" ") : [];
  return l.length ? esc(l.slice(0, 12).map(c => c + (d.includes(c) ? " (a confirmar)" : "")).join(", ")) + (l.length > 12 ? " y más" : "") + (l.length > 1 ? ". Coincidencia parcial: depende del producto" : "") : "sin correspondencia encontrada"; };
const lado = ([c, t, y, p, n, v, a, s]) => cat(c) + ` <span class="chica">${t === "Cronograma terminado" ? "100% desde " + y : esc(t) + (y ? "; 100% desde " + y + " según el cronograma" : "")}</span>` +
  v.map(([d, k, m, o]) => `<div class="det">• ${esc(d)}: ${cat(k)}${m ? " margen inicial " + esc(m) + "%" : ""}${o ? " · " + esc(o) : ""}</div>`).join("") +
  (p ? `<div class="det">${esc(p)}</div>` : "") + (n && !v.length ? `<div class="det">${esc(n)}</div>` : v.length && (t === "Programa suspendido" || n.includes("Cupo")) ? `<div class="det">${esc(n)}</div>` : "") + aladi(a, s);
window.PRODUCTOS = {archivo: "preferencias.json", columnas: ["NALADISA 1996", "Producto", "Perú da a Paraguay", "Paraguay da a Perú"],
  filtro: {texto: "Solo donde las fuentes no coinciden", prueba: r => [r[3][6], r[4][6], r[3][7]].some(x => x[2] === "no" || x[2] === "la ALADI registra preferencia")},
  fila: r => [r[0], esc(r[2]) + `<div class="det">NCM actual (referencia): ${verNcm(r[5], r[6])}</div>`, lado(r[3]), lado(r[4])],
  listo: d => {
    d.forEach(r => { r[1] += r[5].split(" ").map(c => " ncm " + c).join(""); });
    const host = document.getElementById("barras");
    [["Perú a Paraguay", 3], ["Paraguay a Perú", 4]].forEach(([nom, k]) => {
      const n = {A:0, B:0, C:0, D:0, N:0}; d.forEach(r => n[gr(r[k][0])]++);
      const tot = d.length;
      host.insertAdjacentHTML("beforeend", `<div class="barra"><div class="t"><b>${nom}</b><span>${Math.round(100 * n.A / tot)}% inmediata · ${fmt(tot)} productos</span></div><div class="pila">` +
        ["A","B","C","D","N"].map(g => `<span style="width:${100 * n[g] / tot}%;background:${GC[g]}" title="${NG[g]}: ${fmt(n[g])}"></span>`).join("") + "</div></div>");
    });
    document.getElementById("ley").innerHTML = ["A","B","C","D","N"].map(g => `<span><i style="background:${GC[g]}"></i>${NG[g]}</span>`).join("");
  }};
</script>""",
        nota_busca="Busca en {busca} de los {docs} documentos: el Acuerdo, los anexos, los protocolos, las normas nacionales y las listas cortas. Las otras {fuera_n} son listas largas. Las de Paraguay y Perú están en el buscador de productos; todas se pueden abrir desde acá: {fuera}.",
        nota_docs="Cada documento tiene su texto y el enlace al original oficial. Las fechas de firma, de protocolización y de entrada en vigor son distintas. Los documentos de Brasil y los antecedentes son informativos: no forman parte del Acuerdo.",
        ejemplo="Por ejemplo: zonas francas, medidas especiales, certificado de origen",
        grupos=["Acuerdo", "Programa de Liberación", "Anexos", "Protocolos adicionales", "Normas nacionales de incorporación", "Documentos técnicos de Brasil", "Antecedentes e información"],
        descargas=[("Preferencias Paraguay–Perú actualizadas con el Protocolo 4 y con la preferencia que registra la ALADI, una fila por producto", "tablas/preferencias_paraguay_peru"),
                   ("Productos con más de un tratamiento (Apéndices VII y VIII), una fila por tratamiento", "tablas/tratamientos_apendices_VII_VIII"),
                   ("Preferencias vigentes para Paraguay en la tabla de la aduana de Perú (SUNAT), con el arancel general", "tablas/sunat_preferencias_para_paraguay"),
                   ("Cambios del Protocolo 4 entre Paraguay y Perú (12 productos)", "tablas/protocolo_4_paraguay_peru"),
                   ("Lista original de Paraguay a Perú, 2005 (Apéndice I-B)", "tablas/paraguay_a_peru"),
                   ("Lista original de Perú a Paraguay, 2005 (Apéndice II-B)", "tablas/peru_a_paraguay"),
                   ("Requisitos específicos de origen Paraguay–Perú (Anexo V, Apéndice 2)", "tablas/requisitos_origen_paraguay_peru"),
                   ("Correspondencia de la NALADISA 1996 con la NCM actual (referencia)", "tablas/correlacion_naladisa96_ncm"),
                   ("Tratamiento por código de la NCM actual (referencia)", "tablas/preferencias_por_ncm")],
        como="<p>Los textos del Acuerdo, los anexos y los protocolos se compararon con los archivos de la <b>ALADI</b>, que es la depositaria, y con las versiones en Word y Excel del <b>SICE</b> (OEA). Cuando no coinciden, vale la ALADI: por ejemplo, en los Artículos 20 y 38. En las listas escaneadas de la ALADI se compararon todos los códigos, cronogramas y márgenes; en las de los otros socios, las descripciones no se compararon palabra por palabra. Los 217 tratamientos de los Apéndices VII y VIII sí se cotejaron uno por uno con el facsímil. Las hojas en portugués del Acta de Rectificación N° 1 (páginas 3 a 347) salen de los archivos de Siscomex (Brasil), con las correcciones selladas; se compararon fila por fila con la imagen.</p>"
             "<p>Las listas Paraguay–Perú tienen 6.524 códigos por lado. Se cotejaron código por código y cronograma por cronograma con la versión en portugués de Siscomex (Brasil). De ellos, 105 tienen dos o más tratamientos, según el producto: están en los Apéndices VII y VIII y suman 217 tratamientos en el texto original.</p>"
             "<p>Cómo leer el tratamiento: «100% desde» es el año en que termina el cronograma. «Programa suspendido» son textiles que solo conservan lo que tenían en el AAP.R N° 20; la nota de cada uno dice si estaba en ese acuerdo. «Producto excluido» es el que la lista deja fuera del Acuerdo. «Preferencia condicionada» son los productos del régimen agropecuario de Perú, con las condiciones de la llamada (1). El margen inicial es el de 2005.</p>"
             "<p>La preferencia «según la ALADI» sale de su <a href=\"https://aam.aladi.org/accesoamercados/consolidado-de-preferencias-otorgadas-y-recibidas/\">consolidado de preferencias</a> (planillas de marzo de 2023). El cupo del maíz también está en su consulta en línea (23/12/2026). Se comparó código por código con el texto del Acuerdo. No coinciden en {disputa} textiles, en los dos sentidos: tienen requisito de origen en el Apéndice 2 del Anexo V, pero la ALADI los registra sin preferencia «hasta que se negocien los Requisitos Específicos de Origen». Tampoco coinciden, de Perú a Paraguay, en el maíz amarillo duro (95% con cupo) y en el aceite de almendra de palma del ítem 1513.21.10 (90%): el cronograma de los dos llega a 100% en 2017. La página muestra los datos de cada fuente y no define cuál se aplica.</p>"
             "<p>«Según la SUNAT» es lo que registra la aduana de Perú para Paraguay en su <a href=\"http://www.aduanet.gob.pe/ol-ad-tg/ServletTGConsultaTablas\">tabla de convenios</a> (ALADLIBE, convenio 358, al 22/12/2026), con el arancel general de la tabla NANDTASA. Registra 100% en el maíz amarillo duro, en el aceite de almendra de palma, en {disputa_sunat} de los {disputa} textiles y en {sus_sunat} textiles con el programa suspendido. La tabla no tiene fila vigente para {sin_fila} de los {codigos} códigos, entre ellos muchos que el Acuerdo y la ALADI ponen en 100%: que falte la fila no quiere decir que no haya preferencia. El arancel general no es la preferencia ni incluye las condiciones, los cupos u otros cobros, como la franja de precios. «Cobertura parcial» quiere decir que falta el arancel de alguna subpartida nacional: pasa en {parcial} códigos ({parcial_cod}). En otros {sin_dato} no hay ningún arancel y el campo queda vacío.</p>"
             "<p>Los {textiles} textiles (capítulos 50 a 63) se reparten en {con} con requisito de origen, {sus} con el programa suspendido y uno de ropa usada ({usado_cod}). De los {sus} suspendidos, de Perú a Paraguay la ALADI registra 100% en {sus_aladi_pe} y la SUNAT, en {sus_sunat}: {sus_sunat_sin} de esos {sus_sunat} no tienen preferencia para la ALADI y {sus_ambas} tienen 100% en las dos ({ambas_cod}). De Paraguay a Perú, la ALADI registra 100% en {sus_aladi_py}. El año que muestra el cronograma no dice si la preferencia se aplica. El 100% no figura en el AAP.R N° 20: su <a href=\"http://www2.aladi.org/biblioteca/publicaciones/aladi/acuerdos/apr/es/apr20/APR_020_Protocolo_Adecuacion.pdf\">lista consolidada</a> (Protocolo de Adecuación, 06/03/1995) no tiene textiles de Perú y tiene tres de Paraguay, con 44% solo para chompas, sacos o suéteres de fibras acrílicas, de punto no elástico y sin cauchutar: 6110.30.10, 6111.30.00 y 6113.00.30 en la NALADI/SA de ese acuerdo, que en su arancel nacional eran 6110.30.00, 6111.30.00 y 6113.00.00. En el consolidado de la ALADI, 6111.30.00 y 6113.00.00 tienen dos líneas: 100% sin detalle y 44% para esas prendas; 6110.30.00 tiene solo 100%. Los protocolos posteriores publicados por la ALADI, hasta 2006, prorrogan las preferencias. </p><p>Por qué los totales no son iguales: la ficha de la ALADI (13/02/2026) cuenta 5.634 productos con preferencia en cada sentido. Su consolidado (marzo de 2023) tiene {aladi_pe} productos con algún margen de Perú a Paraguay y {aladi_py} con 100% de Paraguay a Perú. Estas tablas cuentan {crono} en cada sentido: los que tienen cronograma en el Acuerdo y no están en suspenso.</p>"
             "<p>La NCM se calculó en tres pasos: NALADISA 1996 a SA 2002 con la tabla de Naciones Unidas, SA 2002 a la NCM de 2002 y de ahí a la de noviembre de 2026 con las <a href=\"https://github.com/silvia-mov/nomenclaturas-y-correlaciones-del-mercosur\">correlaciones de la NCM</a>. Si a un código le llegan productos con tratamientos distintos, dice «Tratamiento mixto».</p>"
             "<p>Paraguay incorporó el Acuerdo con el <a href=\"textos/paraguay_decreto_7110_2006.txt\">Decreto 7.110 del 06/02/2006</a> y el Protocolo Adicional N° 1 con el <a href=\"textos/paraguay_decreto_7111_2006.txt\">Decreto 7.111 del mismo día</a>. Los originales están escaneados en el <a href=\"https://decretos.presidencia.gov.py/\">portal de decretos de la Presidencia</a> (el portal muestra el 7.111 como si fuera de 2018). Se transcribieron mirando la imagen. El Decreto 10.842 de 2007, del Protocolo 4, no lo encontré en ese portal.</p>"),
    dict(
        carpeta="ace36", aranceles=aranceles.seccion("bolivia", "Bolivia", "ace36", DOCS, "El arancel general de Bolivia promedia 11,6%. El 61% de los productos paga 10% o más, y el más alto es 40%: lo pagan las prendas, los muebles (menos los de uso médico y los sillones de peluquería, de 12,5% y 15%) y la mayor parte del calzado y de los demás artículos textiles. Con el ACE 36, 6.520 de 6.524 productos originarios tienen preferencia, que es la rebaja sobre ese arancel: 100% en promedio, según la ALADI. Desde 2024 Bolivia es Estado Parte del MERCOSUR y tiene hasta 2028 para adoptar el Arancel Externo Común. El arancel aplicado es de 2026 y usa los códigos del Sistema Armonizado de 2022; el techo consolidado usa los de 2007. En algunos códigos el alcance cambió entre las dos ediciones, así que las dos cifras pueden no ser de los mismos productos.", lambda a, b: {0: f"Promedio simple de {aranceles.num(a.notna().sum(), 0)} subpartidas, sin las preferencias del Acuerdo."}), despues_uso=VIG36, uso=uso.seccion("BO", "Bolivia", 2011, texto_extra=" La serie empieza en 2011."), sigla="ALADI/AAP.CE/36", nombre="MERCOSUR–Bolivia", socio="Bolivia",
        titulo="ACE 36 MERCOSUR–Bolivia: texto completo, anexos y protocolos",
        descripcion="El ACE 36 (MERCOSUR–Bolivia) ordenado y buscable: texto del Acuerdo, 11 anexos, el Protocolo de "
                    "Integración Física y 34 protocolos adicionales, con fecha y síntesis de cada uno.",
        h1="ACE 36: el acuerdo del MERCOSUR con <em>Bolivia</em>, completo y en un solo lugar",
        lead="El texto del Acuerdo de 1996, sus 11 anexos, el Protocolo de Integración Física y los 34 protocolos adicionales, tomados de la ALADI y pasados a texto, con la fecha desde la que cada uno rige entre Paraguay y Bolivia.",
        kpis=[("17/12/1996", "firmado en Fortaleza (Brasil)"), ("28/02/1997", "empezó la desgravación"),
              ("6.520", "productos con preferencia, de 6.524, en los dos sentidos; la preferencia promedio es de 100% (ALADI, 13/02/2026)"), kpi_uso("BO", "Bolivia")],
        linea=[("17/12/1996", "Firma del Acuerdo.", False),
               ("28/02/1997", "Empiezan las preferencias; el Anexo 7 tiene 100% desde el inicio.", False),
               ("21/03/1997", "Decreto N° 16.626: Paraguay incorpora el Acuerdo.", True),
               ("16/04/2002", "Protocolo 14: se profundizan las preferencias (Paraguay: Decreto N° 15.667/2001).", True),
               ("28/06/2004", "Protocolo 11: empieza el Régimen de Solución de Controversias definitivo (Paraguay: Decreto N° 14.924/2001).", True),
               ("2006", "100% para el cronograma general y los Anexos 1, 3 y 4.", False),
               ("2011", "100% para los productos sensibles del Anexo 5.", False),
               ("2014", "100% para el Anexo 6: termina el Programa de Liberación.", False),
               ("19/06/2024", "Protocolo 30: rige entre Paraguay y Bolivia el certificado de origen digital (Paraguay: Decreto N° 1.398/2024).", True),
               ("07/08/2024", "Bolivia ingresa al MERCOSUR como Estado Parte. El ACE 36 sigue vigente.", False),
               ("24/04/2025", "Protocolo 34: rige entre Paraguay y Bolivia el nuevo plazo del drawback, 8/8/2028 (Paraguay: Decreto N° 3.594/2025).", True),
               ("24/07/2025", "Protocolo 33: nuevas reglas de acumulación de origen, también con Colombia, Ecuador y Perú (Paraguay: Decreto N° 3.814/2025).", True)],
        disposiciones=[
            ("8/8/2028", "fin de la preferencia con drawback", "Desde esa fecha, los productos con insumos importados temporalmente o con drawback no tienen preferencia. El plazo original se cambió seis veces.", "Acuerdo, artículo 19, según el Protocolo 34"),
            ("3 países", "acumulación con Colombia, Ecuador y Perú", "Un insumo originario de esos países puede contar como propio si, entre otras condiciones, ya tiene 100% de preferencia y un requisito de origen definitivo en los acuerdos de todos los países signatarios con ellos.", "Anexo 9, artículo 7, según el Protocolo 33"),
            ("Zonas francas", "sin preferencia", "Las mercancías elaboradas en zonas francas o áreas aduaneras especiales de la otra Parte, o que vienen de ellas, pagan el arancel que se cobra a terceros países.", "Acuerdo, artículo 11"),
            ("Digital", "certificado de origen", "Entre Paraguay y Bolivia, el certificado digital vale lo mismo que el de papel desde el 19/06/2024.", "Protocolo 30"),
            ("Anexo 8", "Régimen de Adecuación de Paraguay", "Lista de aranceles residuales que Paraguay aplicaba a Bolivia mientras avanzaba la desgravación. Ya terminó.", "Anexo 8, Paraguay"),
            ("Hidrovía", "objetivo del Acuerdo", "Entre sus objetivos está facilitar la navegación por la Hidrovía Paraná–Paraguay (Puerto Cáceres–Puerto Nueva Palmira); el Protocolo de Integración Física lo desarrolla.", "Acuerdo, artículo 1")],
        ejemplo="Por ejemplo: drawback, hidrovía, certificado de origen, salvaguardia",
        grupos=["Acuerdo", "Anexos del Programa de Liberación", "Otros anexos", "Protocolos adicionales", "Guías de otros países"],
        descargas=[("Vigencia de los 34 protocolos entre Paraguay y Bolivia", "tablas/vigencia_protocolos"),
                   ("Normas con las que Paraguay incorporó el Acuerdo y sus protocolos", "tablas/normas_paraguay"),
                   ("Decretos con los que Bolivia puso en vigor el Acuerdo y sus protocolos", "tablas/normas_bolivia")],
        nota_docs="Cada documento lleva sus fechas (firma, depósito y la del encabezado), su vigencia según la ALADI, cómo se obtuvo el texto y el enlace al original. Los que dicen «escaneado; texto comprobado» se leyeron con OCR y se comprobaron con el original; ante cualquier duda, vale el original de la ALADI.",
        como="<p>Los textos salen de los 66 archivos que publica la <b>ALADI</b> para el ACE 36. 38 tienen texto y se leyeron con <code>pdftotext</code>; 28 son imágenes escaneadas (1.594 páginas). En las Actas de Rectificación de los Protocolos 4, 11 y 16 está escaneada solo la segunda hoja, con la página corregida.</p>"
             "<p><b>Escaneados comprobados:</b> los Anexos 10 y 11, el Protocolo de Integración Física, el Protocolo 3, el anexo del Protocolo 26, las notas complementarias a los artículos 5, 6 y 7 y las Actas de Rectificación del Acuerdo y del Protocolo 1 se leyeron dos veces con OCR y se comprobaron con la imagen de cada página. Para otros cinco se usó una copia digital, comparada con dos lecturas del original: el Acuerdo (World Trade Institute), el Anexo 9 (<a href=\"https://senavex.gob.bo/wp-content/uploads/2020/04/04.-ANEXO-9.pdf\">SENAVEX de Bolivia</a>), el Protocolo 2 (<a href=\"https://www.gub.uy/ministerio-economia-finanzas/sites/ministerio-economia-finanzas/files/2020-09/pdf%20segundo%20protocolo%20adicional.pdf\">Ministerio de Economía de Uruguay</a>) y los Protocolos 33 y 34 (Presidencia de Uruguay). Los requisitos específicos de origen de 1996 (Apéndices 1 y 2 del Anexo 9) se leyeron tres veces con OCR, se comprobaron con la imagen de cada página y sus 722 códigos coinciden con la <a href=\"https://www.gov.br/siscomex/pt-br/acordos-comerciais/ace-36-mercosul-bolivia\">copia digital en portugués de Brasil</a>.</p>"
             "<p><b>Listas de 1996:</b> los Anexos 1 a 8 se leyeron dos veces con OCR y un programa aparte volvió a leer los códigos y los números por la forma de cada cifra. Todo lo que no coincidía se miró en la imagen. Al final, los códigos, las preferencias, los aranceles residuales y las fechas se compararon con la <a href=\"https://www.gov.br/siscomex/pt-br/acordos-comerciais/ace-36-mercosul-bolivia\">copia digital en portugués de Brasil</a>; donde hay diferencia, se dejó lo que dice el original en español. En la lista de Bolivia del Anexo 2, la hoja 219 está en blanco en el archivo de la ALADI.</p>"
             "<p>Las listas quedan como texto: no se pasaron a tablas porque sus cronogramas terminaron (el último, en 2014). La <a href=\"http://www2.aladi.org/SitioALADI/documentos/FichasDescriptivasAcuerdos/FD_AAP.CE_36_Argentina_Bolivia_Brasil_Paraguay_Uruguay.pdf\">ficha de la ALADI</a> (13/02/2026) cuenta 6.520 productos con preferencia sobre 6.524 (nomenclatura NALADISA 1996), con 100% de promedio, en los dos sentidos.</p>"
             "<p>Las fechas, la vigencia y las normas de cada protocolo salen de las fichas de la ALADI, consultadas el 24/12/2026.</p>"),
    dict(
        carpeta="ace59", nota_docs="Cada documento tiene el enlace a su original. La fecha de firma, la de depósito en la ALADI, la del encabezado y la de entrada en vigor son distintas: cada una lleva su nombre. Las fechas de vigencia salen de las fichas de la ALADI (consultadas el 23/12/2026); el catálogo trae las de todos los pares de países.",
        nota_busca="Busca en 24 textos: el Acuerdo, los anexos de texto corrido, los protocolos y la guía de Brasil. Las otras 13 son listas de productos y no entran en la búsqueda; si escribís un código (por ejemplo, 15079000), aparecen los enlaces a las listas donde está.",
        script='<script>window.LISTAS_TXT = "listas.json";</script>',
        leyenda="Barra clara: antes de regir · oscura: en vigor hasta hoy (para Paraguay, con Ecuador y Venezuela; con Colombia, ver el ACE 72)",
        aranceles=aranceles.seccion("ecuador", "Ecuador", "ace59", DOCS, "El arancel general de Ecuador es de 13,3% en promedio y un tercio de los productos con dato paga 20% o más. Los promedios más altos están en textiles, calzado y prendas, donde muchos aranceles son específicos (por kilo o por par) y la OMC los convierte a porcentaje, por eso pasan de 100%. La carne paga 36% en promedio. Lo que se paga con el acuerdo depende de cada producto: hay preferencias fijas menores a 100%, cupos y requisitos de origen. El arancel aplicado es de 2026 y usa los códigos del Sistema Armonizado de 2022; el techo consolidado usa los de 2017. En algunos códigos el alcance cambió entre las dos ediciones, así que las dos cifras pueden no ser de los mismos productos.", tarjetas_ecuador), despues_uso=bilaterales("ace59_ecuador", "Ecuador", "ace59", "No forman parte del ACE 59, y que estén en esta lista no significa que estén vigentes. Incluye el acuerdo bilateral de complementación económica de 1994, antecedente del ACE 59.") + bilaterales("ace59_venezuela", "Venezuela", "ace59", "No forman parte del ACE 59, y que estén en esta lista no significa que estén vigentes. Son sobre todo de energía (petróleo venezolano) e inversiones. El Acuerdo de Alcance Parcial de 2008 es el AAP.CE N° 64 de la ALADI; sobre su entrada en vigor, la ficha de la ALADI dice «No se cuenta con información» (consultada el 23/12/2026). El Protocolo de Adhesión de Venezuela al MERCOSUR (2006) es multilateral.", titulo="Otros acuerdos"), uso=uso.seccion("EC", "Ecuador", 2011, texto_extra=" La serie de esta página empieza en 2011.") + "\n" +
            uso.seccion("VE", "Venezuela", 2011, titulo="Y de lo que vende a Venezuela") + "\n" +
            uso.seccion("CO", "Colombia", 2011, hasta=2018, titulo="Colombia: exportaciones de 2011 a 2018",
                        texto_extra="Desde 2019, entre Paraguay y Colombia se aplica el ACE 72 (<a href=\"../ace72/\">ver su página</a>). Un decreto paraguayo de 2020 (N° 3959) mantiene también el ACE 59 con Colombia hasta que se cumplan los artículos 39 y 43 del ACE 72."), sigla="ALADI/AAP.CE/59", nombre="MERCOSUR–Colombia, Ecuador y Venezuela", socio="Ecuador",
        titulo="ACE 59 MERCOSUR–Colombia, Ecuador y Venezuela: texto completo y listas de Paraguay",
        descripcion="El ACE 59 (MERCOSUR–Comunidad Andina) ordenado y buscable: texto del Acuerdo, 9 anexos, 10 protocolos y "
                    "todas las listas de preferencias y de origen en las que participa Paraguay.",
        h1="ACE 59: el acuerdo del MERCOSUR con <em>Colombia, Ecuador y Venezuela</em>",
        lead="El texto del Acuerdo de 2004, sus 9 anexos, los 10 protocolos adicionales y todas las listas en las que participa Paraguay, tomados de la ALADI y del SICE (OEA) y pasados a texto.",
        kpis=[("18/10/2004", "firmado en Montevideo"), ("10", "protocolos adicionales"),
              kpi_uso("EC", "Ecuador"), ("ACE 72", "rige hoy la relación de Paraguay con Colombia")],
        linea=[("18/10/2004", "Firma del Acuerdo y del Protocolo 1 (Régimen de Solución de Controversias).", False),
               ("05/01/2005", "El Acuerdo entra en vigor para los primeros pares de países; los demás se suman hasta el 19/04/2005.", False),
               ("19/04/2005", "El Acuerdo entra en vigor para Paraguay con Colombia, con Ecuador y con Venezuela (Paraguay: Decreto N° 5.130/2005).", True),
               ("12/05/2005", "Acta de Rectificación N° 1: agrega porcentajes de 100 que faltaban en los cuadros del Anexo II.", False),
               ("30/03/2006", "Protocolo 2: firma. Prorroga hasta el 30/06/2006 requisitos de origen transitorios entre Brasil, Colombia, Ecuador y Venezuela.", False),
               ("30/06/2006", "Protocolo 3: firma. Prorroga esos requisitos hasta el 31/12/2006.", False),
               ("18/08/2006", "Protocolo 4: firma del cambio de las notas de los capítulos 61 a 63 en las listas entre Ecuador y Paraguay. Según la ALADI, no entró en vigor.", True),
               ("21/05/2008", "Protocolos 5, 6 y 7: firma. Cambian listas, notas y requisitos de origen; su vigencia depende de cada par de países.", False),
               ("27/05/2009", "Protocolo 1 (Solución de Controversias): entra en vigor para todas las partes.", False),
               ("30/12/2009", "Protocolo 8: firma de las preferencias brasileñas para productos ecuatorianos. Rige entre Brasil y Ecuador desde el 23/03/2011.", False),
               ("31/12/2010", "Protocolo 5: entra en vigor entre Paraguay y Colombia (notas sobre bienes de uso automotor, artículos 5 y 7; Paraguay: Decreto N° 5.927/2010). Según la ALADI, no entró en vigor con Ecuador ni con Venezuela.", True),
               ("22/12/2011", "Protocolo 9: firma del cambio de nombre del Acuerdo. Según la ALADI, no entró en vigor.", False),
               ("29/01/2019", "Entre Paraguay y Colombia empieza a regir el ACE 72.", True),
               ("19/08/2020", "Decreto N° 3959: Paraguay mantiene también el ACE 59 con Colombia hasta que se cumplan los artículos 39 y 43 del ACE 72, y acepta los certificados de origen de los dos.", True),
               ("24/11/2026", "Protocolo 10: firma. Incorpora el acuerdo automotor entre Argentina y Ecuador, firmado en Quito el 06/08/2026. Según la ALADI, no entró en vigor.", False)],
        disposiciones=[
            ("Listas", "Paraguay con cada país andino", "Paraguay tiene listas propias de preferencias para Colombia, Ecuador y Venezuela (Apéndice 2) y listas bilaterales con dos o más cronogramas (Apéndices 4.7, 4.8 y 4.9).", "Anexo II"),
            ("Recibe", "preferencias para Paraguay", "Colombia, Ecuador y Venezuela tienen listas propias para Paraguay (Apéndices 3.3, 3.7 y 3.11), además de su lista para el MERCOSUR (Apéndice 1).", "Anexo II"),
            ("Origen", "requisitos bilaterales", "Requisitos específicos de origen de Paraguay con Colombia, Ecuador y Venezuela (Apéndices 3.7, 3.8 y 3.9).", "Anexo IV"),
            ("Textiles", "Ecuador–Paraguay", "El Protocolo 4 elimina la nota que dice que los productos de los capítulos 61, 62 y 63 no se desgravan entre Ecuador y Paraguay. Según la ALADI, no entró en vigor (consultado el 23/12/2026).", "Protocolo 4 (2006)"),
            ("Usados", "fuera de la rebaja general", "Las mercancías usadas no se benefician del Programa de Liberación Comercial. Las listas de Ecuador para Paraguay traen igual una preferencia para neumáticos usados de uso automotriz (83%) y artículos de prendería (40%).", "Acuerdo, artículo 11; Anexo II, Apéndice 3.7")],
        ejemplo="Por ejemplo: medidas especiales, certificado de origen, salvaguardia",
        grupos=["Acuerdo", "Anexos", "Programa de Liberación", "Protocolos adicionales", "Guías de otros países"],
        descargas=[("Ecuador a Paraguay: productos con alguna preferencia fija (719 códigos; 7 de ellos siguen el Programa dentro del cupo)", "tablas/ecuador_a_paraguay_preferencias_congeladas"),
                   ("Ecuador a Paraguay: productos que tuvieron una preferencia fija hasta 2007, 2012 o 2016 y después siguieron el Programa (541 códigos)", "tablas/ecuador_a_paraguay_preferencias_historicas"),
                   ("Ecuador a Paraguay: códigos con condiciones especiales (15 sujetos a un acuerdo posterior de las Partes y 2 sin fila en el Apéndice 3.7)", "tablas/ecuador_a_paraguay_condiciones_especiales"),
                   ("Ecuador: productos con franja de precios en su arancel (207 subpartidas)", "tablas/ecuador_franja_precios"),
                   ("Comunidad Andina: precio de referencia, derecho variable y arancel total de los 13 productos marcadores, por quincena (346 circulares, de agosto de 2012 a la primera quincena de enero de 2027)", "tablas/can_franja_precios_quincenal")],
        como="<p>Se tomaron los 66 archivos que publica la <b>ALADI</b> para el ACE 59. Se pasaron a texto el Acuerdo, sus anexos, los protocolos y todas las listas en las que participa Paraguay. Las 30 listas entre otros países (por ejemplo, Colombia–Argentina) figuran en el catálogo como «no transcriptas».</p>"
             "<p>El Acuerdo, sus anexos y las listas de preferencias se tomaron de las planillas y páginas del <b>SICE (OEA)</b> y se comprobaron con los PDF de la ALADI o con su consolidado de preferencias (planillas de 2023). La planilla del SICE con la lista de Ecuador está incompleta: desde el código 39045000 se leyó el PDF de la ALADI con un programa y cada fila se comprobó con el consolidado y con la imagen. Del Protocolo 10 se comprobaron con la imagen los artículos, los 533 códigos, sus descripciones y sus aranceles. El catálogo dice qué se comprobó en cada uno.</p>"
             "<p>En las tablas de Ecuador, la preferencia es la rebaja sobre el arancel, no el arancel que se paga. Cuando varios productos comparten un cupo, la cantidad es una sola para todos: la columna CUPO_GRUPO indica cuáles son, para no sumarla varias veces. Si la ALADI deja vacío el campo de preferencia, no se lo toma como 0%. En cinco productos (cuatro cortes de carne bovina y un yogur), la <a href=\"https://mesadeservicios.aduana.gob.ec/arancel/\">aduana de Ecuador</a> muestra 100% para Paraguay y el Acuerdo dice 95% y 35% dentro del cupo (consultado el 30/12/2026): la tabla deja los porcentajes del Acuerdo y lo avisa en la columna ACLARACION.</p>"
             "<p>La franja de precios es un sistema de la Comunidad Andina que suma un derecho o hace una rebaja al arancel de algunos productos agropecuarios según su precio de referencia, que cambia cada quincena. Los productos salen de la <a href=\"https://mesadeservicios.aduana.gob.ec/arancel/\">consulta de arancel de la aduana de Ecuador</a> y los valores, de las <a href=\"https://www.comunidadandina.org/franja-de-precios/\">circulares de la Comunidad Andina</a> (consultadas el 26/12/2026); la tabla trae el enlace a cada una. El arancel total es el general y no descuenta las preferencias de este Acuerdo. Hay datos de todas las quincenas desde agosto de 2012, menos la segunda de julio de 2020 (circular 608), que no se encontró en el sitio. En 182 circulares la tabla está escaneada: los valores se leyeron de la imagen, con doble control, y la columna LECTURA lo indica. En las circulares 579 (primera quincena de mayo de 2019, los 13 productos), 581 (trigo, primera de junio de 2019) y 667 (aceites de soya y de palma), el comunicado y la resolución del mismo PDF traen precios distintos; la tabla usa los del comunicado.</p>"),
    dict(
        carpeta="ace62", sigla="ALADI/AAP.CE/62", nombre="MERCOSUR–Cuba", socio="Cuba", titulo_linea="De la firma a las preferencias completas",
        uso=uso.seccion("CU", "Cuba", 2011, texto_extra=" La serie empieza en 2011. Un solo envío puede cambiar mucho el porcentaje de un año a otro."),
        titulo="ACE 62 MERCOSUR–Cuba: texto completo, anexos y preferencias de Paraguay",
        descripcion="El ACE 62 (MERCOSUR–Cuba) ordenado y buscable: texto del Acuerdo, ocho anexos, cinco actas de rectificación y la preferencia de cada producto entre Paraguay y Cuba.",
        h1="El acuerdo del MERCOSUR con <em>Cuba</em>, completo y en un solo lugar",
        lead="El texto oficial del Acuerdo de Complementación Económica N° 62, tomado de la ALADI, y la preferencia que Paraguay y Cuba se dan en cada producto. "
             "No abarca todo el comercio: vale solo para los productos de sus dos listas.",
        kpis=[("2.653", "productos en los que Cuba da una preferencia a Paraguay (2.171 llegan al 100%)"),
              ("1.242", "productos en los que Paraguay da una preferencia a Cuba (1.111 llegan al 100%)"), kpi_uso("CU", "Cuba")],
        linea=[("21/07/2006", "Firma del Acuerdo en Córdoba (Argentina).", False),
               ("02/07/2007", "Entra en vigor entre Argentina y Cuba.", False),
               ("02/07/2007", "Entra en vigor entre Brasil y Cuba.", False),
               ("03/09/2008", "Entra en vigor entre Uruguay y Cuba.", False),
               ("24/02/2009", "Entra en vigor entre Paraguay y Cuba (Decreto N° 1.570/2009).", True),
               ("01/01/2011", "Terminan los cronogramas del Anexo III: las preferencias con cronograma 1 quedan en el 100%.", False)],
        disposiciones=[
            ("60%", "de insumos de otros países, como máximo", "Vale para Paraguay cuando el proceso no cambia de partida: los materiales de terceros países (valor CIF) pueden llegar al 60% del valor FOB del producto. Para los demás países el tope es 50%. No se aplica a los vehículos, chasis y carrocerías de las partidas 8701 a 8707, que deben cumplir un mínimo de contenido regional calculado sobre el valor ex fábrica. Si las Partes acuerdan un requisito específico para un producto, rige ese requisito.", "Anexo IV, artículo 4, incisos d), f) y g)"),
            ("Puerto fluvial", "también sirve para calcular el origen", "Para Paraguay, el valor CIF de los insumos se puede medir en un puerto marítimo o fluvial de cualquiera de las Partes Signatarias.", "Anexo IV, artículo 5"),
            ("50%", "para el ensamblaje o montaje, desde 2011", "Paraguay y Cuba tuvieron un tope más alto al principio: 60% hasta 2008 y 55% en 2009 y 2010. Argentina, Brasil y Uruguay tuvieron 50% desde el inicio.", "Anexo IV, artículo 4, inciso e)"),
            ("67", "productos de la lista de Cuba sin preferencia para Paraguay", "Están marcados con la letra «E»: por ejemplo, azúcar de caña, café tostado, mostaza, helados y cigarrillos.", "Anexo II y Anexo III, inciso k)")],
        productos=BUSCA.format(texto="La preferencia es la parte del arancel que se descuenta: con 100%, no se paga arancel. Se muestra el nivel final, que rige desde 2011 como máximo, y debajo el cronograma. "
                               "Los códigos son de la NALADISA 2002, la nomenclatura del Acuerdo, y no siempre coinciden con la NCM actual. Muchas descripciones son cortas, como «Los demás»: conviene buscar por código. Si las dos listas nombran distinto el mismo código, se muestran los dos textos.", ej="carne, 0201, soja, tabaco, papel"),
        script="""<script>
const lado = (c, f, o) => {
  if (!c) return '<span class="chica">No está en la lista</span>';
  const t = c === "E" ? "<b>Sin preferencia</b>" : f ? `<b>${f}%</b>` : "<b>Sin definir</b>";
  const d = c === "E" ? "Letra E" : c === "2" ? "El texto dice «2», sin la letra. Todos los cronogramas 2 terminan en 90%" : /^\\d+%?$/.test(c) ? "Preferencia fija" : "Cronograma " + c.replace("/", " o ");
  const n = /^preferencia fija$/i.test(o) ? "" : o;
  return `${t}<br><span class="chica">${esc(d)}${n ? "<br>" + esc(n) : ""}</span>`;
};
window.PRODUCTOS = {archivo: "preferencias.json",
  columnas: ["Código", "Producto", "Cuba da a Paraguay", "Paraguay da a Cuba"],
  fila: r => { const [c, p] = r[1].split(" // "); return [r[0], p ? `${esc(c)}<br><span class="chica">(lista de Cuba)</span><br>${esc(p)}<br><span class="chica">(lista de Paraguay)</span>` : esc(c), lado(r[2], r[3], r[4]), lado(r[5], r[6], r[7])]; }};
</script>""",
        ejemplo="Por ejemplo: salvaguardia, certificado de origen, Comisión Administradora, denuncia",
        grupos=["Acuerdo", "Anexos", "Actas de Rectificación", "Norma de Paraguay"],
        nota_busca="Busca en el Acuerdo, los anexos de texto corrido, las actas y el decreto (no en las listas de productos).",
        nota_docs="Cada documento tiene el enlace a su original. En el índice de la ALADI encontré el Acuerdo y cinco Actas de Rectificación; no encontré protocolos adicionales. Ante cualquier duda, vale el original.",
        descargas=[("Preferencias entre Paraguay y Cuba, producto por producto (3.094 productos)", "tablas/preferencias_paraguay_cuba"),
                   ("Anexo I: lo que cada país del MERCOSUR otorga a Cuba (1.242 productos)", "tablas/anexo_i_mercosur_otorga_a_cuba"),
                   ("Anexo II: lo que Cuba otorga a cada país del MERCOSUR (2.720 productos)", "tablas/anexo_ii_cuba_otorga_al_mercosur"),
                   ("Anexo III: los 70 cronogramas, con la preferencia de cada año", "tablas/cronogramas_anexo_iii")],
        como='<p>El texto es el del <b>Acuerdo Rectificado</b> que publica la <a href="https://www2.aladi.org/nsfaladi/textacdos.nsf/4d5c18e55622e1040325749000756112/f85abd0d9bde5004032578af005a1727?OpenDocument">ALADI</a>, '
             "su depositaria. Los PDF ya traen el texto: no hizo falta OCR. Las actas se copiaron de su ficha en la ALADI. El <b>Decreto N° 1.570/2009</b> está escaneado en el <a href=\"https://decretos.presidencia.gov.py/\">portal de decretos de la Presidencia</a>: se transcribió mirando la imagen y se comparó con dos lecturas con OCR.</p>"
             "<p>Las tablas salen de leer los cuadros de los Anexos I y II con un programa. La columna de preferencia final se calculó con los cronogramas del Anexo III. En 40 de los 868 productos que están en las dos listas, Cuba y Paraguay describen distinto el mismo código: la tabla conserva los dos textos y dice de qué lista es cada uno. En el Anexo I, la columna ACLARACION señala los cinco ítems de juguetes que comparten un cupo de Argentina, corregido por el Acta de Rectificación N° 1.</p>"
             "<p><b>Control:</b> la cantidad de productos con preferencia coincide con la <a href=\"https://www2.aladi.org/SitioALADI/documentos/FichasDescriptivasAcuerdos/FD_AAP.CE_62_Argentina_Brasil_Cuba_Paraguay_Uruguay.pdf\">ficha descriptiva</a> "
             "de la ALADI para los cuatro países, en los dos sentidos. La preferencia de Paraguay y Cuba se comparó además, producto por producto, con el consolidado de preferencias de la ALADI (2023). Hay dos diferencias:</p>"
             "<ul><li><b>4818.30.00</b> (manteles y servilletas), lo que da Paraguay: el Anexo I dice solo «2», sin la letra del cronograma. Todos los cronogramas 2 terminan en 90%, pero la ALADI registra 2%. Aquí queda sin definir.</li>"
             "<li><b>2921.19.00</b> (monoetilamina y trietilamina), lo que da Cuba: el Anexo II usa ese código y la ALADI lo registra como 2921.19.10. La preferencia es la misma, 100%.</li></ul>"
             "<p>El Acuerdo dejó sin efecto las preferencias de los acuerdos anteriores de cada país del MERCOSUR con Cuba: ACE 43, 44, 45 y 52 (artículo 29). Dura por tiempo indefinido (artículo 32).</p>"),
    dict(
        carpeta="ace54", sigla="ALADI/AAP.CE/54", nombre="MERCOSUR–México", socio="México", titulo_linea="De la firma a la entrada en vigor",
        titulo="ACE 54 MERCOSUR–México: texto del acuerdo marco",
        descripcion="El ACE 54 (MERCOSUR–México), acuerdo marco firmado en 2002 y vigente desde el 05/01/2006: texto completo, acta de rectificación y fechas.",
        h1="El acuerdo marco del MERCOSUR con <em>México</em>, completo y en un solo lugar",
        lead="El ACE 54 tiene ocho artículos: fija el objetivo de crear un Área de Libre Comercio y las reglas para negociarla. No tiene listas de productos ni baja aranceles por sí solo. "
             "Las preferencias entre México y Paraguay están en otro acuerdo, el <a href=\"../aapr38/\">AAP.R N° 38</a> de la ALADI.",
        kpis=[("05/07/2002", "firmado en Buenos Aires"), ("05/01/2006", "entra en vigor"),
              ("8", "artículos, sin listas de productos"), ("AAP.R N° 38", "el acuerdo que tiene las preferencias entre México y Paraguay (tiene <a href=\"../aapr38/\">su propia página</a>)")],
        linea=[("05/07/2002", "Se firma el ACE 54 en Buenos Aires.", False),
               ("20/03/2003", "Acta de Rectificación de la ALADI: quita de los artículos 2 y 7 la mención de los Anexos I a V.", False),
               ("05/12/2005", "Paraguay comunica a la ALADI que lo incorporó (Nota N° 215, Decreto N° 6.643).", True),
               ("05/01/2006", "Entra en vigor el ACE 54.", True)],
        titulo_disp="Qué dispone el acuerdo",
        disposiciones=[
            ("Área de Libre Comercio", "el objetivo", "Prevé crearla con la eliminación de gravámenes, restricciones y demás obstáculos al comercio recíproco.", "Artículo 1, letra a)"),
            ("Marco", "reúne otros acuerdos", "Forman parte los acuerdos de México con cada Estado Parte del MERCOSUR, el del sector automotor y los que se celebren entre el MERCOSUR y México. Cada uno sigue sus propias reglas y dura hasta que se implemente el Acuerdo de Libre Comercio.", "Artículo 2, párrafos 1 y 3"),
            ("Periódicas", "negociaciones para ampliar", "Desde la firma, las Partes negocian para ampliar y profundizar cualquiera de esos acuerdos.", "Artículo 2, párrafo 2"),
            ("Comisión", "quién lo administra", "La Comisión Administradora reúne al Grupo Mercado Común y a la Secretaría de Economía de México. Se reúne dos veces al año y decide por consenso.", "Artículo 4")],
        ejemplo="Por ejemplo: Área de Libre Comercio, sector automotor, adhesión",
        grupos=["Acuerdo"],
        nota_busca="Busca en el ACE 54 y en su Acta de Rectificación.",
        nota_docs="Cada documento lleva su enlace al original y las fechas de la ficha de la ALADI.",
        descargas=[],
        fuente_pie="ALADI (textos oficiales y fichas de vigencia, consultadas el 24/12/2026)",
        como="<p>Los dos textos salen de los PDF digitales de la <b>ALADI</b>, depositaria del acuerdo, y se compararon palabra por palabra con ellos.</p>"
             "<p>El texto del ACE 54 que publica la ALADI ya incluye la rectificación de 2003. El Acta se deja aparte para que se vea qué cambió.</p>"
             "<p>La fecha de vigencia y la norma de Paraguay son las de la <a href=\"http://www2.aladi.org/nsfaladi/textacdos.nsf/0f226c9002f6aebf03257491004226fe/6c4982455f815da30325789300485baf?OpenDocument\">ficha de la ALADI</a>. El texto del Decreto N° 6.643 no lo encontré en la búsqueda web del 24/12/2026.</p>"),
    dict(
        carpeta="ace55", sigla="ALADI/AAP.CE/55", nombre="MERCOSUR–México (sector automotor)", socio="México", titulo_linea="De la firma a la vigencia para Paraguay",
        titulo="ACE 55 MERCOSUR–México: sector automotor, texto y situación de Paraguay",
        descripcion="El ACE 55 (MERCOSUR–México), acuerdo del sector automotor vigente para Paraguay desde el 01/02/2011: texto completo, régimen de origen, protocolos y qué dice sobre Paraguay.",
        h1="El acuerdo automotor del MERCOSUR con <em>México</em> y qué dice sobre Paraguay",
        lead="El ACE 55 fija reglas comunes para vehículos, máquinas y autopartes nuevos. El acceso a cada mercado se define en un apéndice por país. "
             "<b>El de Paraguay con México dice «Reservado para uso futuro»: no tiene lista de productos ni preferencias.</b>",
        kpis=[("01/02/2011", "entra en vigor entre Paraguay y México"), ("Sin lista", "el apéndice de Paraguay con México está reservado para uso futuro"),
              ("51", "líneas de productos en el Anexo I, repartidas en siete grupos (sin las autopartes)")],
        linea=[("27/09/2002", "Se firma el ACE 55 en Montevideo.", False),
               ("01/01/2003", "Entra en vigor entre México y los demás países del MERCOSUR.", False),
               ("10/07/2007", "Primer Protocolo Adicional: cambia los plazos del libre comercio. La ALADI dice que no entró en vigor para Paraguay.", False),
               ("31/12/2010", "Decreto N° 5.935: Paraguay dispone la vigencia del acuerdo.", True),
               ("01/02/2011", "Entra en vigor entre Paraguay y México.", True),
               ("28/02/2011", "Segundo Protocolo Adicional: el certificado de origen vale 365 días.", False),
               ("09/09/2011", "Tercer y Cuarto Protocolo Adicional: nuevos plazos y reglas que siguen desde julio de 2011.", False)],
        titulo_disp="Qué dispone el acuerdo",
        disposiciones=[
            ("Reservado", "el apéndice de Paraguay con México", "El Apéndice III se incorporará cuando terminen las negociaciones entre los dos países. En la ALADI no encontré un texto posterior que lo complete.", "Artículo 17 y Apéndice III"),
            ("2011", "fin de la transición prevista en 2002", "El texto original preveía llegar al libre comercio el 30/06/2011 y, mientras tanto, aplicar los apéndices de cada país. Los protocolos de 2007 y 2011 cambiaron los plazos; la ALADI no informa que rijan para Paraguay.", "Artículo 5"),
            ("Ocho grupos", "qué productos cubre", "Automóviles, vehículos hasta 8.845 kg, vehículos de más de 8.845 kg, ómnibus, carrocerías, remolques, máquinas agrícolas y viales, y autopartes. Siempre nuevos.", "Artículo 3 y Anexo I"),
            ("Origen", "cuánto debe ser de la región", "Para los vehículos, el contenido regional mínimo es 60% en Argentina y Brasil, 50% en Uruguay y 30% en México. El anexo no nombra un porcentaje para Paraguay.", "Anexo II, Artículo 6, párrafo 2"),
            ("Usados", "se pueden restringir", "Cada país puede mantener prohibiciones o restricciones a la importación de bienes usados.", "Artículo 4"),
            ("Cuarto Protocolo", "vuelve a nombrar a Paraguay", "Dice que el paso al libre comercio entre Paraguay y México se fijará cuando terminen esas negociaciones. La ALADI no informa su vigencia para Paraguay.", "Cuarto Protocolo, Artículo 3")],
        despues_uso='<p>El acuerdo marco entre el MERCOSUR y México está en la página del <a href="../ace54/">ACE 54</a>. Los otros acuerdos automotores de Paraguay son el <a href="../ace13/">ACE 13</a> (Argentina) y el <a href="../ace74/">ACE 74</a> (Brasil).</p>',
        ejemplo="Por ejemplo: Paraguay, contenido regional, bienes usados",
        grupos=["Acuerdo y anexos", "Decreto de Paraguay", "Protocolos y actas del acuerdo", "Apéndices de Argentina, Brasil y Uruguay con México (solo enlaces)"],
        nota_busca="Busca en el acuerdo, el régimen de origen, los protocolos, las actas y el decreto de Paraguay.",
        nota_docs="Cada documento lleva su enlace al original y las fechas de la ficha de la ALADI. Los apéndices de Argentina, Brasil y Uruguay con México no se aplican a Paraguay: se enlazan al original y no se transcribieron.",
        descargas=[("Productos del Anexo I: 51 líneas en siete grupos (NALADISA 2002). Es la cobertura del acuerdo, no una lista de preferencias de Paraguay", "tablas/productos_anexo_i_ace_55")],
        fuente_pie="ALADI (textos oficiales, fichas de vigencia y ficha descriptiva) y Presidencia de la República del Paraguay (Decreto N° 5.935/2010), consultadas el 24/12/2026",
        como="<p>Los textos salen de los PDF digitales de la <b>ALADI</b>, depositaria del acuerdo. Se leyeron dos veces con métodos distintos y se compararon palabra por palabra. La lista del Anexo I se comparó con los códigos y las palabras del PDF.</p>"
             "<p>El <b>Decreto N° 5.935</b> está escaneado en el <a href=\"https://decretos.presidencia.gov.py/\">portal de decretos de la Presidencia</a>. Se transcribió mirando la imagen y se comparó con una lectura con OCR.</p>"
             "<p><b>Vigencia:</b> la fecha para Paraguay es la de la <a href=\"https://www2.aladi.org/nsfaladi/textacdos.nsf/0f226c9002f6aebf03257491004226fe/66471eca652fa28203257893004d50fb?OpenDocument\">ficha de la ALADI</a>. También la da el <a href=\"https://sidof.segob.gob.mx/notas/docFuente/5602072\">Diario Oficial de México</a>. "
             "La ficha pone 2011 como año del decreto; el original dice 31 de diciembre de 2010.</p>"
             "<p><b>Preferencias:</b> la <a href=\"https://www2.aladi.org/SitioALADI/documentos/FichasDescriptivasAcuerdos/FD_AAP.CE_55_Argentina_Brasil_M%C3%A9xico_Paraguay_Uruguay.pdf\">ficha descriptiva de la ALADI</a>, actualizada el 13/02/2026, "
             "trae cuadros de preferencias de México con Argentina, Brasil y Uruguay, y ninguno con Paraguay.</p>"),
    dict(
        carpeta="ace64", sigla="ALADI/AAP.CE/64", nombre="Paraguay–Venezuela", socio="Venezuela", titulo_linea="Fechas del acuerdo",
        titulo="ACE 64 Paraguay–Venezuela: texto y lista de productos",
        descripcion="El ACE 64 (Paraguay–Venezuela), firmado en 2008: texto completo y lista de 47 productos de Paraguay. La ALADI no informa su entrada en vigor.",
        h1="El acuerdo de Paraguay con <em>Venezuela</em>, completo y en un solo lugar",
        lead="Venezuela se compromete a eliminar los aranceles de una lista de productos de Paraguay. <b>No consta que el acuerdo esté vigente:</b> "
             "la ALADI no informa una fecha de entrada en vigor y su informe de 2024 lo cuenta entre los acuerdos que no entraron en vigor.",
        kpis=[("16/08/2008", "firmado en San Pedro, Paraguay"), ("Sin fecha", "la ALADI no informa su entrada en vigor"),
              ("33", "productos de Paraguay con desgravación total prevista"), ("14", "productos más con acceso previsto sin licencias de importación")],
        linea=[("16/08/2008", "Se firma el acuerdo en San Pedro, Paraguay.", True),
               ("09/02/2009", "Texto publicado por la ALADI (ALADI/AAP.CE/64).", False),
               ("05/06/2009", "Nota venezolana a la ALADI sobre su incorporación (N° II.2.U3.E1/Rep 1434).", False)],
        titulo_disp="Qué dispone el acuerdo",
        disposiciones=[
            ("Solo Venezuela", "quién da la preferencia", "Venezuela otorga a Paraguay desgravación total y acceso efectivo para los productos de la lista anexa. El acuerdo no prevé preferencias de Paraguay a Venezuela.", "Artículo 2 y lista anexa"),
            ("33 y 14", "dos grupos de productos", "La lista tiene 33 productos con código de Venezuela y otros 14 para los que se prevé acceso efectivo, sin licencias de importación.", "Lista anexa"),
            ("Origen", "solo productos de Paraguay", "Se aplica a los productos originarios de Paraguay según el régimen general de origen de la ALADI (Resolución 252).", "Artículo 5"),
            ("Dos avisos", "cuándo entraría en vigor", "Rige desde que las dos Partes se comuniquen por escrito que cumplieron sus formalidades internas. En la ficha de la ALADI figura la nota de Venezuela; para Paraguay dice que no se cuenta con información.", "Artículo 6; ficha de la ALADI (24/12/2026)")],
        despues_uso='<p>Las preferencias entre Paraguay y Venezuela del acuerdo del MERCOSUR están en la página del <a href="../ace59/">ACE 59</a>.</p>',
        productos=BUSCA.format(texto="Los 47 productos de la lista anexa. Es lo que prevé el acuerdo: no consta que esté vigente. Los códigos son NALADISA 96.", ej="carne, girasol, 4412"),
        script="""<script>
window.PRODUCTOS = {archivo: "preferencias.json", columnas: ["NALADISA 96", "Código de Venezuela", "Producto", "Qué prevé la lista"],
  fila: r => [r[0], r[4] || "no figura", esc(r[1]), r[3]]};
</script>""",
        ejemplo="Por ejemplo: desgravación, oferta exportable, origen",
        grupos=["Acuerdo"],
        nota_busca="Busca en los seis artículos del acuerdo (no en la lista de productos).",
        nota_docs="Cada documento lleva su enlace al original y las fechas de la ficha de la ALADI.",
        descargas=[("Lista de 47 productos de Paraguay (NALADISA 96 y código de Venezuela)", "tablas/venezuela_a_paraguay_ace_64")],
        fuente_pie="ALADI (texto oficial, ficha del acuerdo consultada el 24/12/2026 e informe ALADI/SEC/di 3242)",
        como="<p>El texto y la lista salen del PDF digital de la <b>ALADI</b>, depositaria del acuerdo. El texto se comparó palabra por palabra y la lista se revisó contra la imagen de las páginas.</p>"
             "<p>Algunas descripciones están cortadas en el original y se dejaron así (por ejemplo, 2306.10.00). El original trae al pie la nota «* Sujeto al déficit por estacionalidad», sin señalar a qué producto corresponde.</p>"
             "<p><b>Vigencia:</b> la <a href=\"http://www2.aladi.org/nsfaladi/textacdos.nsf/0f226c9002f6aebf03257491004226fe/2df8425dd5723492032576aa0040dc09?OpenDocument\">ficha de la ALADI</a> dice «No se cuenta con información» para Paraguay y para la entrada en vigor. "
             "El <a href=\"http://www2.aladi.org/biblioteca/Publicaciones/ALADI/Secretaria_General/SEC_di/3200/3242.pdf\">informe ALADI/SEC/di 3242</a> (12/02/2025) lo cuenta entre los que no entraron en vigor. "
             "Tampoco encontré un proyecto de ley que lo apruebe en el <a href=\"https://silpy.congreso.gov.py/web/\">sistema de información del Congreso</a> (SILpy, búsqueda del 24/12/2026).</p>"),
    dict(
        carpeta="ace13", sigla="ALADI/AAP.CE/13", nombre="Argentina–Paraguay (sector automotor)", socio="Argentina", titulo_linea="Del acuerdo de 1989 al acuerdo automotor",
        titulo="ACE 13 Argentina–Paraguay: acuerdo automotor, cupos y lista de 653 productos",
        descripcion="El ACE 13 (Argentina–Paraguay) y su acuerdo automotor, vigente desde el 01/04/2020: texto completo, 653 productos con su requisito de origen y el cupo de autopartes hasta 2025.",
        h1="El acuerdo automotor de Paraguay con <em>Argentina</em>, completo y en un solo lugar",
        lead="Vehículos, máquinas agrícolas y viales, y autopartes: 653 productos que se comercian sin arancel entre los dos países si cumplen el requisito de origen. "
             "El acuerdo automotor es el Segundo Protocolo Adicional del ACE 13, que se firmó en 1989 y tuvo sus propias listas de productos.",
        kpis=[("01/04/2020", "entra en vigor el acuerdo automotor"), ("653", "productos: 561 autopartes y 92 vehículos y máquinas"),
              ("100%", "de preferencia en los dos sentidos si se cumple el origen"),
              ("2026", "termina el cupo para autopartes de Paraguay con contenido regional reducido: el cuadro dice «Libre comercio»")],
        linea=[("28/11/1989", "Se firma en Asunción el ACE 13.", False),
               ("02/07/1990", "Listas iniciales de productos, con las preferencias de cada país (Primer Protocolo de 1990).", False),
               ("06/11/1992", "Listas adaptadas a la nomenclatura NALADISA (Protocolo de Adecuación).", False),
               ("27/12/1994", "Controles nuevos y sanciones para los certificados de origen (Primer Protocolo de 1994).", False),
               ("25/10/2019", "Se firma en Asunción el acuerdo automotor.", False),
               ("01/04/2020", "Entra en vigor el acuerdo automotor (Paraguay: Decreto N° 3.369).", True),
               ("01/01/2026", "Libre comercio para las autopartes de Paraguay: termina el cupo con contenido regional reducido.", True)],
        titulo_disp="Lo principal del acuerdo automotor",
        disposiciones=[
            ("100%", "de preferencia, sin arancel", "Vale en los dos sentidos para los productos automotores nuevos que cumplan el origen. La única excepción fue el código 8703.33.90: 50% en 2020, 75% en 2021 y 100% desde 2022.", "Segundo Protocolo, Artículo 3 del acuerdo automotor"),
            ("50%", "de contenido regional mínimo del MERCOSUR", "Es la regla general. Para las autopartes, a más tardar desde el 01/01/2023 se usa el requisito de cada código del Apéndice II.", "Artículo 4"),
            ("USD 45 millones", "por año, de 2021 a 2025", "Dentro de este cupo, las autopartes hechas en Paraguay entraban a Argentina con menos contenido regional: de 41% en 2021 a 47% en 2025. Desde 2026 el cuadro dice «Libre comercio» y se aplica el requisito del Apéndice II.", "Artículo 5"),
            ("Vehículos usados", "qué dice sobre Paraguay", "Paraguay revisará su política de importación de vehículos usados, según lo que se acuerde en el régimen automotor del MERCOSUR y con normas ambientales, de salud pública y de seguridad.", "Artículo 7"),
            ("Origen", "el mismo certificado del MERCOSUR", "En observaciones se escribe «ACE No. 13 - Automotor». En lo demás se aplican las reglas de origen del MERCOSUR.", "Artículo 9"),
            ("Comité Automotor", "sigue el acuerdo", "Puede cambiar la lista de productos, actualizar el contenido regional y proponer cupos mayores. También es donde se consultan las diferencias entre las partes.", "Artículos 1, 5, 12 y 13")],
        productos=BUSCA.format(texto="Los 653 productos del acuerdo automotor. Con el requisito de origen cumplido, la preferencia es 100% en los dos sentidos. Muchos se llaman «Los demás»: en ese caso conviene buscar por los primeros números del código (NCM 2017).", ej="cinturones, 8708, cables"),
        script="""<script>
window.PRODUCTOS = {archivo: "preferencias.json", columnas: ["NCM 2017", "Producto", "Grupo", "Requisito de origen"],
  fila: r => [r[0], esc(r[1]), r[3], esc(r[4])]};
</script>""",
        ejemplo="Por ejemplo: vehículos usados, certificado de origen, Comité Automotor",
        grupos=["Segundo Protocolo Adicional (sector automotor)", "Acuerdo de 1989", "Protocolos y actas de 1990 a 1994", "Listas de productos de 1990 y 1992"],
        nota_busca="Busca en el acuerdo, sus protocolos y sus actas (no en las listas de productos).",
        nota_docs="Cada documento lleva su enlace al original, las fechas de la ficha de la ALADI y cómo se obtuvo el texto. Las listas de 1990 y 1992 están escaneadas con letra poco clara: se enlazan al original y no se pasaron a tabla para no publicar errores.",
        descargas=[("Lista de 653 productos: grupo, observación y requisito de origen (NCM 2017)", "tablas/productos_ace_13"),
                   ("Cupo de autopartes y contenido regional por año, y preferencia del código 8703.33.90", "tablas/cupos_y_origen_ace_13")],
        fuente_pie="ALADI (textos oficiales, fichas de vigencia y ficha descriptiva, consultadas el 24/12/2026) y Ministerio de Industria y Comercio (Circular VMCS/DGCE/DOCE N° 06/2024)",
        como="<p>Los PDF de la <b>ALADI</b>, depositaria del acuerdo, están escaneados. Los textos se transcribieron mirando la imagen de cada página y se compararon con una lectura con OCR.</p>"
             "<p><b>Control de la lista:</b> cada celda se leyó tres veces y las dudas se resolvieron con la imagen. Los 561 códigos de autopartes son los mismos en el Apéndice I y en el Apéndice II. Las descripciones son las del PDF. "
             "El requisito «ICR de 50%» de los 92 vehículos y máquinas no está en la lista: es la regla general del Artículo 4. ICR es el índice de contenido regional.</p>"
             "<p><b>Cupo de autopartes:</b> el cuadro del Artículo 5 se comparó con la <a href=\"https://www.mic.gov.py/wp-content/uploads/2024/09/CIRCULAR-ACE-13-ARGENTINA_AUTOPARTES_texto.pdf\">Circular VMCS/DGCE/DOCE N° 06/2024</a> del Ministerio de Industria y Comercio, que explica cómo llenar el certificado de origen: coincide.</p>"
             "<p><b>Vigencia:</b> la fecha es la de la <a href=\"https://www2.aladi.org/nsfaladi/textacdos.nsf/0f226c9002f6aebf03257491004226fe/7e1f2e3cddafb696032567ec007c6823?OpenDocument\">ficha de la ALADI</a>. También la da la <a href=\"https://www.boletinoficial.gob.ar/detalleAviso/primera/227312/20200330\">Circular 1/2020 de la AFIP</a> (Argentina).</p>"
             "<p><b>Por qué 653 y no 442:</b> la <a href=\"https://www2.aladi.org/SitioALADI/documentos/FichasDescriptivasAcuerdos/FD_AAP.CE_13_automotor_Argentina_Paraguay.pdf\">ficha descriptiva de la ALADI</a> cuenta 442 ítems de otra nomenclatura (NALADISA 2017). Acá se cuentan los códigos NCM que figuran en el protocolo.</p>"
             "<p>El acuerdo automotor rige por tiempo indefinido. Cuando entre en vigor la política automotriz del MERCOSUR, sus reglas pasarán al <a href=\"../ace18/\">ACE 18</a> (Artículo 14).</p>"),
    dict(
        carpeta="ace74", sigla="ALADI/AAP.CE/74", nombre="Brasil–Paraguay (sector automotor)", socio="Brasil", titulo_linea="De la firma al cupo de maquila de 2027",
        titulo="ACE 74 Brasil–Paraguay: acuerdo automotor, cupos y lista de 734 productos",
        descripcion="El ACE 74 (Brasil–Paraguay, sector automotor), vigente desde el 28/09/2020: texto completo, 734 productos con su requisito de origen y los cupos de autopartes y maquila.",
        h1="El acuerdo automotor de Paraguay con <em>Brasil</em>, completo y en un solo lugar",
        lead="Vehículos, máquinas agrícolas y viales, y autopartes: 734 productos que se comercian sin arancel entre los dos países si cumplen el requisito de origen. "
             "Las autopartes hechas en Paraguay bajo el régimen de maquila tienen reglas y cupos propios, que cambian el 1 de enero de 2027.",
        kpis=[("28/09/2020", "entra en vigor"), ("734", "productos: 641 autopartes y 93 vehículos y máquinas"),
              ("100%", "de preferencia en los dos sentidos si se cumple el origen (Paraguay completó su cronograma en 2023)"),
              ("USD 680 millones", "cupo de 2026 para autopartes de Paraguay con 48% de contenido regional")],
        linea=[("11/02/2020", "Se firman en Asunción el ACE 74 y su primer protocolo.", False),
               ("28/09/2020", "Entran en vigor los dos. Brasil da 100% de preferencia desde este día (Paraguay: Decretos N° 4.087 y N° 4.088).", True),
               ("01/01/2023", "Paraguay llega a 100% de preferencia en los 734 productos.", True),
               ("01/01/2024", "Cupo compartido para maquila: las autopartes hechas bajo este régimen pasan a usar el cupo del Artículo 7.", True),
               ("01/01/2027", "Cupo propio para las autopartes de maquila: USD 750 millones por año.", True)],
        disposiciones=[
            ("Maquila", "autopartes hechas en Paraguay", "Hasta el 31/12/2023 entraban a Brasil sin cupo. Del 01/01/2024 al 31/12/2026 usan el cupo del Artículo 7. Desde el 01/01/2027 tienen uno propio de USD 750 millones por año, con 50% de contenido regional o el requisito específico de la lista.", "Primer Protocolo, Artículo 12"),
            ("48%", "de contenido regional en 2026", "Las autopartes de Paraguay que no llegan al requisito de la lista pueden entrar a Brasil con un contenido regional menor, dentro de un cupo anual: USD 620 millones con 45% en 2025 y USD 680 millones con 48% en 2026. El cuadro termina en 2026.", "Primer Protocolo, Artículo 7"),
            ("3.000 autos", "por año, en cada sentido", "Los autos de la partida 87.03 pueden cumplir con 35% de contenido regional dentro de un cupo de 3.000 unidades por año, desde 2021.", "Primer Protocolo, Artículo 8"),
            ("10.000 unidades", "de vehículos híbridos, eléctricos y otros", "Es un cupo anual en cada sentido, con 35% de contenido regional. Para lo hecho en Paraguay el mínimo empezó en 30% en 2020 y llegó a 35% en 2024.", "Primer Protocolo, Artículo 9"),
            ("Tasas consulares", "exención que da Paraguay", "Luego del octavo año de vigencia, Paraguay exime de las tasas consulares a los productos automotores originarios de Brasil.", "Primer Protocolo, Artículo 19"),
            ("Sin zonas francas", "qué queda afuera", "El Protocolo no se aplica a productos fabricados en zonas francas y solo cubre bienes nuevos.", "Primer Protocolo, Artículos 2 y 28")],
        productos=BUSCA.format(texto="Los 734 productos del Anexo I. Con el requisito de origen cumplido, la preferencia hoy es 100% en los dos sentidos. Muchos se llaman «Los demás»: en ese caso conviene buscar por los primeros números del código (NCM 2017).", ej="cinturones, 8708, cables"),
        script="""<script>
window.PRODUCTOS = {archivo: "preferencias.json", columnas: ["NCM 2017", "Producto", "Grupo", "Arancel base de Paraguay", "Requisito de origen"],
  fila: r => [r[0], esc(r[1]), r[3], r[4] + "%", esc(r[5])]};
</script>""",
        ejemplo="Por ejemplo: maquila, certificado de origen digital, vehículos usados",
        grupos=["Acuerdo", "Primer Protocolo Adicional"],
        nota_busca="Busca en el acuerdo marco, en el Primer Protocolo Adicional y en sus anexos (no en la lista de productos).",
        nota_docs="Cada documento lleva su enlace al original, las fechas de la ficha de la ALADI y cómo se obtuvo el texto. En la ALADI encontré un solo protocolo adicional (consulta del 24/12/2026).",
        descargas=[("Lista de 734 productos: arancel base, cronograma y requisito de origen (NCM 2017)", "tablas/productos_ace_74"),
                   ("Cupos y contenido regional mínimo por año", "tablas/cupos_y_origen_ace_74")],
        fuente_pie="ALADI (textos oficiales y fichas de vigencia, consultadas el 24/12/2026) y Siscomex de Brasil (control de la lista)",
        como="<p>Los PDF de la <b>ALADI</b>, depositaria del acuerdo, están escaneados. Los textos se leyeron dos veces con OCR y las diferencias se resolvieron con la imagen de la página. Los cuadros de cupos se copiaron mirando la imagen.</p>"
             "<p><b>Control de la lista:</b> cada celda se leyó tres veces. Los códigos, aranceles, cronogramas y requisitos de origen de los 734 productos se compararon uno a uno con la planilla en portugués de <a href=\"https://www.gov.br/siscomex/pt-br\">Siscomex</a> (Brasil): coinciden todos. "
             "Las descripciones son las del PDF en español, con sus propias palabras.</p>"
             "<p><b>Arancel base y cronograma:</b> son los que figuran en el Anexo I para las importaciones de Paraguay. Con el cronograma A la preferencia es 100% desde 2020, con el B desde 2022 y con el C desde 2023. Si Paraguay baja un arancel, el nuevo reemplaza al arancel base (Anexo I).</p>"
             "<p><b>Reglas de origen:</b> el Artículo 14 remite al régimen de origen del MERCOSUR (<a href=\"../ace18/\">ACE 18</a>) o al que lo sustituya. La <a href=\"http://www2.aladi.org/SitioALADI/documentos/FichasDescriptivasAcuerdos/FD_AAP.CE_74_automotor_Brasil_Paraguay.pdf\">ficha descriptiva de la ALADI</a> indica cuál se aplica.</p>"
             "<p>El Protocolo rige por tiempo indefinido o hasta que el sector automotor se incorpore al régimen general del MERCOSUR (Artículo 23).</p>"),
    dict(
        carpeta="ace76", sigla="ALADI/AAP.CE/76", nombre="MERCOSUR–Panamá", socio="Panamá", titulo_linea="Del acuerdo regional al acuerdo con el MERCOSUR",
        titulo="ACE 76 MERCOSUR–Panamá: texto y preferencias que ya rigen con Paraguay",
        descripcion="El ACE 76 (MERCOSUR–Panamá), acuerdo marco vigente desde el 28/01/2026, y las preferencias que Panamá y Paraguay se dan por los acuerdos regionales de la ALADI.",
        h1="El acuerdo del MERCOSUR con <em>Panamá</em>, completo y en un solo lugar",
        lead="El ACE 76 es un acuerdo marco de ocho artículos: fija objetivos y reglas para negociar, y no tiene listas de productos. "
             "Las preferencias entre Panamá y Paraguay vienen de dos acuerdos regionales de la ALADI, que también están aquí.",
        kpis=[("06/12/2024", "firmado en Montevideo"), ("28/01/2026", "entra en vigor para todas las Partes"),
              ("155", "productos de Paraguay que Panamá libera por completo (acuerdo regional <a href=\"../aram3/\">AR.AM N° 3</a>)"),
              ("34%", "rebaja del arancel que Panamá da a Paraguay en los demás productos, salvo una lista de 960 (acuerdo regional <a href=\"../arpar4/\">AR.PAR N° 4</a>)")],
        linea=[("02/02/2012", "Panamá adhiere a los acuerdos regionales AR.AM N° 3 y AR.PAR N° 4 de la ALADI.", False),
               ("23/10/2012", "Rige entre Panamá y Paraguay el AR.AM N° 3: arancel cero en Panamá para 155 productos (Paraguay: Decreto N° 9.942).", True),
               ("03/12/2012", "Rige entre Panamá y Paraguay la Preferencia Arancelaria Regional, AR.PAR N° 4 (Paraguay: Decreto N° 9.943).", True),
               ("06/12/2024", "Se firma el ACE 76 en Montevideo.", False),
               ("18/12/2025", "Paraguay aprueba el ACE 76 (Decreto N° 5.170, Gaceta Oficial N° 309) y lo comunica a la ALADI el 29/12/2025.", True),
               ("28/01/2026", "Entra en vigor el ACE 76 para todas las Partes.", True)],
        disposiciones=[
            ("Sin listas", "el ACE 76 no baja aranceles por sí solo", "Reúne los acuerdos que Panamá tenga o firme con cada Estado Parte y con el MERCOSUR, y prevé negociaciones periódicas para ampliarlos. En la ALADI no encontré un acuerdo bilateral de este tipo entre Panamá y Paraguay.", "ACE 76, Artículo 2; consulta de acuerdos de la ALADI (24/12/2026)"),
            ("155", "productos libres en Panamá", "Panamá eliminó por completo los gravámenes de una nómina de productos originarios de Paraguay: semillas de girasol, fécula de mandioca, aceites, dulces, calzado y muebles, entre otros.", "AR.AM N° 3, adhesión de Panamá, Artículo 2 y Anexo"),
            ("34%", "lo que Panamá rebaja a Paraguay", "Es el porcentaje que un país de desarrollo intermedio, como Panamá, da a un país mediterráneo de menor desarrollo económico relativo, como Paraguay. Quedan fuera 960 productos, pero esa lista no se aplica a los productos paraguayos con «comercio significativo»: los que en alguno de los tres años anteriores fueron al menos el 1% de las exportaciones de Paraguay a la región, sin contar los combustibles (partidas 27.09 a 27.14).", "AR.PAR N° 4, Segundo Protocolo Adicional, Artículos 5 y 8; adhesión de Panamá, Anexo"),
            ("12%", "lo que Paraguay rebaja a Panamá", "Es el porcentaje que un país de menor desarrollo económico relativo da a uno de desarrollo intermedio. Quedan fuera los 1.912 productos de su lista de excepciones; el máximo permitido es 1.920.", "AR.PAR N° 4, Segundo Protocolo Adicional, Artículos 5 y 8; listas de excepciones")],
        productos=BUSCA.format(texto="Los 155 productos de Paraguay que Panamá libera por completo (AR.AM N° 3). Los códigos son NALADISA 2007.", ej="girasol, mandioca, muebles"),
        script="""<script>
window.PRODUCTOS = {archivo: "preferencias.json", columnas: ["NALADISA 2007", "Producto", "Panamá da a Paraguay"],
  fila: r => [r[0], esc(r[1]), "100% de rebaja: arancel cero"]};
</script>""",
        ejemplo="Por ejemplo: Área de Libre Comercio, Comisión Administradora, adhesión",
        grupos=["Acuerdo del MERCOSUR", "Preferencias que ya rigen entre Panamá y Paraguay"],
        nota_busca="Busca en el ACE 76 y en las dos adhesiones de Panamá (no en las listas de productos).",
        nota_docs="Cada documento lleva su enlace al original, la fecha de vigencia según la ficha de la ALADI y cómo se comprobó el texto.",
        nota_pdf="Los PDF originales no se publican aquí: están en la ALADI (ALADI/AAP.CE/76, ALADI/AR.AM/3 y ALADI/AR.PAR/4).",
        descargas=[("Nómina de 155 productos que Panamá libera a Paraguay (NALADISA 2007)", "tablas/panama_libera_a_paraguay_ar_am_3"),
                   ("Lista de 960 productos que Panamá dejó fuera de la Preferencia Arancelaria Regional (NALADI/NCCA)", "tablas/panama_excepciones_ar_par_4"),
                   ("Lista de 1.912 productos que Paraguay dejó fuera de la Preferencia Arancelaria Regional (NALADI/NCCA)", "tablas/paraguay_excepciones_ar_par_4")],
        fuente_pie="ALADI (textos oficiales y fichas de vigencia, consultadas el 24/12/2026); IMPO, Uruguay (texto digital del ACE 76)",
        como="<p>El PDF del ACE 76 en la <b>ALADI</b> está escaneado. Se usó el texto digital que publicó Uruguay (<b>IMPO</b>, Decreto N° 59/025) y se lo comparó palabra por palabra con dos lecturas del PDF de la ALADI: no hay diferencias, fuera de los errores de lectura.</p>"
             "<p>Los protocolos de adhesión de Panamá y sus listas salen de los PDF digitales de la ALADI. La lista de excepciones de Panamá tiene 960 filas, las mismas que cuenta el Protocolo.</p>"
             "<p>La lista de excepciones de Paraguay sale de la <a href=\"http://www2.aladi.org/biblioteca/publicaciones/aladi/acuerdos/Regionales/ES/04/web/Lista.xlsx\">planilla de la ALADI</a> con las listas de todos los países, que la Secretaría General armó con las notas que enviaron los países. En esa planilla, los 960 códigos de Panamá son los mismos que los del Protocolo.</p>"
             "<p>Los porcentajes de la Preferencia Arancelaria Regional son los del <a href=\"http://www2.aladi.org/biblioteca/publicaciones/aladi/acuerdos/Regionales/es/04/AR_PAR_004_002.pdf\">Segundo Protocolo Adicional del AR.PAR N° 4</a>, leídos en la imagen de la página 2. La rebaja se calcula sobre el arancel general.</p>"),
    dict(
        carpeta="sacu", sigla="Ley N° 4.560/2012", nombre="MERCOSUR–SACU", socio="la SACU", titulo_linea="De la firma a la vigencia",
        uso=uso.seccion("ZA", "Sudáfrica", 2011, texto_extra=" La serie empieza en 2011. Botsuana, Lesoto, Namibia y Esuatini no figuran en estos datos."),
        titulo="Acuerdo MERCOSUR–SACU: texto completo y anexos en español",
        descripcion="El Acuerdo Preferencial de Comercio entre el MERCOSUR y la Unión Aduanera de África del Sur (Sudáfrica, "
                    "Botsuana, Lesoto, Namibia y Esuatini), con sus 7 anexos, tal como lo aprobó Paraguay por la Ley N° 4.560/2012.",
        h1="El acuerdo del MERCOSUR con la <em>Unión Aduanera de África del Sur</em>, completo y en un solo lugar",
        lead="El texto del Acuerdo y sus 7 anexos, que Paraguay aprobó por la Ley N° 4.560/2012, y la preferencia de cada producto entre Paraguay y la SACU. "
             "La SACU reúne a Sudáfrica, Botsuana, Lesoto, Namibia y Esuatini (antes Suazilandia).",
        kpis=[("1.059", "productos en los que la SACU da una preferencia a Paraguay (465 con 100%)"),
              ("1.038", "productos en los que Paraguay da una preferencia a la SACU (764 con 100%)"),
              ("15/12/2008", "firmado por el MERCOSUR en Salvador (Brasil); la SACU firmó en Maseru (Lesoto) el 3/4/2009"),
              ("23/01/2012", "promulgada la Ley N° 4.560, que lo aprueba en Paraguay"),
              ("01/04/2016", "entra en vigor, según el MRE de Paraguay y la Cancillería argentina"), kpi_uso("ZA", "Sudáfrica")],
        linea=[("16/12/2004", "Entendimiento de Belo Horizonte entre la SACU y el MERCOSUR sobre la conclusión del Acuerdo.", False),
               ("15/12/2008", "Firma del MERCOSUR en Salvador (Brasil).", False),
               ("3/4/2009", "Firma de la SACU en Maseru (Lesoto).", False),
               ("30/08/2010", "Acta de Rectificación del Ministerio de Relaciones Exteriores de Paraguay, como depositario: corrige errores de forma de la versión en portugués. El texto en español no cambia.", False),
               ("6/12/2011", "El Congreso paraguayo sanciona la ley que lo aprueba.", True),
               ("23/01/2012", "Se promulga la Ley N° 4.560 (publicada el 25/01/2012).", True),
               ("01/04/2016", "Entra en vigor. El Artículo 36 pide que pasen 30 días desde que todas las Partes reciben el aviso de que terminaron los trámites internos.", False)],
        disposiciones=[
            ("Depósito", "Paraguay guarda el Acuerdo por el MERCOSUR", "El Gobierno de Paraguay es el depositario por el MERCOSUR y, con la Secretaría de la SACU, notifica la fecha de entrada en vigor.", "Acuerdo, Artículos 40 y 41"),
            ("Soja, carne y aceites", "cupos propios de Paraguay", "La SACU da una preferencia de 25% dentro de cupos anuales para Paraguay: soja (10.000 t), aceite de soja en bruto (5.000 t), aceite de girasol en bruto (4.000 t) y carne bovina deshuesada congelada (250 t). El arancel de Sudáfrica escribe ese 25% de otra forma: dentro del cupo se paga «25% of the General Rate» (25% del arancel general).",
             "Anexo II; <a href=\"https://www.sars.gov.za/legal-lprim-ce-sch1gen-general-notes-to-schedules-to-customs-and-excise-act/\">arancel de Sudáfrica, Notas Generales, nota M.4</a>"),
            ("Cupos", "condiciones para usarlos", "Van del 1 de enero al 31 de diciembre y el saldo no pasa al año siguiente. El país que exporta controla el cupo: no puede emitir certificados de origen por más de lo asignado e informa cada seis meses a la Secretaría de la SACU. El producto no puede tener subsidios a la exportación ni ayudas internas que distorsionen el comercio y la producción, y el certificado de origen debe decirlo en el casillero 7. El cupo se reparte entre los cinco países de la SACU: en el reparto del primer año, Sudáfrica tiene el 80%.",
             "<a href=\"https://www.sars.gov.za/legal-lprim-ce-sch1gen-general-notes-to-schedules-to-customs-and-excise-act/\">Arancel de Sudáfrica, Notas Generales, nota M.4</a>"),
            ("Trigo duro", "preferencia solo para Paraguay", "La SACU rebaja 50% del arancel del trigo duro de Paraguay, sin límite de cantidad.", "Anexo II"),
            ("Ropa de algodón", "solo Paraguay y Uruguay", "Conjuntos y pantalones para hombres, vestidos y camisas de punto, de algodón: 10% de rebaja desde el 1/1/2011, según el Anexo.", "Anexo II"),
            ("Industrias nacientes", "consultas si afectan a Paraguay", "Botsuana, Lesoto, Namibia y Esuatini pueden aplicar derechos para proteger industrias nacientes; si afectan las exportaciones preferenciales de Paraguay o Uruguay, deben notificar y abrir consultas.", "Acuerdo, Artículo 6, inciso e)"),
            ("MIC", "emite los certificados de origen", "En Paraguay, la autoridad para los certificados de origen del Acuerdo es el Ministerio de Industria y Comercio.", "Anexo III, Artículo 1"),
            ("Inglés", "el texto que prevalece", "El Acuerdo se firmó en español, portugués e inglés; en caso de duda, prevalece el inglés.", "Acuerdo, cierre")],
        productos=BUSCA.format(texto="La preferencia es la parte del arancel que se descuenta: con 100%, no se paga arancel. Lo que da Paraguay usa la NCM 2019. Lo que da la SACU usa códigos de 2007, que no siempre coinciden con los actuales. "
                               "Se muestra la partida y la subpartida en español y, al final, la descripción de la lista, que en la de la SACU está en inglés.", ej="1201, 0202, 1507, cuero, papel"),
        script="""<script>
const nota = {"Margin of preference is applicable to Argentina and Brazil only": "Solo para Argentina y Brasil", "Margin of preference is applicable to Brazil only": "Solo para Brasil",
  "Preference to Paraguay only, without quantitative restriction.": "Solo para Paraguay, sin límite de cantidad"};
const trad = n => nota[n] || (/^(Solamente|Excepto|Preferencia|Para) /.test(n) ? n : "") || (/1 January 2011/.test(n) ? "Solo para Paraguay y Uruguay, desde el 1/1/2011" : /2,4-dichloro/.test(n) ? "100% si el principio activo es 2,4-D (ácido 2,4-diclorofenoxiacético) o sus derivados" : "");
window.PRODUCTOS = {archivo: "preferencias.json",
  columnas: ["Código", "Producto", "Quién da la preferencia", "Preferencia"],
  fila: r => [r[0], esc(r[1]), r[2] ? "Paraguay a la SACU" : "La SACU a Paraguay",
    (r[3] ? `<b>${r[3]}%</b>` : "<b>Sin preferencia</b>") + `<br><span class="chica">${r[4] ? "Cupo de Paraguay: " + esc(r[4]) + " (condiciones arriba)" : esc(trad(r[5]))}</span>`]};
</script>""",
        ejemplo="Por ejemplo: salvaguardia, certificado de origen, zonas francas, industrias nacientes",
        grupos=["Acuerdo", "Ley paraguaya", "Listas de preferencias", "Régimen de origen", "Otros anexos"],
        descargas=[("Anexo I: lo que cada país del MERCOSUR otorga a la SACU (1.052 productos)", "tablas/anexo_i_mercosur_otorga_a_sacu"),
                   ("Anexo I pasado a la NCM 2019, en español (1.100 códigos)", "tablas/anexo_i_mercosur_otorga_a_sacu_ncm_2019"),
                   ("Anexo II: lo que la SACU otorga al MERCOSUR y a Paraguay (1.064 productos)", "tablas/anexo_ii_sacu_otorga_al_mercosur"),
                   ("Requisitos específicos de origen (Apéndice II del Anexo III, 266 filas)", "tablas/requisitos_origen")],
        nota_docs="Cada documento tiene el enlace a su fuente y dice cómo se comprobó. Ante cualquier duda, vale el original.",
        nota_pdf='El PDF de la ley no se publica aquí: está en la <a href="https://www.bacn.gov.py/leyes-paraguayas/3858/">Biblioteca y Archivo Central del Congreso (BACN)</a>.',
        fuente_pie="Ley N° 4.560/2012, Biblioteca y Archivo Central del Congreso de la Nación (BACN); proyecto de ley en el Congreso de Paraguay (SILpy); Ley 18.818 de Uruguay (IMPO); aduana de Sudáfrica (SARS): Acuerdo en inglés y arancel; listas de Brasil y de la Comisión de Comercio del MERCOSUR; fecha de vigencia: Ministerio de Relaciones Exteriores (tratado N° 1118) y Cancillería argentina",
        como="<p>La fecha de entrada en vigor (01/04/2016) es la del Sistema de Tratados del <b>Ministerio de Relaciones Exteriores</b> (tratado N° 1118, «vigente»); coincide con la Cancillería argentina y con el Decreto 8.703/2016 de Brasil.</p>"
             "<p>El Acuerdo y la <b>Ley N° 4.560/2012</b> se tomaron del texto de la página de la BACN. Los anexos de la ley están escaneados. Por eso se tomaron de dos textos digitales del mismo documento: "
             "el <a href=\"https://silpy.congreso.gov.py/web/descarga/expediente-2316\">proyecto de ley</a> que recibió el Congreso de Paraguay y la "
             "<a href=\"https://www.impo.com.uy/diariooficial/2012/03/12/separata.pdf\">publicación oficial de Uruguay</a> (Ley 18.818). Se compararon palabra por palabra entre sí y con la lectura de la ley; donde había una diferencia, se siguió la ley.</p>"
             "<p>Las <b>listas de preferencias</b> (Anexos I y II) y el cuadro de requisitos de origen salen de la publicación de Uruguay, leída con un programa. Las listas están en inglés en el texto oficial, que es el idioma que prevalece. Los códigos y las preferencias se compararon con el texto en inglés que publica la aduana de Sudáfrica (<a href=\"https://www.sars.gov.za/legal-lprim-ce-sch10p7annexi-schedule-no-10-part-7-annex-i/\">Anexo I</a> y <a href=\"https://www.sars.gov.za/legal-lprim-ce-sch10p7annexii-schedule-no-10-part-7-annex-ii/\">Anexo II</a>) y con las listas que publica "
             "<a href=\"https://www.gov.br/siscomex/pt-br/acordos-comerciais/mercosul-sacu\">Brasil</a>. La columna de Paraguay del Anexo I se comparó además con la "
             "<a href=\"https://documentos.mercosur.int/simfiles/docreunionanexos/74354_CCM_2019_ACTA05_ANE13_PT_Acordo_Mercosul-SACU_Lista_em_NCM_SH2017_d.xlsx\">lista de la Comisión de Comercio del MERCOSUR</a> de 2019, de donde sale también la descripción en español. El buscador usa esa lista para lo que da Paraguay. "
             "Donde la publicación de Uruguay tiene un dato distinto (tres códigos y tres preferencias), se siguió el texto en inglés, que coincide con las otras listas. Otros dos códigos salieron con un dígito de más (291559039 y 842890030): aquí están como 2915.90.39 y 8428.90.30, igual que en las otras listas. "
             "Las descripciones en inglés van como las imprimió Uruguay, con sus erratas (por ejemplo, «yam» por «yarn», hilado). "
             "En el cuadro de requisitos de origen, cada fila se comparó con la ley de Paraguay: donde la publicación de Uruguay dice otra cosa, se siguió la ley. "
             "Las diferencias están en la columna <code>OBSERVACION</code> de cada tabla. <code>NOTA_ANEXO_EN</code> trae las notas de la lista, que a veces limitan la preferencia a una parte del código.</p>"
             "<p>La partida y la subpartida en español (columna <code>RUBRO_ES</code>) salen de la NALADISA 2007 para los Anexos I y II y de la NALADISA 2017 para la lista de 2019. Están para ubicar el producto y no son parte de la lista.</p>"),
    dict(
        carpeta="taiwan", sigla="Ley N° 5.932/2017", nombre="Paraguay–Taiwán", socio="Taiwán",
        titulo="Acuerdo de Cooperación Económica Paraguay–Taiwán: textos y listas",
        descripcion="El Acuerdo de Cooperación Económica entre Paraguay y la República de China (Taiwán), las ocho Decisiones de su Comité Conjunto "
                    "y una tabla con todos los productos y su arancel.",
        h1="El acuerdo de Paraguay con <em>Taiwán</em>, completo y en un solo lugar",
        lead="El Acuerdo de Cooperación Económica, sus listas de productos, las reglas de origen y las ocho Decisiones de su Comité Conjunto. "
             "Es un acuerdo bilateral de Paraguay, fuera de la ALADI y del MERCOSUR.",
        kpis=[("120", "códigos con rebaja en Taiwán para productos de Paraguay: 54 del Acuerdo y 66 que sumaron las Decisiones"),
              ("60.000 t", "de azúcar de Paraguay por año entran a Taiwán sin arancel"),
              ("14", "códigos con arancel fijado por Paraguay para productos de Taiwán, entre 0% y 17%")],
        linea=[("12/07/2017", "Firma del Acuerdo en Taipéi.", False),
               ("23/10/2017", "Se promulga la Ley N° 5.932, que aprueba el Acuerdo.", True),
               ("28/02/2018", "Entra en vigor el Acuerdo: Taiwán elimina el arancel de 38 productos y empieza a bajar el de otros 16 en 5 o 6 etapas anuales.", True),
               ("12/06/2018", "Decisiones N° 1 y 2 del Comité Conjunto: reglas de procedimiento y puntos de contacto.", False),
               ("05/09/2019", "Rigen las Decisiones N° 3 (azúcar) y N° 4 (30 productos más en Taiwán) y la N° 6 (13 productos con arancel fijado por Paraguay), según el MIC, y la N° 5 (fideos de arroz), según una nota de prensa que cita a la oficina de comercio de Taiwán.", False),
               ("15/01/2022", "Rige la Decisión N° 7: arancel cero en Taiwán para 11 productos, entre ellos carne de cerdo y extractos de yerba mate.", False),
               ("05/07/2025", "Rige la Decisión N° 8: 19 productos más en Taiwán, entre ellos miel, harina de trigo, alcohol etílico y prendas.", False)],
        disposiciones=[
            ("0%", "arancel de Taiwán para casi toda su lista", "Las excepciones son la miel natural, que baja a 30%, 25% y 20% (según el arancel de Taiwán, paga 20% desde el 01/01/2026), y las galletas de arroz, con 10%. El azúcar tiene arancel cero hasta completar el cupo.", "Anexo I y Decisiones N° 3, 4, 7 y 8"),
            ("NMF", "arancel de Paraguay en la lista original", "Para los 19 productos de su lista, Paraguay mantiene el arancel que aplica a todos los miembros de la OMC. Los beneficios se dan en el marco de su Lista de Excepciones del MERCOSUR, mientras siga vigente.", "Acuerdo, Artículo 6 y nota al pie 1"),
            ("14", "productos con arancel fijado por Paraguay", "Las Decisiones suman los fideos de arroz, con 2%, y 13 productos industriales de Taiwán: bolsos, tejidos, acero, motores, monitores, relojes y lámparas, entre otros.", "Decisiones N° 5 y 6"),
            ("Origen", "enteramente paraguayo", "La carne, la leche en polvo, la miel, la yerba mate de la Decisión N° 4 y el sésamo tienen la rebaja solo si son enteramente obtenidos en Paraguay.", "Anexo I, Nota 1; Anexo II, Artículo 3(a); Decisiones N° 4, 7 y 8"),
            ("50%", "como máximo, de materiales de otros países", "Los demás productos son originarios si los materiales de otros países no pasan del 50% del valor FOB, o si son de una partida distinta de la del producto. El certificado de origen vale 12 meses y no hace falta para envíos de hasta USD 5.000.", "Anexo II, Artículos 6 y 11"),
            ("Pollo", "rebaja a negociar", "Cuando Paraguay cumpla los requisitos sanitarios de Taiwán para la carne y las menudencias de pollo, las Partes negociarán qué productos tendrán rebaja y en qué etapas. Está en las versiones en inglés y en chino, no en la Ley ni en la copia firmada en español. En caso de diferencia prevalece el inglés.", "Anexo I, Nota 4 de la versión en inglés"),
            ("Cada año", "se revisan las listas", "El Comité Conjunto debe actualizar el Anexo I a los 6 meses de la entrada en vigor y, después, como máximo cada 12 meses.", "Acuerdo, Artículos 6 y 23")],
        productos=BUSCA.format(texto="Todos los productos del Acuerdo y de sus Decisiones, con el arancel que fija el texto. Los códigos son los de cada país: Taiwán (su arancel de 2017 y, en la Decisión N° 8, el de 2022) y Paraguay. Los 19 productos de la lista de Paraguay se encuentran también por la NCM de 2025 que da el MIC.",
                               ej="0201, yerba mate, miel, 3402.42.00"),
        script="""<script>
window.PRODUCTOS = {archivo: "preferencias.json", columnas: ["Código", "Producto", "Quién cobra el arancel", "Arancel", "De dónde sale"],
  fila: r => [r[0], esc(r[1]), r[2] ? "Paraguay" : "Taiwán", esc(r[3]), esc(r[4])],
  codigos: r => [r[0], ...r[5]]};
</script>""",
        ejemplo="Por ejemplo: certificado de origen, carne, cooperación, Comité Conjunto",
        nota_busca="Busca en el Acuerdo, sus anexos y las ocho Decisiones.",
        grupos=["Acuerdo", "Ley paraguaya", "Anexo I: listas de productos", "Reglas de origen", "Decisiones del Comité Conjunto"],
        descargas=[("Todos los productos del Acuerdo y de las Decisiones (154 líneas), con el arancel del texto, la regla de origen, la vigencia y, según el MIC, la NCM y el arancel de 2025", "tablas/productos_del_acuerdo")],
        nota_docs="La Ley y las Decisiones están escaneadas. Cada texto se comparó con dos lecturas con OCR y las dudas se resolvieron con la imagen de la página. Ante cualquier duda, vale el original.",
        nota_pdf='Los PDF no se publican aquí. La Ley está en el <a href="https://www.mic.gov.py/acuerdo-taiwan-py/">Ministerio de Industria y Comercio (MIC)</a> y en la <a href="https://www.bacn.gov.py/leyes-paraguayas/9829/">Biblioteca y Archivo Central del Congreso (BACN)</a>; '
                 'las Decisiones, en el <a href="https://fta.trade.gov.tw/fta_paraguay.aspx">Ministerio de Asuntos Económicos de Taiwán</a>.',
        fuente_pie="Ley N° 5.932/2017 (MIC y BACN); Decisiones N° 1 a 8 (Ministerio de Asuntos Económicos de Taiwán); fechas de vigencia y arancel de 2025: MIC",
        como="<p>El Acuerdo y sus anexos salen de la <b>Ley N° 5.932/2017</b>. Se partió del texto de la BACN y se comparó con la <a href=\"https://www.mic.gov.py/wp-content/uploads/2024/08/2017_Ley_5932_Acuerdo-Cooperacion-Economica-Taiwan.pdf\">Ley escaneada</a> que publica el MIC, "
             "de donde se agregaron las letras de los incisos y las dos notas al pie que le faltaban.</p>"
             "<p>Las <b>Decisiones N° 1 a 8</b> salen de las copias firmadas en chino, inglés y español que publica Taiwán (aquí, solo la parte en español). Los códigos y aranceles se compararon entre los tres idiomas. "
             "En ese sitio no encontré una Decisión N° 9 hasta diciembre de 2026.</p>"
             "<p>Las <b>fechas de vigencia</b> son las de las listas del MIC para <a href=\"https://www.mic.gov.py/lista-de-productos-de-la-republica-de-china-taiwan/\">Taiwán</a> y para "
             "<a href=\"https://www.mic.gov.py/lista-de-productos-de-la-republica-de-py/\">Paraguay</a>, que también dan el arancel de 2025. Para la Decisión N° 5 (fideos de arroz), el MIC dice que está vigente, sin fecha. La fecha sale de una nota de la agencia de noticias CNA, <a href=\"https://www.eyeontaiwan.com/preferential-tariffs-between-taiwan-paraguay-to-take-effect\">reproducida acá</a>: cita a la oficina de comercio de Taiwán (BOFT) y dice que las rebajas de los 14 rubros de Taiwán, fideos de arroz incluidos, empezaron el 05/09/2019. "
             "Donde la lista del MIC no coincide con el texto firmado, la tabla lo dice en la columna <code>OBSERVACION</code>.</p>"
             "<p>La <b>entrada en vigor</b> (28/02/2018) figura en las listas del MIC y en la <a href=\"https://fta.trade.gov.tw/fta_paraguay.aspx\">oficina de comercio de Taiwán</a>. El <a href=\"https://www.mic.gov.py/acuerdo-taiwan-py/\">resumen del MIC</a> dice «Vigente desde 2017».</p>"
             "<p>Para la <b>miel</b>, la Decisión N° 8 fija tres años sin decir en qué fecha cambia cada uno. El <a href=\"https://www.president.gov.tw/File/Doc/662565f2-0a80-4323-b68f-f5329713dbfa\">arancel de Taiwán</a> publicado el 04/06/2025 pone 30% desde que entró en vigor la Decisión, 25% desde el 01/01/2025 y 20% desde el 01/01/2026. La lista del MIC da 30% para 2025.</p>"
             "<p>El Acuerdo dice que, si las versiones no coinciden, prevalece la <a href=\"https://fta.trade.gov.tw/documents/paraguay-se2-2-f1.pdf\">versión en inglés</a>. Por eso la tabla agrega la descripción en inglés de 17 productos de madera y calzado del Anexo I en los que el español dice otra cosa.</p>"),
    dict(
        carpeta="egipto", sigla="Ley N° 5.563/2016", nombre="MERCOSUR–Egipto", socio="Egipto",
        uso=uso.seccion("EG", "Egipto", 2017, texto_extra=" El Tratado rige desde el 1/9/2017; antes no había preferencias con Egipto."),
        titulo="Tratado de Libre Comercio MERCOSUR–Egipto: texto completo y listas",
        descripcion="El Tratado de Libre Comercio entre el MERCOSUR y Egipto en español, tal como lo aprobó Paraguay por la Ley N° 5.563/2016, "
                    "con las listas de desgravación de ambas partes y la categoría que corresponde a Paraguay en cada producto.",
        h1="El tratado del MERCOSUR con <em>Egipto</em>, completo y en un solo lugar",
        lead="El texto en español del Tratado de Libre Comercio que aprobó Paraguay por la Ley N° 5.563/2016, con todos sus anexos, "
             "y las listas de productos de ambas partes, con la categoría que rige para Paraguay en cada uno.",
        kpis=[("02/08/2010", "firmado en San Juan (Argentina)"), ("01/09/2017", "entra en vigor para los cuatro Estados Partes del MERCOSUR"),
              ("51", "líneas en las que Egipto fija una categoría o un cupo propio para Paraguay (yerba mate, jugos, despojos y sebo bovinos, pollo, entre otras)"),
              kpi_uso("EG", "Egipto")],
        linea=[("07/07/2004", "Acuerdo Marco entre el MERCOSUR y Egipto, antecedente del Tratado.", False),
               ("02/08/2010", "Firma del Tratado en San Juan (Argentina); la Decisión CMC N° 26/10 aprueba su suscripción.", False),
               ("26/05/2016", "Se promulga la Ley N° 5.563, con la que Paraguay aprueba el Tratado (sancionada por el Congreso en diciembre de 2015).", True),
               ("03/06/2016", "La Gaceta Oficial N° 106 publica la Ley N° 5.563.", False),
               ("01/09/2017", "Entra en vigor: los productos de categoría A quedan libres y empiezan a bajar los de B, C y D.", False),
               ("01/09/2020", "Categoría B al 100% (4.ª etapa).", False),
               ("01/09/2024", "Categoría C al 100% (8.ª etapa).", False),
               ("01/09/2026", "Categoría D al 100% (10.ª etapa). La rebaja de la categoría E depende de lo que determine el Comité Conjunto.", False)],
        disposiciones=[
            ("A a E", "cinco categorías de desgravación", "A: libre al entrar en vigor; B, C y D: en 4, 8 y 10 etapas anuales iguales; E: lo que decida el Comité Conjunto.", "Capítulo I, Artículo 11"),
            ("55%", "regla de origen más flexible para Paraguay", "Si el producto no cambia de partida, los materiales no originarios pueden llegar al 55% del precio ex-fábrica en Paraguay (45% para los demás). No se aplica a los productos del Anexo II.4: cada uno sigue su propio requisito, que prevalece.", "Capítulo II, Artículo 5, inciso 1 a) ii) e inciso 1 b)"),
            ("500 t", "cupo de pollo entero para Paraguay", "La lista de Egipto pone un cupo de 500 toneladas para Paraguay en cada una de las dos líneas de pollo entero, fresco y congelado, y no aclara si es uno solo para las dos. La copia en español dice «con una reducción de 30% del arancel NMF» (el arancel general); la versión en inglés, «with a 30% of the MFN tariff rate». Según el Tratado, en caso de divergencia prevalece el inglés.", "Anexo I.2, subpartidas 0207.11 y 0207.12; Capítulo V, cláusula final"),
            ("Depósito", "Paraguay guarda el Tratado", "El Gobierno de Paraguay es el depositario: recibe las ratificaciones y comunica la entrada en vigor y los retiros.", "Capítulo V, Artículo 6")],
        productos=BUSCA.format(texto="La categoría dice en cuántas etapas se eliminó el arancel. La última, la D, terminó el 1/9/2026: hoy A, B, C y D están libres de arancel. La E depende de lo que decida el Comité Conjunto. "
                               "Lo que da Egipto usa el Sistema Armonizado de 2007; lo que da Paraguay, la NCM 2019, según la última consolidación que encontré.", ej="0903, yerba, soja, 1502"),
        script=CATEGORIAS % ("Lo que decida el Comité Conjunto", "Egipto", "Egipto"),
        ejemplo="Por ejemplo: certificado de origen, salvaguardia, Comité Conjunto, árbitros",
        grupos=["Ley paraguaya", "Tratado", "Anexos", "Listas de desgravación"],
        descargas=[("Anexo I.1: lo que el MERCOSUR otorga a Egipto (9.810 líneas, NCM de octubre de 2009)", "tablas/anexo_1_1_mercosur_otorga_a_egipto"),
                   ("Anexo I.1 pasado a la NCM 2019 por la CCM (10.427 líneas)", "tablas/anexo_1_1_mercosur_otorga_a_egipto_ncm_2019"),
                   ("Anexo I.2: lo que Egipto otorga al MERCOSUR", "tablas/anexo_1_2_egipto_otorga_al_mercosur"),
                   ("Anexo II.4: requisitos específicos de origen (1.133 códigos y los capítulos 28 y 29 completos)", "tablas/anexo_2_4_requisitos_especificos_de_origen")],
        nota_docs="Los originales en español están escaneados y se leyeron con OCR, con doble control. Cada documento dice cómo se comprobó y lleva su enlace al original. Ante cualquier duda, vale el original.",
        nota_pdf="Los PDF originales no se publican aquí: están en el sistema del Congreso (SILpy), <a href=\"https://silpy.congreso.gov.py/web/expediente/104078\">expediente S-151155</a>. La Ley N° 5.563 sancionada, con todos los anexos, está allí en cuatro partes: <a href=\"https://silpy.congreso.gov.py/web/descarga/resolucion-387930\">1</a>, <a href=\"https://silpy.congreso.gov.py/web/descarga/resolucion-387931\">2</a>, <a href=\"https://silpy.congreso.gov.py/web/descarga/resolucion-387932\">3</a> y <a href=\"https://silpy.congreso.gov.py/web/descarga/resolucion-387933\">4</a>.",
        fuente_pie="Congreso de Paraguay (SILpy), expediente S-151155 y Ley N° 5.563/2016; Gaceta Oficial N° 106 del 3/6/2016; Decisión CMC N° 26/10 y Acta CCM N° 03/2020 (MERCOSUR); fecha de vigencia: SICE (OEA)",
        como="<p>El texto sale de la copia en español del Tratado que el Poder Ejecutivo mandó al <b>Congreso</b> con el proyecto de ley: 723 páginas escaneadas, con todos los anexos. "
             "Se leyó con OCR tres veces y se compararon las lecturas palabra por palabra; los capítulos se compararon además con la <b>Ley N° 5.563/2016</b> de la Gaceta Oficial. "
             "En el Anexo II.4, los 1.135 requisitos coinciden uno por uno con el texto oficial en inglés. El Tratado no tiene Anexo III.</p>"
             "<p>Las <b>listas</b> (Anexos I.1 y I.2) salen de los anexos oficiales en inglés de la <b>Decisión CMC N° 26/10</b>, porque el Tratado dice que, en caso de divergencia, prevalece el inglés. "
             "Las categorías se comprobaron con la copia en español y con la planilla que publica Brasil. En 12 líneas del Anexo I.2 la versión en inglés no trae categoría para Paraguay y la española sí: "
             "se tomó de la española, y el buscador y la columna <code>NOTA</code> lo dicen. "
             "En el código 2815.12.00 del Anexo I.1, la columna de Brasil dice 4 en el anexo que se usó y D en las otras copias; la de Paraguay es D en todas.</p>"
             "<p>Las <b>descripciones en español</b> de las listas salen de la misma copia escaneada. Se leyeron con OCR dos veces y se compararon con la NCM de octubre de 2009, que es la que usa el Anexo I.1; las que no coincidían se miraron en la imagen. "
             "La copia trae celdas cortadas, vacías o con texto de otro producto: se dejó lo que dice y la columna <code>NOTA</code> agrega el texto de la nomenclatura. "
             "Le faltan además 141 líneas del Anexo I.1 (de 3808.50.21 a 3824.50.00), que tampoco están en la ley sancionada: sus códigos y categorías salen de la versión en inglés y su descripción, de la NCM de octubre de 2009.</p>"
             "<p>La <b>Comisión de Comercio del MERCOSUR</b> pasó el Anexo I.1 a la NCM 2019. El buscador muestra la categoría de esa lista. En 168 códigos no es la única que sale del Tratado: "
             "en dos es otra (0307.52.00: B en el Tratado, C en esa lista; 8443.31.12: A en el Tratado, D en esa lista) y los demás reúnen productos que en el Anexo I.1 tenían distintas categorías, como 0208.40.00. "
             "En todos ellos, el buscador y la columna <code>NOTA</code> muestran las dos cosas. La planilla repite 156 filas iguales: el buscador las muestra una sola vez.</p>"
             "<p>La columna <code>CATEGORIA_PARAGUAY</code> toma, en este orden, el trato especial y diferenciado para Paraguay, la columna propia de Paraguay y la categoría común del MERCOSUR. "
             "Las fechas de la línea de tiempo para B, C y D se calcularon con el Artículo 11 a partir de la entrada en vigor.</p>"),
    dict(
        carpeta="israel", sigla="Ley N° 3.857", nombre="MERCOSUR–Israel", socio="Israel",
        uso=uso.seccion("IL", "Israel", 2011, texto_extra=" El Tratado rige para Paraguay desde el 24/3/2010; la serie empieza en 2011."),
        titulo="Tratado de Libre Comercio MERCOSUR–Israel: texto completo y listas",
        descripcion="El Tratado de Libre Comercio entre el MERCOSUR e Israel en español, tal como lo aprobó Paraguay por la Ley N° 3.857, "
                    "con las listas de concesiones de ambas partes y los cupos y condiciones propios de Paraguay.",
        h1="El tratado del MERCOSUR con <em>Israel</em>, completo y en un solo lugar",
        lead="El texto del Tratado de Libre Comercio y sus anexos, tomado de la Ley N° 3.857 de Paraguay, y las listas de concesiones "
             "con los cupos y condiciones que Israel da solo a Paraguay. Lo que otorga el MERCOSUR está también en español y con códigos de 2019.",
        kpis=[("18/12/2007", "firmado en Montevideo"), ("24/03/2010", "entra en vigor entre Paraguay e Israel"),
              ("20", "líneas en las que Israel da a Paraguay un cupo o una condición propia (carne bovina kosher, aceites, tortas de soja y girasol, miel, entre otras)"),
              kpi_uso("IL", "Israel")],
        linea=[("18/12/2007", "Firma del Tratado en Montevideo.", False),
               ("16/06/2009", "El Senado paraguayo aprueba el proyecto de ley.", True),
               ("15/09/2009", "La Cámara de Diputados lo sanciona (Ley N° 3.857).", True),
               ("23/12/2009", "Entra en vigor entre Uruguay e Israel.", False),
               ("05/01/2010", "Se promulga la Ley N° 3.857 (publicada en la Gaceta Oficial N° 5 del 08/01/2010).", True),
               ("24/03/2010", "Entra en vigor entre Paraguay e Israel.", True),
               ("03/04/2010", "Entra en vigor entre Brasil e Israel, según el SICE. El sitio Siscomex de Brasil da otra fecha: 28/04/2010.", False),
               ("09/09/2011", "Entra en vigor entre Argentina e Israel.", False)],
        disposiciones=[
            ("60%", "regla de origen más flexible para Paraguay", "Si el producto no cambia de partida, los materiales no originarios pueden llegar al 60% del precio ex-fábrica en Paraguay (50% para los demás).", "Capítulo IV, Artículo 5, párrafo 1 b)"),
            ("10%", "tolerancia en el cambio de partida", "Solo en el comercio de Paraguay y de Uruguay con Israel se admite hasta 10% de materiales que no cambian de partida (no en textiles, capítulos 50 a 63).", "Capítulo IV, Artículo 5, párrafos 2 y 3"),
            ("600 t", "cupo de carne bovina para Paraguay", "Israel da a Paraguay un cupo de 600 toneladas libres de arancel en carne bovina fresca o refrigerada, con requisitos kosher.", "Anexo II del Capítulo III, líneas 02011090, 02012090 y 02013090"),
            ("Depósito", "Paraguay guarda el Tratado", "El Gobierno de Paraguay es el depositario: recibe las ratificaciones y comunica la entrada en vigor y los retiros.", "Capítulo XIII, Artículo 6")],
        productos=BUSCA.format(texto="La categoría dice en cuántas etapas se eliminó el arancel. Entre Paraguay e Israel la última, la D, terminó el 1/1/2019: hoy A, B, C y D están libres de arancel. La E tiene una condición propia. "
                               "Lo que da Paraguay usa la NCM 2019, en español. Lo que da Israel sigue la nomenclatura de 2002: se muestra la partida y la subpartida en español y, al final, la descripción original en inglés.", ej="0201, 1507, 2304, miel, carne"),
        script=CATEGORIAS % ("Condición propia", "Israel", "Israel"),
        ejemplo="Por ejemplo: certificado de origen, kosher, salvaguardia, asistencia aduanera",
        grupos=["Ley paraguaya", "Tratado", "Anexos del Tratado", "Listas de concesiones"],
        descargas=[("Condiciones y cupos que Israel da a Paraguay (20 líneas)", "tablas/israel_condiciones_para_paraguay"),
                   ("Anexo I pasado a la NCM 2019, en español (10.270 líneas)", "tablas/anexo_I_concesiones_del_mercosur_ncm_2019"),
                   ("Anexo I: lista de concesiones del MERCOSUR (9.424 líneas, en inglés)", "tablas/anexo_I_concesiones_del_mercosur"),
                   ("Anexo II: lista de concesiones de Israel (8.000 líneas, en inglés)", "tablas/anexo_II_concesiones_de_israel")],
        nota_docs="El texto se tomó de una copia en Word de la Ley N° 3.857, sin OCR, y se comparó con la Gaceta Oficial y con la copia en español que publica Uruguay. Ante cualquier duda, vale el original.",
        nota_pdf='Las listas de concesiones también están en el <a href="https://sice.oas.org/Trade/MER_ISR/Index_s.asp">SICE (OEA)</a>. En el sitio de Uruguay, el <a href="https://www.gub.uy/ministerio-economia-finanzas/sites/ministerio-economia-finanzas/files/2022-06/11.a-%20Anexo%20I%20-%20C%C3%B3digo%20de%20conducta%20para%20los%20%C3%A1rbitros%20del%20tribunal%20arbitral.pdf">código de conducta</a> y las '
                 '<a href="https://www.gub.uy/ministerio-economia-finanzas/sites/ministerio-economia-finanzas/files/2022-06/11.b-%20Anexo%20II%20-%20Normas%20de%20procedimiento%20para%20el%20tribunal%20arbitral.pdf">normas de procedimiento</a> de los árbitros (Capítulo XI) están en archivos aparte. '
                 'No encontré la Ley N° 3.857 en la Biblioteca y Archivo Central del Congreso (BACN).',
        fuente_pie="Ley N° 3.857 (Gaceta Oficial N° 5 del 08/01/2010); listas de concesiones y fechas de vigencia: SICE (OEA)",
        como="<p>Se usó una copia en Word de la <b>Ley N° 3.857</b>, con la que Paraguay aprobó el Tratado: el texto en español de los 13 capítulos y sus anexos, "
             "pasado a texto con LibreOffice y separado por capítulos. El formulario del certificado de origen y una nota al pie del Capítulo IV faltaban en esa copia y se tomaron de la Gaceta Oficial.</p>"
             "<p><b>Control:</b> todo el texto se comparó palabra por palabra con la <a href=\"https://www.gacetaoficial.gov.py/index/detalle_publicacion/12809\">Gaceta Oficial N° 5 del 08/01/2010</a>, escaneada y leída dos veces con OCR; "
             "los 13 capítulos y el Anexo I, también con la copia en español que publica el "
             "<a href=\"https://www.gub.uy/ministerio-economia-finanzas/politicas-y-gestion/mercosur-israel\">Ministerio de Economía y Finanzas de Uruguay</a>, que difiere en detalles de forma: erratas, números escritos también en letras y el bloque de firmas.</p>"
             "<p>Las listas de concesiones (Anexos I y II del Capítulo III) no están en la ley. Se usó la versión en inglés, porque el Tratado dice que, en caso de divergencia, prevalece. "
             "Los 17.424 códigos y sus categorías son iguales en las copias que publican Uruguay y <a href=\"https://www.gov.br/siscomex/pt-br/acordos-comerciais/mercosul-israel\">Brasil</a>. "
             "Brasil publica además las dos listas <a href=\"https://www.gov.br/siscomex/pt-br/arquivos-e-imagens/2021/07/AcordodeLivreComercioMercosulIsrael.pdf\">en portugués</a>: las categorías coinciden, salvo la del caviar (1604.30.00) en la lista de Israel, que en inglés es E y en portugués C. "
             "Esa copia en portugués tiene dos erratas de código: en la página 275 quedó en blanco el de 4416.00.00 y en la 358 el de 7615.19.91 figura como 7616.10.20. Esas dos filas se compararon por la descripción. "
             "La categoría y las condiciones de Paraguay en español son una lectura de esta página; vale el texto en inglés de las columnas originales. "
             "La partida y la subpartida en español salen de la NCM de julio de 2004 y, en las que esa copia no trae completas, de la NALADISA 2002: las dos siguen la misma nomenclatura de 2002. Están para ubicar el producto y no son parte de la lista.</p>"
             "<p>Lo que otorga el MERCOSUR se muestra en el buscador con la <a href=\"https://www.gov.br/siscomex/pt-br/acordos-comerciais/mercosul-israel\">planilla que publica Brasil</a>, pasada a la NCM 2019 y en español. "
             "De sus 10.270 códigos, 7.806 son iguales a los del Anexo I. Delante de cada descripción se agregó la partida y la subpartida de la NCM 2019. "
             "La planilla no trae las excepciones de Paraguay y en algunos códigos pone la categoría de la Argentina: la de Paraguay se tomó del Anexo I, y si el código cambió, por la correlación entre la NCM de 2004 y la de 2019. "
             "En 13 códigos sigue sin indicar, porque sus códigos de origen tienen categorías distintas o una parte no está incluida.</p>"
             "<p>Hay 365 códigos sin preferencia, porque la planilla dice que no están incluidos en la lista del MERCOSUR. En 19 de ellos, una parte del código viene de códigos que el Anexo I sí incluye: el buscador muestra los dos datos.</p>"
             "<p>Las fechas de entrada en vigor de cada país son las del SICE. Para Brasil, <a href=\"https://www.gov.br/siscomex/pt-br/acordos-comerciais/mercosul-israel\">Siscomex</a> indica el 28/04/2010 y cita el Decreto N° 7.159, del 27/04/2010.</p>"),
    dict(
        carpeta="palestina", sigla="Firmado en 2011", nombre="MERCOSUR–Palestina", socio="Palestina",
        titulo_linea="De la firma a la entrada en vigor",
        titulo="Tratado de Libre Comercio MERCOSUR–Palestina: texto completo en español y listas",
        descripcion="El Tratado de Libre Comercio entre el MERCOSUR y Palestina, firmado en 2011, en español, con las listas de concesiones de ambas partes "
                    "y los cupos y condiciones previstos solo para Paraguay.",
        h1="El tratado del MERCOSUR con <em>Palestina</em>, completo y en un solo lugar",
        lead="El texto del Tratado de Libre Comercio, en la traducción al español que publica Uruguay, y las listas de concesiones de ambas partes. "
             "Rige entre Brasil y Palestina. Para Paraguay todavía no: no encontré una ley que lo apruebe (búsqueda del 30/12/2026 en el sistema del Congreso).",
        kpis=[("20/12/2011", "firmado en Montevideo"), ("Pendiente", "la entrada en vigor para Paraguay"),
              ("20", "líneas en las que Palestina prevé para Paraguay un cupo o una condición propia (carne bovina, aceites, tortas de soja y girasol, miel, entre otras)")],
        linea=[("16/12/2010", "Firma en Foz de Iguazú del Acuerdo Marco de Comercio y Cooperación Económica, antecedente del Tratado.", False),
               ("20/12/2011", "Firma del Tratado en Montevideo.", False),
               ("06/12/2017", "El Congreso paraguayo sanciona la ley que aprueba el Acuerdo Marco de 2010.", True),
               ("05/01/2018", "Se promulga la Ley N° 6.021 (publicada el 16/01/2018), que aprueba el Acuerdo Marco, no el Tratado de Libre Comercio.", True),
               ("30/04/2024", "Palestina deposita su ratificación en Paraguay, el depositario, según la Cancillería de Brasil.", False),
               ("03/07/2024", "Brasil deposita su ratificación en Paraguay, según la Cancillería de Brasil.", False),
               ("09/08/2024", "Entra en vigor entre Brasil y Palestina.", False),
               ("11/04/2025", "Brasil lo incorpora a sus normas (Decreto N° 12.432).", False)],
        disposiciones=[
            ("País por país", "cómo entra en vigor", "Rige entre dos países 30 días después de que el depositario informe que recibió sus ratificaciones, si una es la de Palestina. Para los demás, 30 días después de avisar que recibió la suya.", "Capítulo XIII, Artículo 5"),
            ("Depósito", "Paraguay guarda el Tratado", "El Gobierno de Paraguay es el depositario: recibe las ratificaciones y comunica la entrada en vigor y los retiros.", "Capítulo XIII, Artículo 6"),
            ("60%", "regla de origen más flexible para Paraguay", "Si el producto no cambia de partida, los materiales no originarios pueden llegar al 60% del precio ex-fábrica en Paraguay (50% para los demás).", "Capítulo IV, Artículo 5, párrafo 1 b)"),
            ("10%", "tolerancia en el cambio de partida", "Solo en el comercio de Paraguay y de Uruguay con Palestina se admite hasta 10% de materiales que no cambian de partida (no en textiles, capítulos 50 a 63).", "Capítulo IV, Artículo 5, párrafos 2 y 3"),
            ("Sin litoral", "cómo se valoran los materiales importados", "Para los países sin costa, como Paraguay, el valor CIF de los materiales de otros países se toma en el primer puerto marítimo o fluvial de otra Parte Signataria por el que entraron.", "Capítulo IV, Artículo 1"),
            ("600 t", "cupo de carne bovina para Paraguay", "Palestina prevé para Paraguay un cupo de 600 toneladas libres de arancel en carne bovina. La lista le pone requisitos kosher.", "Anexo II del Capítulo III, líneas 02011090, 02012090 y 02013090"),
            ("Inglés", "el texto que prevalece", "El Tratado se firmó en inglés. Si hay dudas con las traducciones al árabe, español o portugués, prevalece el inglés.", "Capítulo XIII, Artículo 9")],
        productos=BUSCA.format(texto="Lo que prevé el Tratado para cada producto cuando rija para Paraguay. La categoría dice en cuántas etapas se elimina el arancel: la primera, al entrar en vigor, y las demás, cada 1 de enero. La E tiene una condición propia. "
                               "Las listas siguen la nomenclatura de 2002 y están en inglés: se muestra la partida y la subpartida en español y, al final, la descripción original.", ej="0201, 1507, 2304, miel, soja"),
        script=(CATEGORIAS % ("Condición propia", "Palestina", "Palestina")).replace("Se eliminó", "Se elimina").replace('archivo: "preferencias.json",', 'archivo: "preferencias.json", digitos: {de: 1, a: 8, aviso: "Las listas de este tratado usan códigos de hasta 8 dígitos. Escribí los primeros 8 o menos."},'),
        ejemplo="Por ejemplo: certificado de origen, salvaguardia, ratificación, arbitraje",
        grupos=["Tratado", "Listas de concesiones"],
        descargas=[("Condiciones y cupos que Palestina prevé para Paraguay (20 líneas)", "tablas/palestina_condiciones_para_paraguay"),
                   ("Anexo I: lista de concesiones del MERCOSUR (9.424 líneas, en inglés)", "tablas/anexo_I_concesiones_del_mercosur"),
                   ("Anexo II: lista de concesiones de Palestina (8.000 líneas, en inglés)", "tablas/anexo_II_concesiones_de_palestina")],
        nota_docs="Los PDF son escaneados: el texto se leyó dos veces con OCR y las diferencias se resolvieron mirando la imagen. Las erratas del original se dejaron como están. Ante cualquier duda, vale el original.",
        nota_pdf='El texto en inglés y las planillas de las listas están en <a href="https://www.gov.br/siscomex/pt-br/acordos-comerciais/mercosul-palestina">Siscomex (Brasil)</a>.',
        fuente_pie="Ministerio de Economía y Finanzas de Uruguay (texto en español); Siscomex, Brasil (listas en inglés); fechas: Cancillería de Brasil y Decreto N° 12.432/2025; Ley N° 6.021: Congreso de Paraguay (SILpy)",
        como="<p>El texto es la traducción del inglés, hecha en Buenos Aires en febrero de 2012, que publica el "
             "<a href=\"https://www.gub.uy/ministerio-economia-finanzas/politicas-y-gestion/convenios/tlc-mercosur-palestina\">Ministerio de Economía y Finanzas de Uruguay</a>. "
             "Una nota de los traductores quedó dentro del texto: el Capítulo III dice «no se encuentra en la versión en portugués».</p>"
             "<p><b>Control:</b> las 112 páginas escaneadas se leyeron dos veces con OCR. Donde las lecturas no coincidían se miró la imagen, y la numeración, los plazos y los porcentajes se compararon, capítulo por capítulo, con el original en inglés que publica Brasil.</p>"
             "<p>Las <b>listas de concesiones</b> (Anexos I y II del Capítulo III) salen de las <a href=\"https://www.gov.br/siscomex/pt-br/acordos-comerciais/mercosul-palestina\">planillas en inglés de Siscomex</a>. "
             "En español están en el Ministerio de Relaciones Exteriores de Paraguay, escaneadas y con algunas celdas cortadas: Anexo I (<a href=\"https://www.mre.gov.py/tratados/tratados/1143?proc=4157&doc=2732\">parte 1</a> y <a href=\"https://www.mre.gov.py/tratados/tratados/1143?proc=4157&doc=2733\">parte 2</a>) y Anexo II (<a href=\"https://www.mre.gov.py/tratados/tratados/1143?proc=4157&doc=2734\">parte 1</a> y <a href=\"https://www.mre.gov.py/tratados/tratados/1143?proc=4157&doc=2735\">parte 2</a>). "
             "La categoría y las condiciones de Paraguay en español son una lectura de esta página; vale el texto en inglés de las columnas originales. "
             "La lista de Palestina es igual, código por código, a la de Israel en su tratado con el MERCOSUR. "
             "La partida y la subpartida en español (columna <code>RUBRO_ES</code>) salen de la NCM de julio de 2004 y, en las que esa copia no trae, de la NALADISA 2002: las dos siguen la misma nomenclatura de 2002. Están para ubicar el producto y no son parte de la lista.</p>"
             "<p><b>Vigencia:</b> las fechas de los depósitos son de la <a href=\"https://agenciagov.ebc.com.br/noticias/202407/entrada-em-vigor-entre-brasil-e-palestina-do-acordo-de-livre-comercio-mercosul-palestina\">Cancillería de Brasil</a>, "
             "y la de entrada en vigor, del <a href=\"https://www2.camara.leg.br/legin/fed/decret/2025/decreto-12432-11-abril-2025-797319-acordo-pe.pdf\">Decreto N° 12.432</a>. "
             "<a href=\"https://www.gov.br/siscomex/pt-br/acordos-comerciais/mercosul-palestina\">Siscomex</a> pone otra fecha, 11/04/2025, que es la del decreto, y lo da como pendiente en los demás socios del MERCOSUR.</p>"
             "<p><b>En Paraguay:</b> en el sistema del Congreso (SILpy), el único proyecto de ley sobre Palestina que encontré el 30/12/2026 es el del <a href=\"https://silpy.congreso.gov.py/web/expediente/4956\">Acuerdo Marco de 2010</a>, que terminó en la "
             "<a href=\"https://silpy.congreso.gov.py/web/descarga/ley-138934\">Ley N° 6.021</a>. No encontré allí el Tratado de Libre Comercio. No pude revisar la BACN. El depositario, el Ministerio de Relaciones Exteriores de Paraguay, tiene la <a href=\"https://www.mre.gov.py/tratados/tratados/1143\">ficha del Tratado</a>: sus fechas todavía no se compararon con las de esta página.</p>"),
    dict(
        carpeta="india", sigla="Ley N° 3.317/2007", nombre="MERCOSUR–India", socio="India", titulo_linea="Del Acuerdo Marco al Protocolo Adicional",
        uso=uso.seccion("IN", "India", 2011, texto_extra=" El Acuerdo rige desde el 1/6/2009; la serie empieza en 2011."),
        titulo="Acuerdo de Comercio Preferencial MERCOSUR–India: texto completo, anexos y listas",
        descripcion="El Acuerdo de Comercio Preferencial entre el MERCOSUR y la India en español, tal como lo aprobó Paraguay por la Ley N° 3.317/2007, con sus anexos y las listas de concesiones de ambas partes.",
        h1="El acuerdo del MERCOSUR con la <em>India</em>, completo y en un solo lugar",
        lead="El texto del Acuerdo de Comercio Preferencial, tomado de la Ley N° 3.317/2007 de Paraguay (Biblioteca y Archivo Central del Congreso). "
             "Y la preferencia de cada producto. Es un acuerdo de preferencias fijas sobre una lista limitada de productos, pensado como primer paso hacia el libre comercio.",
        kpis=[("450", "productos en los que India da una preferencia (336 con 20%, 93 con 10% y 21 con 100%)"),
              ("452", "productos en los que Paraguay da una preferencia a India (394 con 10%, 45 con 20% y 13 con 100%)"),
              ("25/01/2004", "firmado en Nueva Delhi"), ("20/09/2007", "promulgada la Ley N° 3.317, que lo aprueba en Paraguay"),
              ("01/06/2009", "entra en vigor"), kpi_uso("IN", "India")],
        linea=[("17/06/2003", "Firma en Asunción del Acuerdo Marco entre el MERCOSUR y la India, antecedente de este Acuerdo. Paraguay lo aprobó por la Ley N° 2.811/2005.", False),
               ("25/01/2004", "Firma del Acuerdo en Nueva Delhi.", False),
               ("19/03/2005", "Se firma el Acta con los Anexos I a V (listas de concesiones, reglas de origen, salvaguardias y solución de controversias).", False),
               ("13/09/2007", "El Congreso paraguayo sanciona la ley que lo aprueba.", True),
               ("20/09/2007", "Se promulga la Ley N° 3.317 (publicada el 03/10/2007).", True),
               ("01/06/2009", "Entra en vigor.", False),
               ("14/09/2026", "Firma del Primer Protocolo Adicional al Acuerdo con la India: los certificados de origen electrónicos valdrán igual que los de papel, si cumplen las condiciones que fija (Anexo III, artículo 16, párrafo 9). Entrada en vigor sin confirmar (consulta del 01/01/2027). El mismo día se anunciaron negociaciones para ampliar el Acuerdo.", False)],
        disposiciones=[
            ("40%", "de materiales importados, como máximo", "Un producto es originario si los materiales de fuera de las Partes no superan el 40% de su valor FOB y el proceso final se hace en el país que exporta. Para los países sin litoral marítimo, como Paraguay, esos materiales se valoran hasta el primer puerto fluvial o marítimo de otra Parte.", "Anexo III, artículo 5, párrafos 1 y 2"),
            ("Primer paso", "hacia un área de libre comercio", "Las preferencias son fijas y solo para los productos de los Anexos I y II; el Acuerdo rige hasta que entre en vigor un área de libre comercio.", "Artículos 2, 3 y 31"),
            ("Todos los derechos", "sobre los que se aplica la preferencia", "La preferencia se descuenta de todos los derechos aduaneros vigentes al momento de importar.", "Artículo 5"),
            ("Depósito", "Paraguay guarda el Acuerdo por el MERCOSUR", "El Gobierno de Paraguay es el depositario por el MERCOSUR y notifica a los demás la fecha de entrada en vigor.", "Artículos 33 y 34"),
            ("30.000 t", "cupo de aceite de soja en bruto solo para Paraguay", "India da a Paraguay un cupo anual de 30.000 toneladas de aceite de soja en bruto con un margen de preferencia del 10%; el manual de comercio exterior de la India de 2026 presenta ese 10% como arancel dentro del cupo. "
             "La India lo cuenta de abril a marzo y pide un contrato previo con un exportador habilitado por el Gobierno de Paraguay y el certificado de origen.",
             "Anexo II, línea 14; <a href=\"https://content.dgft.gov.in/Website/HBP_07_2026_Chapter_02.pdf\">manual de la India, párrafo 2.92</a> y <a href=\"https://content.dgft.gov.in/Website/dgftprod/7e068bbe-3085-44d3-a3c4-0caefbdde751/Appendix%202A_new.pdf\">su Apéndice 2A</a>"),
            ("250 y 100 t", "cupos que da Paraguay a la India", "Paraguay ofrece cupos anuales de 250 toneladas de coco seco y 100 toneladas de semillas de comino, los dos con un margen de preferencia del 20%.", "Anexo I, líneas 3 y 5"),
            ("Inglés", "el texto que prevalece", "El Acuerdo se firmó en español, portugués e inglés; en caso de duda, prevalece el inglés.", "Cierre del Acuerdo")],
        productos=BUSCA.format(texto="La preferencia es la parte del arancel que se descuenta: con 100%, no se paga arancel. Los códigos siguen la nomenclatura de 2002 y no siempre coinciden con los actuales. "
                               "Las listas están en inglés: se muestra la partida y la subpartida en español y, al final, la descripción original.", ej="1507, 4107, cuero, soja"),
        script="""<script>
window.PRODUCTOS = {archivo: "preferencias.json",
  columnas: ["Código", "Producto", "Quién da la preferencia", "Preferencia"],
  fila: r => [r[0], esc(r[1]), r[2] ? "Paraguay a India" : "India a Paraguay",
    `<b>${r[3]}%</b>` + (r[4] ? `<br><span class="chica">Cupo de Paraguay: ${esc(r[4])}</span>` : "")]};
</script>""",
        ejemplo="Por ejemplo: salvaguardia, reglas de origen, Comité Conjunto, antidumping",
        grupos=["Acuerdo", "Ley paraguaya", "Anexos", "Listas de concesiones"],
        descargas=[("Anexo I: lo que el MERCOSUR otorga a India (452 líneas, con los cupos de Paraguay)", "tablas/anexo_1_mercosur_otorga_a_india"),
                   ("Anexo II: lo que India otorga al MERCOSUR (450 líneas, con el cupo para Paraguay)", "tablas/anexo_2_india_otorga_al_mercosur")],
        nota_docs="Cada documento tiene el enlace a su fuente y dice cómo se comprobó. Ante cualquier duda, vale el original.",
        nota_pdf='El PDF de la ley no se publica aquí: está en la <a href="https://www.bacn.gov.py/leyes-paraguayas/3367/">Biblioteca y Archivo Central del Congreso (BACN)</a>.',
        fuente_pie="Ley N° 3.317/2007, Biblioteca y Archivo Central del Congreso de la Nación (BACN); Ley 18.433 de Uruguay (IMPO); Ministerio de Economía y Finanzas de Uruguay; registro de tratados del Ministerio de Relaciones Exteriores (MRE); listas de Brasil (Siscomex); fecha de vigencia: Decreto 6.864/2009 de Brasil; Ministerio de Comercio e Industria y Dirección General de Comercio Exterior de la India; Cancillería de Uruguay",
        como="<p>Se usó la <b>Ley N° 3.317/2007</b>, con la que Paraguay aprobó el Acuerdo, tomada de la página de la ley en la BACN, que la trae como texto, sin OCR.</p>"
             "<p>El PDF de la ley trae también el Acta del 19/03/2005 y los cinco anexos, escaneados. Los <b>Anexos III, IV y V</b> se tomaron del texto digital de la "
             "<a href=\"https://www.impo.com.uy/bases/leyes-internacional/18433-2008/1\">ley de Uruguay</a> (Ley 18.433), que es el mismo documento, y se compararon palabra por palabra con la lectura de la ley de Paraguay. "
             "La ley de Paraguay escribe algunos números también en letras. En el artículo 5, párrafo 3 i), del Anexo III dice «probarse: o» y la de Uruguay, «probarselo»: aquí va el texto de Paraguay.</p>"
             "<p>Las listas de concesiones (<b>Anexos I y II</b>) están en inglés en todas las fuentes que revisé en español (MRE, BACN, Ministerio de Economía de Uruguay, IMPO); Brasil las publica también en portugués. "
             "Las tablas salen de las copias con texto del Ministerio de Economía y Finanzas de Uruguay. Se compararon con las listas que publica <a href=\"https://www.gov.br/siscomex/pt-br/acordos-comerciais/mercosul-india\">Brasil</a>: "
             "los 902 códigos y sus preferencias son iguales. La columna <code>SOLO_PARAGUAY</code> marca los cupos que rigen solo para Paraguay. <code>AEC_PCT</code> es el arancel externo común que traen las copias de Uruguay y de Brasil, iguales en las 452 líneas; no es el actual, y la lista que publicó la <a href=\"https://www.gacetaoficial.gov.py/index/detalle_publicacion/16503\">Gaceta Oficial</a> de Paraguay no tiene esa columna.</p>"
             "<p>La partida y la subpartida en español (columna <code>RUBRO_ES</code>) salen de la NCM de julio de 2004 y, en las que esa copia no trae completas, de la NALADISA 2002: las dos siguen la misma nomenclatura de 2002. Están para ubicar el producto y no son parte de la lista.</p>"
             "<p>La fecha de entrada en vigor es la del <a href=\"http://www.planalto.gov.br/ccivil_03/_Ato2007-2010/2009/Decreto/D6864.htm\">Decreto 6.864/2009 de Brasil</a>. La Ley N° 2.811/2005, del Acuerdo Marco, la cita el <a href=\"https://www.mic.gov.py/acuerdos-comerciales-de-paraguay/\">Ministerio de Industria y Comercio</a>. "
             "El texto en español del <b>Primer Protocolo Adicional</b> sale del <a href=\"https://www.mre.gov.py/tratados/tratados/1464\">registro de tratados del MRE</a>. Va como documento aparte: el Anexo III queda con su texto de 2005. La firma también está en un <a href=\"https://pib.gov.in/PressReleasePage.aspx?PRID=2310083\">comunicado del Gobierno de la India</a> y la negociación para ampliar el Acuerdo, en uno de la <a href=\"https://www.gub.uy/ministerio-relaciones-exteriores/comunicacion/comunicados/comunicado-conjunto-lanzamiento-negociaciones-para-ampliacion-del-0\">Cancillería de Uruguay</a>. No encontré en esas fuentes, ni en la página de <a href=\"https://www.gov.br/siscomex/pt-br/acordos-comerciais/mercosul-india\">Brasil</a>, las notificaciones que hacen falta para que el Protocolo entre en vigor (consulta del 01/01/2027).</p>"),
    dict(
        carpeta="aapr38", sigla="ALADI/AAP.R/38", nombre="AAP.R N° 38", socio="México",
        titulo_linea="Del Acuerdo de 1983 a la tabla mexicana de 2022", titulo_disp="Disposiciones principales",
        titulo="AAP.R N° 38 Paraguay–México: texto del acuerdo y preferencias de cada producto",
        descripcion="El Acuerdo de Alcance Parcial de Renegociación N° 38 de la ALADI entre México y Paraguay: texto, régimen de origen, prórrogas "
                    "y la preferencia de cada producto en los dos sentidos.",
        h1="Las preferencias entre <em>México</em> y Paraguay: el AAP.R N° 38 en un solo lugar",
        lead="Es el acuerdo de la ALADI que tiene las preferencias arancelarias entre los dos países, sobre una lista de productos. Las preferencias rigen «hasta la entrada en vigor de un acuerdo entre MERCOSUR y México» (Décimo Protocolo Adicional). "
             "El <a href=\"../ace54/\">ACE 54</a>, entre el MERCOSUR y México, es un acuerdo marco sin listas de productos.",
        kpis=[("1.880", "fracciones de la tarifa mexicana con preferencia para Paraguay (tabla de México de 2022)"),
              ("1.157", "de ellas tienen 100% de preferencia en todos sus renglones (a veces, solo para el producto que dice la observación)"),
              ("847", "códigos en los que Paraguay da una preferencia a México (NALADISA 1993)"),
              ("20%", "la preferencia más frecuente en la lista de Paraguay")],
        linea=[("30/04/1983", "Firma del Acuerdo, que mantiene hasta fin de año las concesiones de la época de la ALALC.", False),
               ("12/09/1983", "Paraguay lo incorpora con el Decreto N° 357, según la ALADI.", True),
               ("01/07/1984", "Entra en vigor el Acuerdo, por tiempo indefinido, según su artículo 26. El índice de la ALADI pone 01/01/1984.", True),
               ("03/03/1986", "Segundo Protocolo: nuevas reglas, que reemplazan a las de 1983.", False),
               ("23/12/1988", "Tercer Protocolo: cambia las preferencias de algunos productos.", False),
               ("31/05/1993", "Protocolo de Adecuación: el Acuerdo pasa a la nomenclatura NALADISA, con sus dos listas y el régimen de origen.", False),
               ("22/06/1995", "Primera prórroga de las preferencias, de un total de diez.", False),
               ("11/12/2001", "Décimo Protocolo: las preferencias siguen desde el 01/01/2002 hasta que rija un acuerdo entre el MERCOSUR y México.", False),
               ("17/01/2020", "Notas diplomáticas: también valen los certificados de origen con el sello en imagen. El índice de la ALADI pone 07/01/2020, la fecha del acuerdo entre los dos países.", False),
               ("26/08/2022", "México publica las preferencias con los códigos de su tarifa de 2022.", False)],
        disposiciones=[
            ("Reducción porcentual", "sobre el arancel de cada país", "La preferencia es un descuento sobre el arancel que se cobra a terceros países. Con 100% no se paga arancel; con 20%, un arancel de 10% baja a 8%.", "Artículo 2"),
            ("Se mantiene", "aunque cambie el arancel", "Los dos países se comprometen a conservar la preferencia acordada, cualquiera sea el arancel que apliquen a terceros.", "Artículos 5 y 6"),
            ("50%", "de materiales de fuera, como máximo, en los ensamblajes", "Es la regla para ensambles y montajes, sobre el valor FOB. También es originario lo hecho solo con materiales de los dos países y lo que cambia de posición arancelaria. Si el producto tiene un requisito específico, vale ese.", "Anexo III, artículos primero y segundo"),
            ("Origen", "certificado con sello en tinta o en imagen", "Declara el productor o el exportador y certifica un organismo oficial o una entidad gremial habilitada. Desde 2020 valen la firma autógrafa y la facsímil.", "Anexo III, artículos octavo a décimo; notas del 17/01/2020"),
            ("Dudas", "sobre el certificado: la importación no se detiene", "El país importador avisa al exportador y puede pedir más datos y tomar medidas para garantizar el interés fiscal.", "Anexo III, artículo decimotercero"),
            ("72 horas", "para avisar de una salvaguardia", "Se puede aplicar si las importaciones causan perjuicio grave a una actividad productiva importante. Dura un año y se puede prorrogar dos veces, por un año cada una. Hay que negociar un cupo que conserve la preferencia.", "Artículos 8 a 17"),
            ("Solo las de la lista", "restricciones a la importación", "Los países no pueden agregar restricciones no arancelarias a estos productos ni intensificar las declaradas.", "Artículo 4"),
            ("90 días", "de aviso para denunciar el Acuerdo", "Los tratamientos de los productos negociados siguen un año más desde el depósito de la denuncia, salvo que acuerden otro plazo.", "Artículo 28")],
        productos=BUSCA.format(texto="La preferencia es la parte del arancel que se descuenta: con 100%, no se paga arancel. Hay tres listas: la que México publicó en 2022 con los códigos de su tarifa, y las dos del Acuerdo (lo que da México y lo que da Paraguay) en NALADISA 1993. "
                               "Los códigos de una lista no siempre coinciden con los de otra ni con los actuales de Paraguay. Un mismo código puede tener varios renglones: hay que leer la observación, que dice qué producto es.", ej="carne, 1507, 4107, muebles"),
        script="""<script>
const LISTA = ["México a Paraguay<br><span class='chica'>tarifa mexicana de 2022</span>", "México a Paraguay<br><span class='chica'>lista del Acuerdo, NALADISA 1993</span>", "Paraguay a México<br><span class='chica'>lista del Acuerdo, NALADISA 1993</span>"];
window.PRODUCTOS = {archivo: "preferencias.json",
  columnas: ["Código", "Producto", "Quién da la preferencia", "Preferencia"],
  preparar: ([rubros, filas]) => filas.map(f => [f[0], [rubros[f[1]], f[2]].filter(Boolean).join(" › ") + (f[3] ? "\\n" + f[3] : ""), f[4], f[5]]),
  filtro: {texto: "Mostrar solo lo que México le da a Paraguay", prueba: r => r[2] < 2},
  fila: r => { const [p, o] = r[1].split("\\n"); return [r[0], esc(p) + (o ? `<div class="det">Observación: ${esc(o)}</div>` : ""), LISTA[r[2]], r[3] === "0" ? "0%<br><span class='chica'>sin preferencia</span>" : `<b>${esc(r[3])}%</b>`]; }};
</script>""",
        ejemplo="Por ejemplo: norma de origen, salvaguardia, prorrogar, gravámenes",
        nota_busca="Busca en el Acuerdo, el régimen de origen, los protocolos y las normas de México (no en las listas de productos).",
        grupos=["Acuerdo vigente: Protocolo de Adecuación de 1993", "Origen", "Prórrogas y notas posteriores", "Normas de México", "Antecedentes (1983 a 1988)"],
        descargas=[("México a Paraguay, con los códigos de la tarifa mexicana de 2022 (2.504 renglones)", "tablas/mexico_a_paraguay_tarifa_2022"),
                   ("México a Paraguay, lista del Acuerdo en NALADISA 1993 (3.125 renglones)", "tablas/mexico_a_paraguay_naladisa_1993"),
                   ("Paraguay a México, lista del Acuerdo en NALADISA 1993 (1.536 renglones)", "tablas/paraguay_a_mexico_naladisa_1993")],
        nota_docs="Los marcados «OCR» estaban escaneados: su texto se comparó con la imagen de cada página. Ante cualquier duda, vale el original de la ALADI.",
        nota_pdf="Los PDF originales no se publican aquí: están en la ALADI (AAP.R/38).",
        fuente_pie="ALADI (textos oficiales del AAP.R N° 38 y planilla de preferencias de 2023); Diario Oficial de la Federación de México (26/08/2022 y 03/06/2021)",
        como="<p>Los <b>textos</b> salen de la ALADI, que es la depositaria. Casi todos están escaneados: se leyeron con OCR y se compararon con la imagen de cada página. Solo se unieron las palabras cortadas al final del renglón.</p>"
             "<p>Las <b>dos listas del Acuerdo</b> salen de la <a href=\"https://aam.aladi.org/accesoamercados/consolidado-de-preferencias-otorgadas-y-recibidas/\">planilla de preferencias de la ALADI</a> (2023) y se compararon con las listas firmadas en 1993, que tienen 579 páginas escaneadas. "
             "Los renglones se buscaron en esas páginas con lecturas hechas con programa y, donde no coincidían, mirando la imagen. Quedan estas observaciones; ante una diferencia, vale el texto firmado:</p>"
             "<ul><li><b>Observaciones recortadas.</b> En 120 renglones (104 de la lista de México y 16 de la de Paraguay) la planilla trae solo una parte de la observación, casi siempre el primer producto, y en otros 31 no trae la aclaración (en 24 es solo «los demás»). El texto completo, leído de la lista firmada, está en la columna <code>LISTA_FIRMADA</code> y es el que muestra el buscador. "
             "En la lista de Paraguay, por ejemplo, los renglones de 30% de 9018.31.00, 9018.32.00 y 9018.39.00 son solo para odontología, y el de 9504.20.00, solo para partes y piezas de billares eléctricos.</li>"
             "<li><b>Aceites sin la aclaración.</b> En 19 renglones de la lista de México (partidas 1507 a 1515: soja, maní, oliva, palma, algodón, coco, ricino, tung y oiticica), la planilla describe el aceite, casi siempre «mezclado con otros aceites», y la lista firmada no lleva ninguna observación. En 1515.90.91, el de copaiba figura firmado sin «mezclado con otros aceites».</li>"
             "<li><b>Renglones que no se encontraron en la lista firmada.</b> Son 28 de la lista de México, marcados en la columna y en el buscador. En estos la preferencia es distinta de la de los otros renglones del código: <b>4902.10.00</b> y <b>4902.90.00</b> (impresos publicitarios, 100%) y <b>9025.11.00</b> y <b>9025.19.00</b> (pirómetros, 80%).</li>"
             "<li><b>Edición de la NALADISA.</b> Las listas firmadas usan una anterior, con más aperturas, y la planilla agrupa unos 200 renglones de la lista de México, sobre todo de madera (4403, 4404, 4407, 4408, 4409, 4411 y 4412).</li>"
             "<li><b>8419.50.00</b>, lo que da México: la planilla dice 78% para los intercambiadores de placas y para los tubulares. En la lista escaneada, el de placas se lee 73%; en el de tubulares la segunda cifra está gastada y puede ser 73% o 78%.</li></ul>"
             "<p>Hay renglones con <b>0%</b>: figuran así en la lista firmada y se dejaron. México tiene preferencia en 1.950 de los 2.005 códigos de su lista, y Paraguay en 847 de los 950 de la suya. La "
             "<a href=\"http://www2.aladi.org/SitioALADI/documentos/FichasDescriptivasAcuerdos/FD_AAP.R_38_M%C3%A9xico_Paraguay.pdf\">ficha de la ALADI</a> (13/02/2026) cuenta 1.951 y 847.</p>"
             "<p>En las observaciones se unieron las palabras cortadas y se separaron las pegadas de la planilla; puede quedar alguna. La columna <code>RUBRO</code> reúne los títulos de la NALADISA que están por encima del código (de 1993 para las listas del Acuerdo y de 2022 para la de México), sin los que solo dicen «los demás»: está para ubicar el producto y no es parte de las listas.</p>"
             "<p>La <b>tabla de 2022</b> es la del <a href=\"https://sidof.segob.gob.mx/notas/5662644\">Diario Oficial de la Federación del 26/08/2022</a>. No se encontró en ese diario una tabla posterior para este Acuerdo. "
             "En 35 renglones que siguen en el siguiente, la observación se juntó en uno solo.</p>"
             "<p>Los apéndices 1 y 2 del régimen de origen (productos originarios por ser producidos y requisitos específicos) y las listas de 1983, 1986 y 1988 están solo en el original. "
             "Los decretos de Paraguay son los que informa la ALADI; para el Protocolo de Adecuación de 1993, el Tercer Protocolo de 1988 y los Protocolos Adicionales Primero, Sexto, Octavo y Décimo dice que no tiene información, y para el Primer Protocolo de 1983 y el Acta de Rectificación de 1995 el dato está vacío.</p>"),
    dict(
        carpeta="arpar4", sigla="ALADI/AR.PAR/4", nombre="AR.PAR N° 4", socio="los 13 países de la ALADI",
        titulo_linea="Del Acuerdo de 1984 a la entrada de Panamá", titulo_disp="Disposiciones principales",
        titulo="AR.PAR N° 4, Preferencia Arancelaria Regional de la ALADI: textos y listas de excepciones",
        descripcion="El Acuerdo Regional N° 4 de la ALADI (Preferencia Arancelaria Regional): textos en español, porcentajes que Paraguay recibe y da, "
                    "y los productos que exceptúa cada uno de los 13 países.",
        h1="La <em>Preferencia Arancelaria Regional</em> de la ALADI: el AR.PAR N° 4 en un solo lugar",
        lead="Es un acuerdo entre los 13 países de la ALADI: cada uno rebaja a los demás un porcentaje del arancel que cobra al resto del mundo. Alcanza a todos los productos, menos los que cada país puso en su lista de excepciones. "
             "Rige desde 1984 y los porcentajes actuales son de 1990. Si otro acuerdo de la ALADI ya da una preferencia igual o mayor para el producto, se usa la de ese acuerdo. (*) Con Chile, Bolivia y Perú, la <a href=\"http://www2.aladi.org/SitioALADI/documentos/FichasDescriptivasAcuerdos/FD_AR.PAR_4_Regional_Preferencia_Arancelaria.pdf\">ficha de la ALADI</a> (13/02/2026) dice que esta preferencia no se aplica; su consolidado de 2023 la muestra.",
        kpis=[("48%", "de rebaja en el arancel para Paraguay en Argentina, Brasil y México"),
              ("34%", "en Colombia, Cuba, Panamá, Uruguay, Venezuela y Chile (*)"),
              ("24%", "en Ecuador y Bolivia (*)"),
              ("15%", "en Perú (*), el porcentaje de 1987")],
        linea=[("27/04/1984", "Firma del Acuerdo en Montevideo, con 11 países y porcentajes de 2% a 10%.", False),
               ("01/07/1984", "Entra en vigor el Acuerdo.", False),
               ("08/10/1984", "Paraguay lo incorpora con el Decreto N° 6.356, según la ALADI.", True),
               ("12/03/1987", "Primer Protocolo: los porcentajes suben y Bolivia y Paraguay reciben uno mayor (11% a 22%).", False),
               ("29/05/1987", "Paraguay incorpora con el Decreto N° 22.269 el Primer Protocolo.", True),
               ("20/06/1990", "Segundo Protocolo: los porcentajes que siguen hoy. Para Bolivia y Paraguay, 24% a 48%.", False),
               ("01/08/1990", "Empieza a regir el Segundo Protocolo, para cada país desde que lo pone en vigor.", False),
               ("21/11/1991", "Paraguay incorpora con el Decreto N° 11.626 el Segundo Protocolo.", True),
               ("26/07/1999", "Cuba entra con el Tercer Protocolo.", False),
               ("21/06/2004", "Paraguay incorpora con el Decreto N° 2.696 la entrada de Cuba.", True),
               ("02/02/2012", "Panamá adhiere al Acuerdo.", False),
               ("03/12/2012", "Rige la preferencia entre Panamá y Paraguay (Decreto N° 9.943).", True)],
        disposiciones=[
            ("Rebaja", "sobre el arancel de cada país", "Es un porcentaje que se descuenta del arancel que se cobra a terceros países. Con 48%, un arancel de 10% baja a 5,2%. El país puede cambiar su arancel, pero tiene que mantener la proporción.", "Acuerdo, artículos 1 y 6"),
            ("Más alto", "para Bolivia y Paraguay", "Por ser de menor desarrollo económico relativo y no tener litoral, reciben 24%, 34% o 48%, según la categoría del país que importa. Para los demás países, el porcentaje va de 8% a 40%.", "Segundo Protocolo, artículo 2 (nuevo artículo 5)"),
            ("Listas", "de excepciones, con un máximo por país", "Cada país puede dejar productos afuera: hasta 1.920 los de menor desarrollo, 960 los de desarrollo intermedio y 480 los restantes.", "Segundo Protocolo, artículo 2 (nuevo artículo 8)"),
            ("1%", "de las exportaciones: la excepción no se aplica", "La lista de un país no se aplica a los productos de Paraguay que en algún año del trienio anterior llegaron al 1% de sus exportaciones regionales (2% con Uruguay), sin contar petróleo y derivados.", "Segundo Protocolo, artículo 2 (nuevo artículo 8)"),
            ("La mayor", "entre dos preferencias", "Si el producto también está negociado en otro acuerdo de la ALADI, la preferencia regional se aplica cuando es mayor que la de ese acuerdo.", "Acuerdo, artículo 4"),
            ("Origen", "según el régimen general de la ALADI", "La rebaja es solo para productos originarios de los países miembros, según el Régimen General de Origen de la Asociación.", "Segundo Protocolo, artículo 2 (nuevo artículo 11)"),
            ("Entre los que cumplen", "se da la preferencia", "Cada país se compromete a dar la preferencia solo a los que pusieron en vigor el Segundo Protocolo en toda su extensión.", "Segundo Protocolo, artículo 5"),
            ("Límites", "a las restricciones no arancelarias", "No se aplican a los productos con preferencia, salvo las del artículo 50 del Tratado de Montevideo 1980, las salvaguardias y los monopolios y compras del Estado.", "Segundo Protocolo, artículo 2 (nuevo artículo 7)")],
        productos=tabla_par() + BUSCA.format(texto="Muestra qué país da la rebaja a Paraguay en cada producto y qué país lo dejó en su lista de excepciones. "
                               "Los códigos son de la NALADI/NCCA, una nomenclatura anterior al Sistema Armonizado: no coinciden con los actuales, así que conviene buscar por nombre. "
                               "El asterisco marca a Chile, Bolivia y Perú: la ficha de la ALADI (13/02/2026) dice que la preferencia no se aplica entre ellos y Paraguay, y su consolidado de 2023 la muestra. "
                               "La rebaja de Paraguay va de 8% a 24%, según el país (el 24% es para Bolivia); «sin rebaja» quiere decir que Paraguay lo puso en su lista. Aunque un producto esté exceptuado, la excepción no vale para los de comercio significativo de Paraguay (la regla del 1%).", ej="carne, soja, cuero, almidón"),
        script="""<script>
const PAIS = ["Argentina", "Brasil", "México", "Chile", "Colombia", "Cuba", "Panamá", "Uruguay", "Venezuela", "Bolivia", "Ecuador", "Perú"], PCT = [48, 48, 48, 34, 34, 34, 34, 34, 34, 24, 24, 15], AVISO = ["Chile", "Bolivia", "Perú"];
window.PRODUCTOS = {archivo: "preferencias.json",
  columnas: ["NALADI/NCCA", "Producto", "Rebajan el arancel a Paraguay", "Lo dejaron afuera", "Rebaja de Paraguay a los demás"],
  preparar: ([rubros, filas]) => filas.map(f => [f[0], [rubros[f[1]], f[2]].filter(Boolean).join(" › "), f[3]]),
  filtro: {texto: "Mostrar solo los productos que ninguno de los otros 12 países dejó afuera", prueba: r => r[2].every(i => i === 12)},
  fila: r => { const dan = [48, 34, 24, 15].map(p => [p, PAIS.filter((x, i) => PCT[i] === p && !r[2].includes(i))]).filter(g => g[1].length);
    return [r[0], esc(r[1]), `<div style="min-width:15rem">${dan.map(g => `<b>${g[0]}%</b> ${g[1].map(x => AVISO.includes(x) ? x + "*" : x).join(", ")}`).join("<br>")}</div>`, PAIS.filter((x, i) => r[2].includes(i)).join(", ") || "Ninguno",
      r[2].includes(12) ? "Sin rebaja" : "8% a 24%"]; }};
</script>""",
        ejemplo="Por ejemplo: comercio significativo, mediterráneos, salvaguardia, origen",
        nota_busca="Busca en el Acuerdo, los protocolos y la norma de México (no en las listas de productos).",
        grupos=["Acuerdo y protocolos", "Listas de excepciones", "Porcentajes y puesta en vigor", "Aplicación en México"],
        rotulos=(("aam.aladi.org", "Página de la ALADI"), ("nsfaladi", "Ficha de la ALADI")),
        descargas=[("Productos exceptuados por cada uno de los 13 países (6.436 códigos)", "tablas/excepciones_13_paises"),
                   ("Porcentaje que Paraguay recibe y da, por país", "tablas/porcentajes_paraguay"),
                   ("Normas con las que cada país puso en vigor el Acuerdo y sus protocolos", "tablas/puesta_en_vigor"),
                   ("Productos que México exceptúa, con los códigos de su tarifa de 2022 (1.521 fracciones; además, todo el Capítulo 98)", "tablas/mexico_excepciones_tarifa_2022")],
        nota_docs="Los marcados «OCR» estaban escaneados: su texto se comparó con la imagen de cada página. Ante cualquier duda, vale el original de la ALADI.",
        nota_pdf="Los PDF originales no se publican aquí: están en la ALADI (AR.PAR/4).",
        fuente_pie="ALADI (textos oficiales del AR.PAR N° 4, planilla de excepciones, consolidado de preferencias de 2023 y ficha descriptiva de 2026); Senavex, Bolivia (texto de control); Diario Oficial de la Federación de México (26/08/2022)",
        como="<p>Los <b>textos</b> salen de la ALADI, que es la depositaria. Los de 1984 a 1999 están escaneados: se leyeron con OCR y se compararon con la imagen de cada página. Los de 1984, 1987 y 1990 se compararon además, palabra por palabra, con el texto digital que publica "
             "<a href=\"https://senavex.gob.bo/wp-content/uploads/2020/04/ar_par_n_4_acuerdo_regional.pdf\">Senavex (Bolivia)</a>; donde había una diferencia quedó lo que dice el original de la ALADI, con sus erratas («mangitudes» en el artículo 5 de 1984).</p>"
             "<p>La <b>lista de excepciones</b> sale de la <a href=\"http://www2.aladi.org/biblioteca/publicaciones/aladi/acuerdos/Regionales/ES/04/web/Lista.xlsx\">planilla de la Secretaría General</a> con los 13 países. Se comparó con el "
             "<a href=\"https://aam.aladi.org/accesoamercados/consolidado-de-preferencias-otorgadas-y-recibidas/\">consolidado de preferencias</a> (2023), que marca los productos excluidos: no hay diferencias en los códigos que están en los dos. "
             "El consolidado no trae los 67 códigos de los capítulos 98 y 99. Los 960 productos de Cuba y los 960 de Panamá se compararon también con las listas de sus protocolos.</p>"
             "<p>La columna <code>RUBRO</code> es la partida y la subpartida de la NALADI: está para ubicar el producto. No se convierten los códigos a la nomenclatura actual.</p>"
             "<p>Los <b>porcentajes</b> por país son los del consolidado de la ALADI y coinciden con el Segundo Protocolo, salvo el de Perú, que es el de 1987. México publica 48% para Paraguay en su <a href=\"https://sidof.segob.gob.mx/notas/5662643\">Diario Oficial del 26/08/2022</a>, y ahí también dice que Perú no puso en vigor el Segundo Protocolo.</p>"
             "<p><b>Cuándo se aplica</b> con cada país sale de la <a href=\"http://www2.aladi.org/SitioALADI/documentos/FichasDescriptivasAcuerdos/FD_AR.PAR_4_Regional_Preferencia_Arancelaria.pdf\">ficha descriptiva</a> de la ALADI (13/02/2026), que cita el artículo 50 del <a href=\"../ace35/\">ACE 35</a> (Chile), el artículo 2 del <a href=\"../ace36/\">ACE 36</a> (Bolivia) y el artículo 3 de los <a href=\"../ace59/\">ACE 59</a> y <a href=\"../ace72/\">72</a>. "
             "Esa ficha cuenta 1.200 productos exceptuados por Perú y 959 por Colombia; la planilla trae 1.195 y 957.</p>"
             "<p>La <b>puesta en vigor</b> en cada país se copió de las fichas de la ALADI, sin corregirlas. Entre Paraguay y Panamá la fecha es la de la ficha de la adhesión.</p>"
             "<p>El Segundo Protocolo encarga a la Secretaría General comunicar cada año los productos de comercio significativo. No encontré esa comunicación en las páginas de la ALADI revisadas.</p>"),
    dict(
        carpeta="aram3", sigla="ALADI/AR.AM/3", nombre="AR.AM N° 3", socio="los otros 12 países de la ALADI",
        titulo_linea="Del Acuerdo de 1983 a la entrada de Panamá", titulo_disp="Disposiciones principales",
        titulo="AR.AM N° 3, apertura de mercados en favor de Paraguay (ALADI): textos y listas de productos",
        descripcion="El Acuerdo Regional N° 3 de la ALADI, de apertura de mercados en favor de Paraguay: textos en español y los productos paraguayos que cada uno de los 12 países libera de aranceles.",
        h1="La <em>apertura de mercados en favor de Paraguay</em>: el AR.AM N° 3 en un solo lugar",
        lead="Los otros 12 países de la ALADI tienen, cada uno, una lista de productos que entran sin arancel cuando son originarios de Paraguay. Es una preferencia en un solo sentido: Paraguay no da nada a cambio, por ser un país de menor desarrollo económico relativo. "
             "Rige desde 1984 y las listas se ampliaron hasta 1990. Cuba y Panamá entraron después.",
        kpis=[("0%", "de arancel para los productos paraguayos que están en la lista de cada país"),
              ("1.378", "códigos en la lista de Brasil, la más larga"),
              ("171", "en la de Argentina; 155 en la de Panamá y 136 en la de México"),
              ("27 a 67", "en las de los otros ocho países")],
        linea=[("30/04/1983", "Firma del Acuerdo en Montevideo, con 11 países.", False),
               ("01/07/1984", "Entra en vigor el Acuerdo, según la ALADI.", True),
               ("14/09/1984", "Primer Protocolo: nueve países amplían sus listas.", False),
               ("11/12/1986", "Segundo Protocolo: para ampliar una lista basta la firma de Paraguay y del país que la amplía.", False),
               ("23/02/1987", "Tercer Protocolo, el primero de los doce que amplían la lista de un solo país.", False),
               ("20/02/1990", "Decimocuarto Protocolo: México suma productos. Es la última ampliación que tiene la ALADI.", False),
               ("22/02/1993", "Las listas empiezan a pasar a la nomenclatura NALADISA, país por país, hasta 1995.", False),
               ("26/07/1999", "Cuba entra con el Decimoquinto Protocolo.", False),
               ("02/02/2012", "Panamá adhiere al Acuerdo.", False),
               ("23/10/2012", "Rige el Acuerdo entre Panamá y Paraguay (Decreto N° 9.942).", True)],
        disposiciones=[
            ("Total", "la eliminación de aranceles", "Cada país elimina, en forma total e inmediata, los gravámenes aduaneros y las demás restricciones para los productos de su lista. Las tasas y los impuestos internos siguen el artículo 46 del Tratado de Montevideo 1980.", "Acuerdo, artículos 2 y 3"),
            ("Una lista", "por cada país", "Un producto puede estar libre en un país y no en otro. Algunos tienen condiciones especiales: un cupo por año, una descripción más corta que la del código o una excepción.", "Acuerdo, artículo 5 y Anexo I"),
            ("Origen", "con reglas propias del Acuerdo", "Son originarios los productos hechos con materiales de los países miembros, los que cambian de posición arancelaria al elaborarse en Paraguay y los de las listas de los apéndices 1 y 2.", "Anexo II, artículos primero a quinto"),
            ("120 días", "si el producto no viene directo de Paraguay", "En ese caso, Bolivia, Colombia, Ecuador, México, Perú y Venezuela pueden plantear requisitos específicos de origen, que se resuelven dentro de los 120 días de presentada la propuesta. Si vence el plazo sin resolverse, el país puede suspender la importación de ese producto.", "Nota (*) de las listas de esos países, 1983 (solo en el original)"),
            ("50%", "de materiales importados en montaje o ensamble", "En esos casos, los materiales de fuera de los países miembros no pueden pasar del 50% del valor FOB del producto.", "Anexo II, artículo cuarto"),
            ("Un año", "para las salvaguardias", "Un país puede aplicar una salvaguardia si las importaciones causan un perjuicio grave, pero no en el primer año de la concesión, y tiene que dejar un cupo libre de esa medida. No se puede por razones de balanza de pagos.", "Acuerdo, artículo 7"),
            ("Eficacia", "frente a otros acuerdos", "Si un país negocia el mismo producto con otros, tiene que preservar la preferencia de Paraguay o dar una compensación adecuada.", "Acuerdo, artículo 4"),
            ("Ampliar", "o retirar productos", "Las listas se pueden ampliar en cualquier momento, con un protocolo entre Paraguay y el país que la amplía. Para retirar un producto hace falta una compensación.", "Acuerdo, artículo 8; Segundo Protocolo, artículo 1"),
            ("Mientras", "Paraguay siga en su categoría", "El Acuerdo dura mientras Paraguay conserve su carácter de país de menor desarrollo económico relativo.", "Acuerdo, artículo 10")],
        productos=tabla_aram() + BUSCA.format(texto="Muestra qué países liberan cada producto y con qué condición. Primero va el dato del consolidado de la ALADI (2023) y después, donde dice más o algo distinto, el de la lista que firmó el país. Los códigos son de la NALADISA 1996, salvo los de México (1993) y Panamá (2007): "
                               "pueden no coincidir con los actuales, así que conviene buscar también por nombre. Aparecen también 51 códigos de la lista de Brasil de 1993 que no figuran en el consolidado: cada uno lo aclara.", ej="yerba mate, carne, cuero, calzado"),
        script="""<script>
const PAIS = ["Argentina", "Bolivia", "Brasil", "Chile", "Colombia", "Cuba", "Ecuador", "México", "Panamá", "Perú", "Uruguay", "Venezuela"], VER = ["1996", "1993", "2007"];
let CUAL;
window.PRODUCTOS = {archivo: "preferencias.json",
  columnas: ["NALADISA", "Producto", "Sin arancel para Paraguay en"],
  preparar: ([rubros, cond, filas]) => filas.map(f => { const n = [rubros[f[2]], f[3]].filter(Boolean).join(" › ");
    return [f[0], n + " " + f[4].map(x => (cond[x[1]] || "") + " " + (cond[x[2]] || "")).join(" "), f[4].map(x => [x[0], cond[x[1]] || "", cond[x[2]] || "", x[3]]), VER[f[1]], n]; }),
  filtro: {texto: "Mostrar solo los productos que libera este país:", prueba: r => r[2].some(x => x[0] === +CUAL.value)},
  listo: () => { const f = document.getElementById("f-prod");
    CUAL = document.createElement("select"); CUAL.id = "p-prod"; CUAL.style.cssText = "margin-left:8px;padding:4px 8px;font:inherit;max-width:100%"; CUAL.setAttribute("aria-label", "País que libera el producto");
    CUAL.innerHTML = PAIS.map((p, i) => `<option value="${i}">${p}</option>`).join(""); CUAL.value = "2";
    CUAL.addEventListener("change", () => { f.checked = true; f.dispatchEvent(new Event("change")); });
    f.parentNode.after(CUAL); },
  fila: r => [`${r[0]}<br><span class="chica">${r[3]}</span>`, esc(r[4]),
    `<div style="min-width:15rem">${r[2].map(x => `<div><b>${PAIS[x[0]]}</b>${x[3] ? `: <span class="chica">está en la lista firmada de 1993 (página ${x[3]}); no figura en el consolidado de 2023</span>` : x[1] ? `: <span class="chica">${esc(x[1])}</span>` : ""}${firmada(x[2], x[3])}</div>`).join("")}</div>`]};
// Lo que dice la lista firmada: una condición por renglón. Si es muy larga, se abre aparte.
function firmada(t, sola) {
  if (!t) return "";
  const l = t.split(" | ").map(x => `<div class="det">${esc(x)}</div>`).join(""), n = sola ? "Condición" : "Lista firmada";
  return t.length > 500 ? `<details><summary>${n} (texto largo)</summary>${l}</details>` : `<div class="det"><b>${n}:</b></div>${l}`;
}
</script>""",
        ejemplo="Por ejemplo: salvaguardia, materiales originarios, cupo, palmitos",
        nota_busca="Busca en el Acuerdo, los protocolos y las actas (no en las listas de productos actuales).",
        grupos=["Acuerdo y cambios de texto", "Ampliación de las listas", "Paso de las listas a la NALADISA", "Listas y puesta en vigor"],
        descargas=[("Productos que libera cada uno de los 12 países (2.166 líneas)", "tablas/productos_12_paises"),
                   ("Lista de Brasil de 1993: 51 códigos que no figuran en el consolidado de 2023", "tablas/brasil_lista_1993_fuera_del_consolidado"),
                   ("Cantidad de productos por país", "tablas/resumen_por_pais"),
                   ("Normas con las que cada país puso en vigor cada documento", "tablas/puesta_en_vigor"),
                   ("Lista de México con los códigos de su tarifa de 2022 (168 fracciones)", "tablas/mexico_lista_tarifa_2022")],
        nota_docs="Los marcados «OCR» estaban escaneados: su texto se comparó con la imagen de cada página. Ante cualquier duda, vale el original de la ALADI.",
        nota_pdf="Los PDF originales no se publican aquí: están en la ALADI (AR.AM/3).",
        rotulos=(("aam.aladi.org", "Página de la ALADI"), ("OpenDocument", "Ficha de la ALADI")),
        fuente_pie="ALADI (textos oficiales del AR.AM N° 3 y consolidado de preferencias de 2023); IMPO, Uruguay (texto de control); Diario Oficial de la Federación de México (26/08/2022)",
        como="<p>Los <b>textos</b> salen de la ALADI, que es la depositaria. Casi todos están escaneados: se leyeron con OCR y se compararon con la imagen de cada página. El de 1983 se comparó además con el texto digital de <a href=\"https://www.impo.com.uy/bases/decretos-internacional/365-1983\">IMPO (Uruguay)</a>. Quedaron las erratas del original.</p>"
             "<p>Las <b>listas de productos</b> salen del <a href=\"https://aam.aladi.org/accesoamercados/consolidado-de-preferencias-otorgadas-y-recibidas/\">consolidado de preferencias</a> de la ALADI (2023). Están en la NALADISA 1996, salvo las de México (1993) y Panamá (2007), y no se convierten a la nomenclatura actual. "
             "En las descripciones y las observaciones se separaron palabras que venían pegadas y, donde a una descripción le faltaban letras, se tomó el texto de la NALADISA del mismo año; el resto quedó como está en la fuente. La columna <code>RUBRO</code> es la partida y la subpartida: está para ubicar el producto.</p>"
             "<p>La planilla de la ALADI trae una sola observación por código, y las listas que firmaron los países pueden traer varias. La columna <code>LISTA_FIRMADA</code> tiene el texto de la lista firmada en los 416 renglones donde dice más o algo distinto; se leyó mirando la imagen del original. "
             "El signo <code>|</code> separa las condiciones. Si el código cambió al pasar a la NALADISA 1996, delante va el código de 1993.</p>"
             "<p>Como control, los códigos se compararon con las listas que cada país firmó entre 1993 y 1999 y con la de Panamá de 2012. México y Panamá coinciden en todos. En los demás países una parte de los códigos cambió al pasar a la NALADISA 1996. Para Venezuela no encontré un protocolo de adecuación en la ALADI: sus condiciones son las del consolidado.</p>"
             "<p>En <b>Brasil</b> las dos fuentes de la ALADI no coinciden: 51 códigos de la <a href=\"http://www2.aladi.org/biblioteca/publicaciones/aladi/acuerdos/Regionales/es/03/AR_AM_003_Protocolo_Adecuacion_Brasil.pdf\">lista firmada en 1993</a> no figuran en el consolidado de 2023 para este Acuerdo. Son, por ejemplo, raíces de mandioca (0714.10.00), batatas (0714.20.00), arroz pulido (1006.30.30), almidones solubles (3505.10.91), maderas de las partidas 4403, 4407, 4409, 4411 y 4412 y parte del calzado de deporte (6402.19.00 y 6403.19.90). "
             "No encontré en la ALADI un documento que lo explique. Están en el buscador, con esa aclaración, y en las descargas; no se cuentan en los 1.378.</p>"
             "<p>Las listas de 1983 a 1987, en la nomenclatura de esa época, están solo en los originales. México publicó en su <a href=\"https://sidof.segob.gob.mx/notas/5662640\">Diario Oficial del 26/08/2022</a> la suya con los códigos de su tarifa: está en las descargas.</p>"
             "<p>La <b>puesta en vigor</b> en cada país se copió de las fichas de la ALADI, sin corregirlas.</p>"),
    dict(
        carpeta="sgpc", sigla="Ley N° 2.323/2003", nombre="SGPC", socio="Otros participantes",
        titulo_linea="Del Acuerdo de 1988 a la Ronda de São Paulo", titulo_disp="Disposiciones principales", barra_vigencia=False,
        leyenda="El Acuerdo rige desde 1989 · el Protocolo de la Ronda de São Paulo todavía no rige",
        titulo="Sistema Global de Preferencias Comerciales (SGPC) y Ronda de São Paulo: textos y listas en español",
        descripcion="El Acuerdo sobre el Sistema Global de Preferencias Comerciales entre Países en Desarrollo, la adhesión del MERCOSUR (Ley N° 2.323/2003) "
                    "y el Protocolo de la Ronda de São Paulo, con sus ocho listas de concesiones.",
        h1="El <em>Sistema Global de Preferencias Comerciales</em> (SGPC), completo y en un solo lugar",
        lead="Es un acuerdo de preferencias arancelarias entre países en desarrollo, administrado con apoyo de la UNCTAD. Paraguay participa por el MERCOSUR. "
             "En 2010 se firmó el Protocolo de la Ronda de São Paulo, que baja 20% el arancel de miles de productos: todavía no rige, y el proyecto de ley que lo aprueba está en el Senado de Paraguay (consulta del 30/12/2026).",
        kpis=[("20%", "margen de preferencia que fija la Ronda de São Paulo sobre el arancel de cada producto ofrecido"),
              ("47.324", "líneas arancelarias con ese margen en las ocho listas"),
              ("6.367", "de las 9.832 líneas de la lista del MERCOSUR tienen ese margen"),
              ("3 de 4", "participantes que hacen falta ya ratificaron el Protocolo: India, Malasia y Cuba. El MERCOSUR cuenta como uno solo"),
              ("128", "concesiones de la lista del MERCOSUR aprobada con la adhesión, con márgenes de 10% a 100%")],
        linea=[("13/04/1988", "Se firma en Belgrado el Acuerdo sobre el SGPC.", False),
               ("19/04/1989", "Entra en vigor el Acuerdo.", False),
               ("28/11/1997", "Adhesión MERCOSUR: el Protocolo se hace en Ginebra.", False),
               ("10/10/2001", "Argentina, Brasil, Paraguay y Uruguay firman el Protocolo de adhesión.", True),
               ("06/11/2003", "El Congreso paraguayo sanciona la Ley N° 2.323, que aprueba la adhesión del MERCOSUR.", True),
               ("2004", "Tercera ronda de negociaciones, lanzada en São Paulo.", False),
               ("15/12/2010", "Acta Final y Protocolo de la Ronda de São Paulo, adoptados en Foz de Iguazú. India ratifica el Protocolo ese año.", False),
               ("2011", "Malasia ratifica el Protocolo.", False), ("2013", "Cuba ratifica el Protocolo.", False),
               ("2017", "Uruguay ratifica el Protocolo.", False), ("2018", "Argentina ratifica el Protocolo.", False),
               ("23/01/2023", "Brasil deposita su ratificación del Protocolo, según Siscomex. La UNCTAD pone 2022.", False),
               ("27/01/2026", "El Poder Ejecutivo de Paraguay envía el Protocolo al Congreso (Mensaje N° 360).", True),
               ("08/04/2026", "La Comisión de Relaciones Exteriores del Senado aconseja aprobarlo.", True),
               ("29/09/2026", "La Comisión de Economía del Senado aconseja aprobarlo sin modificaciones. Falta que lo vote el Senado y que pase a Diputados.", True)],
        disposiciones=[
            ("20%", "del arancel que rija al importar", "El margen se descuenta del arancel general que el país aplique el día de la importación. El arancel que figura en cada lista es solo indicativo.", "Protocolo de la Ronda de São Paulo, párrafo 2"),
            ("4", "participantes para que entre en vigor", "Empieza a regir el trigésimo día desde que al menos cuatro participantes depositen su ratificación. Las concesiones se aplican solo entre los que lo hayan ratificado.", "Protocolo de la Ronda de São Paulo, párrafos 1 y 10"),
            ("50%", "de materiales de fuera, como máximo", "Un producto es originario si los materiales de países no participantes no superan el 50% de su valor FOB y la operación final se hace en el país que exporta. Si se suman insumos de varios participantes, el contenido originario debe llegar al 60%.", "Acuerdo, Anexo II, normas 3 y 4"),
            ("Expedición directa", "del país que exporta al que importa", "Se admite el tránsito por países no participantes si lo justifican la geografía o el transporte, y si la mercadería no se comercia ni se transforma en el camino.", "Acuerdo, Anexo II, norma 5"),
            ("SGPC", "tiene su propio certificado de origen", "Lo emite un organismo del gobierno o una entidad acreditada por él. El formulario está en el Anexo II.", "Acuerdo, Anexo II, norma 7; Protocolo de la Ronda de São Paulo, párrafo 4"),
            ("2 años", "para la primera revisión", "Dentro de los dos años de vigencia, los participantes revisan los resultados: pueden considerar un margen mayor, más productos y otras normas de origen.", "Protocolo de la Ronda de São Paulo, párrafo 5"),
            ("70%", "de los productos con arancel, para sumarse", "Otro participante del SGPC puede adherirse si ofrece al menos 20% de reducción sobre el 70% de sus líneas con arancel (60% si más de la mitad de su arancel ya es cero).", "Protocolo de la Ronda de São Paulo, párrafo 7")],
        productos=("""<h2>Qué ofrece cada participante en la Ronda de São Paulo</h2>
<div class="tw"><table><thead><tr><th>Participante</th><th>Líneas en la lista</th><th>Con 20%</th><th>Ya sin arancel</th><th>No ofrecidas o sin margen</th></tr></thead><tbody>
<tr><td>República de Corea</td><td>6.983</td><td>6.983</td><td></td><td></td></tr>
<tr><td>Cuba</td><td>5.452</td><td>3.571</td><td>350</td><td>1.531</td></tr>
<tr><td>Egipto</td><td>5.451</td><td>3.378</td><td></td><td>2.073</td></tr>
<tr><td>India</td><td>7.743</td><td>7.743</td><td></td><td></td></tr>
<tr><td>Indonesia</td><td>8.738</td><td>4.643</td><td>2.106</td><td>1.989 sin margen escrito</td></tr>
<tr><td>Malasia</td><td>10.396</td><td>2.473</td><td>6.274</td><td>1.649</td></tr>
<tr><td>Marruecos</td><td>17.753</td><td>12.166</td><td></td><td>5.587</td></tr>
<tr><td>MERCOSUR</td><td>9.832</td><td>6.367</td><td></td><td>3.465</td></tr>
</tbody></table></div>
<p class="note">Fuente: listas anexas al Protocolo, planillas de Siscomex (Brasil). Cada país usa su propio arancel nacional, con distinta cantidad de líneas. Una celda vacía quiere decir que la lista no usa esa categoría. En 1.989 líneas de Indonesia la planilla deja el margen en blanco y no dice si están ofrecidas; en 10 de ellas (partidas 8706 y 8707) el arancel es «(*)», sin explicación. La planilla de Malasia trae además un renglón con arancel 0, sin código ni producto, que no se cuenta aquí.</p>
""" + BUSCA.format(texto="Salen los productos con preferencia de las ocho listas de la Ronda de São Paulo, que todavía no rige, y los de la lista del MERCOSUR aprobada con la adhesión. "
                               "Si un producto no aparece para un país, su lista no le da preferencia o ya no paga arancel: está en la tabla de ese país. "
                               "Los códigos son del Sistema Armonizado 2007 (Marruecos, 2002; la lista de la adhesión, 1996; la planilla de Malasia dice «HS version 2009») y pueden no coincidir con los actuales. "
                               "La partida y la subpartida van en español y, al final, la descripción original de cada lista.", ej="carne, 1507, 4107, soja")),
        script="""<script>
const PAIS = ["República de Corea", "Cuba", "Egipto", "India", "Indonesia", "Malasia", "Marruecos", "MERCOSUR (Paraguay)", "MERCOSUR (Paraguay)"];
window.PRODUCTOS = {archivo: "preferencias.json",
  columnas: ["Código", "Producto", "Quién da la preferencia", "Preferencia"],
  preparar: ([rubros, filas]) => filas.map(f => [f[0], [rubros[f[1]], f[2]].filter(Boolean).join(" › "), f[3], f[4], f[5], f[6] || ""]),
  filtro: {texto: "Mostrar solo lo que otros países le darían al MERCOSUR", prueba: r => r[2] < 7},
  fila: r => [r[0], esc(r[1]), PAIS[r[2]],
    `<b>${r[4]}%</b> ${r[2] === 8 ? "(lista de la adhesión)" : "(todavía no rige)"}<br><span class="chica">Arancel en la lista: ${esc(/^[\\d.]+$/.test(r[3]) ? r[3].replace(".", ",") + "%" : r[3])}${r[5] ? ". " + esc(r[5]) : ""}</span>`]};
</script>""",
        ejemplo="Por ejemplo: norma de origen, certificado, salvaguardia, entrada en vigor",
        nota_busca="Busca en el Acuerdo, el Protocolo de adhesión, la ley paraguaya y los textos de la Ronda de São Paulo (no en las listas de productos).",
        grupos=["Acuerdo y adhesión del MERCOSUR", "Ronda de São Paulo", "Trámite en el Congreso de Paraguay", "Listas de concesiones de la Ronda de São Paulo"],
        descargas=[("Lista del MERCOSUR aprobada con la adhesión (Ley N° 2.323/2003): 128 concesiones", "tablas/mercosur_lista_vigente"),
                   ("Ronda de São Paulo: MERCOSUR", "tablas/ronda_sao_paulo_mercosur"), ("Ronda de São Paulo: República de Corea", "tablas/ronda_sao_paulo_corea"),
                   ("Ronda de São Paulo: Cuba", "tablas/ronda_sao_paulo_cuba"), ("Ronda de São Paulo: Egipto", "tablas/ronda_sao_paulo_egipto"),
                   ("Ronda de São Paulo: India", "tablas/ronda_sao_paulo_india"), ("Ronda de São Paulo: Indonesia", "tablas/ronda_sao_paulo_indonesia"),
                   ("Ronda de São Paulo: Malasia", "tablas/ronda_sao_paulo_malasia"), ("Ronda de São Paulo: Marruecos", "tablas/ronda_sao_paulo_marruecos")],
        nota_docs="Cada documento tiene el enlace a su fuente y dice cómo se comprobó. Ante cualquier duda, vale el original.",
        nota_pdf='Los PDF no se publican aquí: están en el <a href="https://silpy.congreso.gov.py/web/expediente/151911">expediente del Senado</a> y en la <a href="https://treaties.un.org/Pages/showDetails.aspx?objid=08000002800c4e54&amp;clang=_en">colección de tratados de las Naciones Unidas</a>.',
        fuente_pie="Ley N° 2.323/2003 (Justia Paraguay); leyes 17.944 y 19.450 de Uruguay (IMPO); Naciones Unidas, Treaty Series, vol. 1534; expediente S-2603152 del Congreso de Paraguay (SILpy); planillas de Siscomex (Brasil); UNCTAD",
        como="<p>El <b>Acuerdo</b> y el <b>Protocolo de adhesión</b> salen de la <a href=\"https://paraguay.justia.com/nacionales/leyes/ley-2323-dec-3-2003/gdoc\">Ley N° 2.323/2003</a>, que trae el texto completo. "
             "El Acuerdo se comparó palabra por palabra con la <a href=\"https://treaties.un.org/doc/Publication/UNTS/Volume%201534/volume-1534-I-26581-Other.pdf\">edición en español de las Naciones Unidas</a>, y el Protocolo de adhesión, con la "
             "<a href=\"https://www.impo.com.uy/bases/leyes-internacional/17944-2006\">ley de Uruguay</a>.</p>"
             "<p>La <b>lista del MERCOSUR aprobada con la adhesión</b> usa la nomenclatura de 1996. Se armó con la ley de Uruguay y se comparó con la de Paraguay: los 128 aranceles y márgenes son iguales. "
             "Brasil publicó la misma lista pasada a la nomenclatura de 2002 en el <a href=\"https://www.gov.br/mdic/pt-br/arquivos/decreto5106a_04.pdf\">Decreto N° 5.106/2004</a>: 80 de los 98 códigos son iguales y los otros 18 cambiaron, con el mismo arancel y margen. "
             "No encontré en las fuentes revisadas una versión en la NCM actual, y aquí no se convierten los códigos.</p>"
             "<p>El <b>Acta Final</b> y el <b>Protocolo de la Ronda de São Paulo</b> salen del <a href=\"https://silpy.congreso.gov.py/web/expediente/151911\">expediente del Senado</a>. Se compararon con la copia certificada que está en el mismo expediente, y el Protocolo también con la "
             "<a href=\"https://www.impo.com.uy/bases/leyes-internacional/19450-2016\">ley de Uruguay</a>. No encontré en esas fuentes la Decisión Ministerial que acompaña al Acta; los documentos de la UNCTAD piden usuario.</p>"
             "<p>Las <b>ocho listas</b> salen de las <a href=\"https://www.gov.br/siscomex/pt-br/acordos-comerciais/sgpc\">planillas que publica Brasil</a>. La del MERCOSUR se comparó con la copia certificada del expediente: "
             "coinciden el margen de las 9.832 líneas y el arancel de las 6.367 que tienen 20%. Lo que el programa no leyó bien se miró en la imagen. "
             "Las planillas de Egipto y de Marruecos traen una segunda hoja (la de Marruecos, solo con las líneas que tienen 20%), que coincide. Las otras cinco listas no tienen un segundo control. "
             "Los códigos se escriben sin puntos, y en la lista de la India se repuso el cero inicial que la planilla había perdido. Donde la lista no escribe el margen, la celda queda vacía.</p>"
             "<p>La partida y la subpartida en español (columna <code>RUBRO_ES</code>) salen de la NALADISA 2007 y, para Marruecos, de la de 2002. Están para ubicar el producto y no son parte de la lista. Quedan vacías en 19 líneas del capítulo 98 (India, Malasia y Cuba), que la NALADISA 2007 no tiene. <code>ARANCEL_BASE</code> es el arancel que figura en la lista firmada, no el actual.</p>"
             "<p>Las <b>listas de 1988</b> de los demás participantes no están en tabla: se enlaza el tomo de las Naciones Unidas que las reproduce. Pueden haber cambiado después.</p>"
             "<p>Los años de ratificación son los que informa la <a href=\"https://gstp.unctad.org/about\">UNCTAD</a>; el Mensaje N° 360 del Poder Ejecutivo pone 2012 para Cuba y dice que Argentina y Uruguay terminaron sus trámites internos en diciembre de 2016 y noviembre de 2017. "
             "Para Brasil, la UNCTAD pone 2022 y el depósito del 23/01/2023 es el dato de <a href=\"https://www.gov.br/siscomex/pt-br/acordos-comerciais/sgpc\">Siscomex</a>. "
             "La <a href=\"https://eoirs.cancilleria.gob.ar/es/node/4445\">Cancillería argentina</a> dice que el MERCOSUR es miembro del SGPC desde 2006; no encontré la fecha exacta en una fuente oficial.</p>"),
    dict(
        carpeta="efta", sigla="AELC (EFTA)", nombre="MERCOSUR–EFTA", socio="Islandia, Liechtenstein, Noruega y Suiza",
        titulo_linea="De la firma a la entrada en vigor",
        titulo="Acuerdo de Libre Comercio MERCOSUR–EFTA: texto completo en español",
        descripcion="El Acuerdo de Libre Comercio entre el MERCOSUR y los Estados de la AELC (Islandia, Liechtenstein, Noruega y Suiza), "
                    "firmado en 2025, en español: 16 capítulos, anexos y listas.",
        h1="El acuerdo del MERCOSUR con la <em>EFTA</em>, completo y en un solo lugar",
        lead="El texto del Acuerdo de Libre Comercio con Islandia, Liechtenstein, Noruega y Suiza, en la traducción al español que el Poder Ejecutivo envió al Congreso de Paraguay. "
             "Para Paraguay todavía no está vigente: el proyecto de ley que lo aprueba sigue en el Senado (consulta del 01/01/2027).",
        kpis=[("65", "documentos: 16 capítulos, 19 anexos con sus apéndices y 2 actas de entendimiento"),
              ("34", "indicaciones geográficas de Paraguay cuya protección en Suiza y Liechtenstein prevé el Acuerdo"),
              ("Pendiente", "la entrada en vigor para Paraguay")],
        linea=[("02/07/2025", "Terminan las negociaciones.", False),
               ("16/09/2025", "Firma del Acuerdo en Río de Janeiro.", False),
               ("14/08/2026", "El Poder Ejecutivo envía el Acuerdo al Senado paraguayo (Mensaje N° 406, expediente S-2603906).", True),
               ("16/09/2026", "La Comisión de Relaciones Exteriores del Senado dictamina a favor (antes, el 25/08, la de Economía). En diciembre de 2026 sigue sin votarse en el plenario.", True),
               ("01/10/2026", "Entra en vigor para Brasil y para Islandia.", False),
               ("01/11/2026", "Entra en vigor para Uruguay y para Noruega.", False)],
        disposiciones=[
            ("Paraguay", "guarda un original y coordina al MERCOSUR", "Noruega es el depositario. El otro ejemplar original se archiva en Paraguay, que coordina las acciones de los Estados del MERCOSUR.", "Capítulo 16, Artículo 16.6"),
            ("País por país", "cómo entra en vigor", "Rige desde el primer día del tercer mes después de que al menos un Estado de la AELC y uno del MERCOSUR depositen su ratificación; para los demás, desde el tercer mes después de su propio depósito. También se puede aplicar de forma provisional.", "Capítulo 16, Artículo 16.5"),
            ("34", "indicaciones geográficas de Paraguay", "El Acuerdo prevé que Suiza y Liechtenstein protejan 34 nombres paraguayos cuando rija entre ellos y Paraguay. Entre otros, Ñanduti de Itaugua, Caña Paraguaya, Chipa de Coronel Bogado, Carne del Paraguay y Melaza de Caña Paraguaya.", "Anexo XVII, Apéndice, Adjunto I, sección C"),
            ("Maní y azúcar", "trato de Suiza solo para Paraguay", "Suiza libera de arancel el maní para siembra (1202.3000) únicamente a Paraguay. En azúcar de caña (1701.1300 y 1701.1400) le da un trato no menos favorable que el de su Sistema Generalizado de Preferencias, mientras Paraguay sea beneficiario.", "Anexo V, lista de compromisos de Suiza"),
            ("El más bajo", "arancel que se cobra", "Al importar, el MERCOSUR aplica el más bajo entre el arancel de nación más favorecida y el de la lista del Acuerdo.", "Anexo II, Artículo 1, párrafo 4"),
            ("3 años", "para activar las compras públicas", "La cobertura en contratación pública entre Paraguay y la AELC se aplica solo si los Estados de la AELC reciben el consentimiento escrito de Paraguay dentro de los 3 años desde la entrada en vigor. En las licitaciones públicas nacionales de las entidades incluidas, Paraguay podrá dar un margen de preferencia de 20% en el precio, durante 20 años desde la entrada en vigor: a los bienes, si la mano de obra, la materia prima y los insumos de Paraguay suman 40% o más; a las obras y los servicios, si más del 70% del personal del proveedor es de nacionalidad paraguaya.", "Anexo XVIII, Apéndice 10, Sección I-C"),
            ("Aduanas", "dos excepciones para Paraguay", "No se aplica a Paraguay ni a Uruguay la regla que impide exigir agentes de aduanas. La que impide exigir la legalización de facturas y certificados tampoco se aplica a Paraguay, siempre que use sus normas sin discriminar.", "Anexo VI, Artículos 10 y 13, notas 4 y 5")],
        productos=BUSCA.format(texto="Lo que prevé el Acuerdo para cada producto cuando rija para Paraguay. El año cero es el de la entrada en vigor. Los códigos son los de cada país: MERCOSUR (NCM 2025), Islandia, Noruega y Suiza. "
                               "Islandia, Noruega y Suiza anotan casi todos los productos industriales por capítulo o partida, no por código: al buscar un código completo también aparece el capítulo o la partida que lo abarca. "
                               "Las dos últimas cifras cambian de un país a otro: para ver todas las líneas, conviene buscar las seis primeras. "
                               "Si el Acuerdo entra en vigor a mitad de año, el primer cupo se reduce en proporción (Anexos II, IV y V).", ej="1201, maní, azúcar, 0202"),
        script="""<script>
/* Códigos de la EFTA: capítulos enteros («Capítulo 84»), líneas partidas («2304.001x») y partes de una línea («ex2204.2139»). */
const clave = c => c.toLowerCase().replace(/^cap[ií]tulo/, "").replace(/[.\\s]/g, "");
const nivel = c => { const n = clave(c); return n.startsWith("ex") ? "ex: solo la parte de la línea que cumple lo que se indica" :
  n.length === 2 ? "vale para todo el capítulo" : n.length === 4 ? "vale para toda la partida" : n.length === 6 ? "vale para toda la subpartida" : ""; };
window.PRODUCTOS = {archivo: "preferencias.json", columnas: ["Código", "Producto", "Quién da la preferencia", "Qué prevé el Acuerdo"],
  corto: /^\\d\\d$/,
  porCodigo: (v, filas) => {
    const k = v.replace(/[.\\s]/g, "").replace(/^capitulo(\\d{1,2})$/, (x, n) => n.padStart(2, "0"));
    if (!/^(ex)?\\d+[xy]?$/.test(k)) return null;
    if (/^ex|[xy]$/.test(k)) return filas.filter(r => clave(r[0]).startsWith(k));
    const num = r => clave(r[0]).replace(/\\D/g, ""), abarca = r => k.startsWith(num(r)), res = filas.filter(r => abarca(r) || num(r).startsWith(k));
    // Si un país tiene el código completo, no se agregan sus líneas más cortas. Primero va lo que abarca todo lo buscado.
    const exacto = new Set(res.filter(r => num(r) === k).map(r => r[3]));
    return res.filter(r => num(r).length >= k.length || !exacto.has(r[3])).sort((a, b) => abarca(b) - abarca(a));
  },
  fila: r => [r[0] + (nivel(r[0]) ? `<br><span class="chica">${nivel(r[0])}</span>` : ""), esc(r[1]), esc(r[3]), esc(r[4])]};
</script>""",
        ejemplo="Por ejemplo: certificado de origen, acumulación, indicaciones geográficas, contratación pública",
        grupos=["Acuerdo", "Reglas de origen", "Listas arancelarias", "Otros anexos", "Servicios", "Inversiones", "Actas de entendimiento"],
        descargas=[("Anexo II: lo que el MERCOSUR otorga a la AELC (10.504 líneas NCM 2025, con la base arancelaria de Paraguay)", "tablas/anexo_ii_mercosur_otorga_a_la_aelc"),
                   ("Anexo III: lo que Islandia otorga al MERCOSUR (2.415 líneas)", "tablas/anexo_iii_islandia_otorga_al_mercosur"),
                   ("Anexo IV: lo que Noruega otorga al MERCOSUR (1.724 líneas)", "tablas/anexo_iv_noruega_otorga_al_mercosur"),
                   ("Anexo V: lo que Suiza y Liechtenstein otorgan al MERCOSUR (2.094 líneas)", "tablas/anexo_v_suiza_otorga_al_mercosur")],
        nota_docs="Textos en español del expediente del Senado, en versión digital (sin OCR). Cada documento dice cómo se comprobó. Ante cualquier duda, vale el original en inglés.",
        nota_pdf='Los PDF están en el <a href="https://silpy.congreso.gov.py/web/expediente/157989">expediente S-2603906</a> del Congreso (SILpy). '
                 'El texto auténtico está en inglés, en la <a href="https://www.efta.int/trade-relations/free-trade-network/mercosur">AELC (EFTA)</a>. '
                 'Argentina publicó su propia traducción, con otra redacción, en la <a href="https://www.cancilleria.gob.ar/es/politica-exterior/acuerdos-preferenciales-y-de-libre-comercio/tratado-de-libre-comercio-mercosur-efta">Cancillería argentina</a>.',
        fuente_pie="Congreso de Paraguay (SILpy), expediente S-2603906: textos y listas en español; texto auténtico en inglés publicado por Brasil (Siscomex); fechas: AELC (EFTA)",
        como="<p>El Acuerdo se firmó en dos originales en inglés; cada país prepara su traducción para aprobarlo. "
             "Aquí está la que el Poder Ejecutivo envió al <b>Senado paraguayo</b> con el proyecto de ley: 49 documentos en Word y en PDF, con certificación de copia fiel. "
             "Los textos salen del Word, sin OCR, y coinciden palabra por palabra con los PDF. Las cifras se compararon además con el original en inglés.</p>"
             "<p>Las <b>listas arancelarias</b> (Anexos II a V) salen de las planillas Excel del mismo expediente y se compararon línea por línea con las del original en inglés que publica Brasil en <b>Siscomex</b>. "
             "La planilla de Noruega había perdido el cero inicial de los códigos y tenía cuatro porcentajes guardados como fracción; la de Islandia, un código mal escrito, y la de Suiza, dos aranceles sin la coma decimal: "
             "se corrigieron según el original. Las tablas guardan las líneas con categoría de desgravación (sin los títulos de capítulo y partida) y dos de residuos de soja de Noruega (2304.001x y 2304.001y), que en el original traen el arancel con la categoría en blanco. "
             "La planilla en español no trae la descripción de dos líneas de Suiza (ex0806.1029 y 1517.9067): en el original en inglés dicen «other».</p>"
             "<p>En los cuadros de servicios e inversiones, cada fila va en un renglón, con las columnas separadas por una barra vertical. "
             "Las fechas de la línea de tiempo y el estado de vigencia son los que publica la AELC (EFTA).</p>"),
    dict(
        carpeta="ue", sigla="Ley N° 7.634/2026", nombre="MERCOSUR–Unión Europea", socio="Unión Europea",
        titulo_linea="De la firma a la aplicación",
        titulo="Acuerdo Interino de Comercio MERCOSUR–Unión Europea: texto completo y cronogramas",
        descripcion="El Acuerdo Interino de Comercio entre el MERCOSUR y la Unión Europea en español, aprobado por Paraguay por la Ley N° 7.634/2026, "
                    "con los cronogramas de desgravación de ambas partes en tablas.",
        h1="El acuerdo del MERCOSUR con la <em>Unión Europea</em>, completo y en un solo lugar",
        lead="El texto del Acuerdo Interino de Comercio, sus anexos y los cronogramas de desgravación de la Unión Europea y del MERCOSUR, "
             "este último con el arancel de partida de Paraguay. El español es una de sus lenguas auténticas. Paraguay es uno de los dos depositarios.",
        kpis=[("71", "documentos: el preámbulo, 23 capítulos, 45 anexos y 2 cronogramas en tablas"),
              ("2.880", "líneas en las que el arancel de partida de Paraguay es menor que el de Brasil"),
              ("10.000 t", "de azúcar para refinar que Paraguay puede vender a la Unión Europea sin arancel")],
        linea=[("17/01/2026", "Firma del Acuerdo en Asunción.", False),
               ("30/03/2026", "Se promulga y publica la Ley N° 7.634, que lo aprueba en Paraguay (Gaceta Oficial N° 77).", True),
               ("13/04/2026", "El Grupo Mercado Común regula la gestión de los cupos (Resolución GMC N° 03/26).", False),
               ("01/05/2026", "Empieza la aplicación provisional.", True)],
        disposiciones=[
            ("10.000 t", "de azúcar para refinar", "El azúcar de Paraguay para refinar entra libre de arancel hasta 10.000 toneladas por año desde el inicio del Acuerdo.", "Anexo 2-A, sección B, punto 12, letra d)"),
            ("50.000 t", "de biodiésel", "El biodiésel de Paraguay entra libre de arancel hasta 50.000 toneladas por año.", "Anexo 2-A, sección B, punto 23"),
            ("1.500 t", "de carne de cerdo", "Además del cupo del MERCOSUR, Paraguay tiene 1.500 toneladas por año libres de arancel.", "Anexo 2-A, sección B, punto 4, letra b)"),
            ("2 años", "sin subas para 4 líneas", "La Unión Europea no sube los aranceles de 2017 a cuatro productos de Paraguay, entre ellos las preparaciones a base de yerba mate.", "Artículo 2.4, apartado 5"),
            ("10 años", "para eliminar las tasas consulares", "Las formalidades consulares se eliminan en 3 años; Paraguay tiene 10.", "Artículo 2.6, apartado 3 y nota"),
            ("3 años", "para activar las compras públicas", "La cobertura de Paraguay en contratación pública se aplica solo si Paraguay notifica su consentimiento a la Unión Europea en un plazo de 3 años.", "Anexo 12-D, nota"),
            ("8 años", "con otro límite de origen en 17 subpartidas", "Autopartes, guarniciones de fricción, partes de motores de explosión, limpiaparabrisas, cables y partes de asientos de Paraguay pueden llevar hasta 55% de materiales no originarios; el límite general de esas líneas es 50%.", "Anexo 3-B, notas 1 a 6"),
            ("Salvaguardias", "excepción para Paraguay", "Si la Unión Europea aplica una salvaguardia bilateral al MERCOSUR en conjunto, Paraguay queda exento, salvo que la investigación demuestre que sus importaciones también causan el daño. Lo mismo rige para las provisionales y para vehículos.", "Artículos 9.5 y 9.15; Anexo 9-A, artículos 4 y 14"),
            ("6 meses", "de transición en medidas sanitarias", "Si Paraguay identifica dificultades con una medida sanitaria o fitosanitaria propuesta por la Unión Europea, puede pedir consultas sobre condiciones alternativas, asistencia técnica o un período de 6 meses, prorrogable por otros 6.", "Artículo 6.19")],
        productos=BUSCA.format(texto="Los cronogramas del Acuerdo, con el arancel del que parte cada producto. El año cero es el de inicio de la aplicación. "
                               "Los códigos son los de cada lista: NC 2013 en la Unión Europea y NCM 2012 en el MERCOSUR. Si el código cambió, también se encuentra con el de 2026; si el de 2026 no se puede unir con un solo producto, el buscador lo avisa. "
                               "En 2026 los cupos anuales rigen en proporción a los meses que van desde el 1 de mayo (Anexo 2-A, sección A, apartado 9).", ej="0202, stevia, yerba mate, 6109"),
        script="""<script>
window.PRODUCTOS = {archivo: "preferencias.json", columnas: ["Código", "Producto", "Quién da la preferencia", "Arancel de partida", "Qué prevé el cronograma"],
  codigos: r => [r[0], ...r[5]],
  fila: r => [r[0] + (r[5].length ? `<br><span class="chica">2026: ${r[5].slice(0, 5).join(", ")}${r[5].length > 5 ? ` y ${r[5].length - 5} más` : ""}</span>` : ""), esc(r[1]), r[2] ? "Paraguay a la Unión Europea" : "Unión Europea a Paraguay", esc(r[3]), esc(r[4])]};
</script>""",
        ejemplo="Por ejemplo: cupo, yerba mate, prueba de origen, salvaguardia, indicación geográfica",
        grupos=["Acuerdo", "Comercio de mercancías", "Listas arancelarias", "Reglas de origen", "Servicios y establecimiento",
                "Contratación pública", "Propiedad intelectual", "Otros anexos"],
        descargas=[("Apéndice 2-A-1: cronograma de la Unión Europea (9.376 líneas, NC 2013)", "tablas/apendice_2_A_1_cronograma_ue"),
                   ("Apéndice 2-A-2: cronograma del MERCOSUR con el tipo básico de cada país (10.030 líneas, NCM 2012)", "tablas/apendice_2_A_2_cronograma_mercosur"),
                   ("Cronograma de la Unión Europea con los códigos de 2026 (9.791 líneas)", "tablas/cronograma_ue_codigos_2026"),
                   ("Cronograma del MERCOSUR con los códigos de 2026 (10.728 líneas)", "tablas/cronograma_mercosur_codigos_2026")],
        nota_docs="Textos del Diario Oficial de la Unión Europea en español, con texto digital (sin OCR). Ante cualquier duda, vale el original.",
        nota_pdf='El original es el <a href="https://eur-lex.europa.eu/eli/agree_internation/2026/184/oj/spa">Diario Oficial de la Unión Europea L 2026/184</a> del 27/02/2026. La fecha de promulgación de la Ley es la de la Biblioteca y Archivo Central del Congreso (BACN). Paraguay publicó el texto completo con la Ley N° 7.634 en la Gaceta Oficial N° 77 del 30/03/2026, en cuatro partes: <a href="https://www.gacetaoficial.gov.py/index/detalle_publicacion/94963">parte 1</a> (páginas 1 a 900), <a href="https://www.gacetaoficial.gov.py/index/detalle_publicacion/94968">parte 2</a> (901 a 1.800), <a href="https://www.gacetaoficial.gov.py/index/detalle_publicacion/94972">parte 3</a> (1.801 a 2.700) y <a href="https://www.gacetaoficial.gov.py/index/detalle_publicacion/94976">parte 4</a> (2.701 a 3.698).',
        fuente_pie="Diario Oficial de la Unión Europea, L 2026/184 (27/02/2026), en español; Acuerdo Interino de Comercio, versión firmada en español (EU/MERCOSUR/ITA/es); versión en portugués (Siscomex); Ley N° 7.634/2026 (BACN); Resolución GMC N° 03/26",
        como="<p>El español es una de las lenguas auténticas del Acuerdo. Los textos y los dos cronogramas salen del <b>Diario Oficial de la Unión Europea</b>, en su edición digital en español, "
             "y se compararon palabra por palabra con la versión firmada (documentos EU/MERCOSUR/ITA/es). Las notas al pie van al final de cada documento.</p>"
             "<p>Los códigos, los aranceles de partida y las categorías de los <b>cronogramas</b> se compararon además con la versión en portugués que publica Brasil en <b>Siscomex</b>. "
             "Hay dos diferencias, señaladas en la última columna de la tabla del MERCOSUR: en 0102.29.11 el español pone 42 como arancel de partida de Brasil y Paraguay, y el portugués, 2; "
             "y el código 0102.39.11 está impreso con dos cifras de más en el español. Para el adalimumab (Ex 3002.10.39), el arancel de partida de Brasil es 0 en las dos versiones, pero esa casilla está vacía en la Ley N° 7.634; el de Paraguay es 2 en todas.</p>"
             "<p>En el cronograma del MERCOSUR, cada país tiene su propio tipo básico (el arancel desde el que se desgrava) y una categoría común. "
             "Las fechas de firma y de aplicación provisional son las de la Resolución GMC N° 03/26.</p>"
             "<p>Los <b>códigos de 2026</b> salen de las planillas que publica Brasil para <a href=\"https://www.gov.br/siscomex/pt-br/acordos-comerciais/acordo-mercosul-ue/preferencias-tarifarias-na-exportacao-nc\">exportar</a> "
             "e <a href=\"https://www.gov.br/siscomex/pt-br/acordos-comerciais/acordo-mercosul-ue/preferencias-tarifarias-na-importacao-ncm\">importar</a>, que unen cada código actual con el del cronograma. "
             "Son de ayuda, no parte del Acuerdo: cuando la categoría de la planilla no coincide con la del cronograma, la tabla y el buscador muestran las dos. Hay 17 códigos de 2026 que reúnen entre 24 y 365 códigos del cronograma: el buscador lo avisa y la lista completa está en las descargas. En 8541.49.00, una de las dos filas de la planilla no deja leer el código anterior. La planilla del MERCOSUR es la que usa Brasil; el arancel de partida de Paraguay se tomó del cronograma oficial.</p>"),
    dict(
        carpeta="singapur", sigla="Ley N° 7.522/2025", nombre="MERCOSUR–Singapur", socio="Singapur",
        titulo="Acuerdo de Libre Comercio MERCOSUR–Singapur: texto completo y listas",
        descripcion="El Acuerdo de Libre Comercio entre el MERCOSUR y la República de Singapur, con sus capítulos y anexos en español, "
                    "aprobado por Paraguay por la Ley N° 7.522/2025, y el cronograma de cada producto.",
        h1="El acuerdo del MERCOSUR con <em>Singapur</em>, completo y en un solo lugar",
        lead="Los capítulos y anexos del Acuerdo en español, comprobados con la copia del Ministerio de Relaciones Exteriores, y el cronograma de cada producto que importa Paraguay. "
             "Es el primer acuerdo de libre comercio del MERCOSUR con un país del sudeste asiático.",
        kpis=[("07/12/2023", "firmado en Río de Janeiro (Brasil)"),
              ("11/09/2025", "promulgada la Ley N° 7.522, que lo aprueba en Paraguay"),
              ("01/02/2026", "entra en vigor para Paraguay, según el MRE"),
              ("100%", "de los productos libres de arancel al entrar a Singapur, desde el primer día"),
              ("2.627", "productos libres de arancel desde la entrada en vigor; 729 ya partían de un arancel base de 0%"),
              ("7.195", "productos que Paraguay libera en etapas, hasta 2030, 2034, 2036 o 2041; 828 de ellos ya partían de un arancel base de 0%"),
              ("433", "productos excluidos de la rebaja; 77 de ellos tenían un arancel base de 0%")],
        linea=[("07/12/2023", "Firma del Acuerdo en Río de Janeiro.", False),
               ("04/06/2025", "El Senado lo aprueba.", True),
               ("11/08/2025", "La Cámara de Diputados lo aprueba.", True),
               ("11/09/2025", "Se promulga la Ley N° 7.522.", True),
               ("15/09/2025", "La Gaceta Oficial N° 212 publica la Ley.", False),
               ("01/02/2026", "Entra en vigor para Paraguay, según el Ministerio de Relaciones Exteriores.", False)],
        disposiciones=[
            ("Depósito", "Paraguay guarda el Acuerdo", "El Gobierno de la República del Paraguay actúa como depositario del Acuerdo.", "Capítulo 19"),
            ("País por país", "cómo entra en vigor", "Entra en vigor el primer día del segundo mes después de que Singapur y al menos un Estado del MERCOSUR depositen su ratificación; para los demás, el primer día del segundo mes después de su propio depósito.", "Capítulo 19"),
            ("Indicaciones geográficas", "nombres paraguayos incluidos para solicitar protección", "La lista de Paraguay incluye, entre otros, Chipa de Coronel Bogado, Chipa Barrero, Palmito Paraguayo y Naranja de Itapúa; esa parte rige cuando estén protegidos en Paraguay.", "Artículo 15.13 y Anexo 15-A1, nota 4"),
            ("Categoría 0", "arancel cero desde el inicio", "Los bienes de la categoría «0» quedan libres de aranceles desde la entrada en vigor; las categorías 4, 8, 10 y 15 se desgravan en etapas anuales hasta el año indicado; la «X» queda excluida.", "Anexo 2-A"),
            ("Contratación pública", "depende de un aviso de Paraguay", "El Capítulo 13 se aplica entre Paraguay y Singapur solo si Singapur recibe el consentimiento escrito de Paraguay dentro de los tres años posteriores a la entrada en vigor del Acuerdo.", "Apéndice 13-A-3"),
            ("Origen", "posible regla más flexible para Paraguay", "Singapur considerará las solicitudes del MERCOSUR para que Paraguay tenga normas de origen más flexibles: hasta 5 puntos porcentuales más de materiales no originarios, con pedidos hasta 15 años después de la entrada en vigor.", "Capítulo 3, Artículo 3.4(2)"),
            ("Prueba de origen", "certificado o declaración", "Los exportadores del MERCOSUR podrán usar la declaración de origen después de que el MERCOSUR notifique a Singapur que esa opción se aplica en su país; hasta entonces, la prueba es el certificado de origen.", "Capítulo 3, Artículo 3.16, nota 3"),
            ("Inversiones", "artículos que no rigen para Paraguay", "En el anexo de disposiciones adicionales, no se aplican a Paraguay el trato de inversiones ni el de la nación más favorecida; expropiación directa y compensación por pérdidas no se le aplican en los sectores de servicios.", "Anexo 9-A, notas 6, 7, 9 y 10")],
        productos=BUSCA.format(texto="Qué pasa con el arancel que cobra Paraguay a los productos de Singapur. En el otro sentido no hace falta buscar: Singapur deja libres de arancel los 10.813 códigos de su lista desde la entrada en vigor. "
                               "Los códigos son de la NCM 2018. El arancel base es el que cobraba Paraguay el 1/1/2018. Debajo de cada producto, en letra chica, están la partida y la subpartida a las que pertenece.", ej="8471, 3004, chocolate, 8517"),
        script="""<script>
const M = {4: [20,40,60,80,100], 8: [11.1,22.2,33.3,44.4,55.6,66.7,77.8,88.9,100], 10: [9.1,18.2,27.3,36.4,45.5,54.6,63.6,72.7,81.8,90.9,100],
  15: [6.3,12.5,18.8,25,31.3,37.5,43.8,50,56.3,62.5,68.8,75,81.3,87.5,93.8,100]};
const anio = Math.max(2026, new Date().getFullYear());
const que = (c, base) => { const cero = +base === 0;
  if (c === "0") return "<b>Libre de arancel</b> desde el 1/2/2026" + (cero ? "; ya partía de 0%" : ""); if (!M[c]) return "<b>Excluido</b>: sin rebaja";
  if (cero) return "<b>Ya parte de 0%</b>: no hay arancel que rebajar";
  const m = M[c][Math.min(anio - 2026, M[c].length - 1)];
  return m === 100 ? "<b>Libre de arancel</b>" : `<b>Rebaja de ${String(m).replace(".", ",")}%</b> en ${anio}; libre desde el 1/1/${2026 + +c}`; };
window.PRODUCTOS = {archivo: "preferencias.json",
  columnas: ["Código", "Producto", "Arancel base de Paraguay", "Qué rebaja Paraguay"],
  fila: r => { const d = r[1].split(" › "), u = d.pop(); return [r[0], `<b>${esc(u)}</b>${d.length ? `<br><span class="chica">${esc(d.join(" › "))}</span>` : ""}`, `${r[4].replace(".", ",")}%`, `${que(r[3], r[4])}<br><span class="chica">categoría ${r[3]}</span>`]; }};
</script>""",
        ejemplo="Por ejemplo: indicaciones geográficas, contratación pública, servicios, inversiones",
        grupos=["Acuerdo", "Comercio de bienes", "Listas arancelarias", "Reglas de origen", "Inversiones", "Servicios",
                "Contratación pública", "Propiedad intelectual", "Solución de controversias", "Otros anexos"],
        descargas=[("Apéndice 2-A-1: lo que el MERCOSUR otorga a Singapur, con el arancel base de Paraguay (10.255 códigos)", "tablas/apendice_2_A_1_mercosur_otorga_a_singapur"),
                   ("Apéndice 2-A-2: lo que Singapur otorga al MERCOSUR (10.813 códigos, en español e inglés)", "tablas/apendice_2_A_2_singapur_otorga_al_mercosur")],
        nota_docs="Los textos salen de la versión digital en español y se compararon palabra por palabra con la copia escaneada. En los anexos que son tablas, las columnas se separan con una barra. Ante cualquier duda, vale el original.",
        nota_pdf='Los PDF originales no se publican aquí: están en la Consulta de Tratados del Ministerio de Relaciones Exteriores (Ley N° 7.522/2025) y en la Gaceta Oficial N° 212 del 15/09/2025.',
        fuente_pie="Ley N° 7.522/2025; texto: Cancillería de Uruguay, comprobado con la copia del Ministerio de Relaciones Exteriores (Consulta de Tratados); fecha de vigencia: MRE",
        como="<p>El texto en español sale de los PDF digitales que publica la <a href=\"https://www.gub.uy/ministerio-relaciones-exteriores/politicas-y-gestion/acuerdo-libre-comercio-entre-mercosur-republica-singapur\">Cancillería de Uruguay</a>, en el orden del Acuerdo. "
             "El enlace de cada documento lleva a la copia escaneada del <b>Ministerio de Relaciones Exteriores</b> de Paraguay, en la ficha de su Consulta de Tratados sobre este Acuerdo.</p>"
             "<p><b>Control:</b> los 56 capítulos y anexos se compararon palabra por palabra con dos lecturas con OCR de la copia escaneada, que está en el Ministerio de Relaciones Exteriores y en la <a href=\"https://www.cancilleria.gob.ar/es/politica-exterior/acuerdos-preferenciales-y-de-libre-comercio/acuerdo-libre-comercio-mercosur-singapur\">Cancillería argentina</a>. "
             "Donde las lecturas no coincidían, se miró la imagen de la página. No se encontraron diferencias de contenido.</p>"
             "<p>Las <b>listas arancelarias</b> (Apéndices 2-A-1 y 2-A-2) salen de los PDF digitales que publica Brasil en portugués y en inglés. Los 21.068 códigos y sus categorías son iguales en las dos versiones. Los aranceles base también, salvo ocho que no se leen completos en el PDF en inglés: los de cuatro cervezas (S$ 16,00 por litro de alcohol) y cuatro samsu (S$ 8,00 por litro de alcohol) se comprobaron con las versiones en portugués y en español y con el manual de desgravación de Siscomex (sección 6.1). "
             "Las descripciones en español del Apéndice 2-A-1 salen de la Nomenclatura Común del MERCOSUR de 2018, la que usa el Acuerdo: llevan la partida, la subpartida y la descripción del código. Los títulos de partida y subpartida muy largos se acortan con puntos suspensivos. "
             "La Cancillería de Uruguay publica las dos listas en español, con los mismos códigos, aranceles y categorías. Sus descripciones del Apéndice 2-A-1 se compararon con la NCM 2018: 9.182 son iguales, 934 están cortadas y 139 tienen otra redacción. "
             "El Apéndice 2-A-2 lleva esa traducción, que no es oficial según el propio documento, junto al texto en inglés, el idioma que prevalece. En 631 códigos, la traducción y el inglés no dicen lo mismo en un límite, un número, una medida o el tipo de encendido del motor: la columna COMENTARIO de la tabla lo indica. "
             "En la mayoría de ellos, el español deja afuera el valor límite (por ejemplo, «inferior a 5 toneladas») y el inglés lo incluye («not over 5 tons»). Las descripciones se publican tal como están en cada versión.</p>"
             "<p>Las fechas en que cada producto queda libre salen del Anexo 2-A: el año 0 va del 1/2/2026 al 31/12/2026 para Paraguay, y cada rebaja siguiente rige desde el 1 de enero.</p>"
             "<p>El Acuerdo se firmó en inglés. Los textos en español y en portugués se adoptan mediante intercambio de notas diplomáticas; todos son igualmente auténticos y, en caso de divergencia, prevalece el inglés (Capítulo 19).</p>"
             "<p>Dos documentos de la Consulta de Tratados del MRE no se pudieron abrir; comparando con la Gaceta Oficial N° 212 no falta ninguna sección.</p>"),
]


def portada():
    tarjetas = [("ace72", "ACE 72", "MERCOSUR–Colombia", "Texto, preferencias producto por producto, contingentes y uso del acuerdo.", "Texto y preferencias"),
                ("ace35", "ACE 35", "MERCOSUR–Chile", "Texto, 69 protocolos y el régimen de origen con la lista especial de Paraguay.", "Texto y origen"),
                ("ace58", "ACE 58", "MERCOSUR–Perú", "Texto y cronograma de cada producto entre Paraguay y Perú.", "Texto y preferencias"),
                ("ace36", "ACE 36", "MERCOSUR–Bolivia", "Texto, anexos y 34 protocolos, con la vigencia de cada uno para Paraguay.", "Texto"),
                ("ace59", "ACE 59", "MERCOSUR–Colombia, Ecuador y Venezuela", "Texto y las listas en las que participa Paraguay.", "Texto y preferencias"),
                ("ace62", "ACE 62", "MERCOSUR–Cuba", "Texto, anexos y la preferencia de cada producto entre Paraguay y Cuba.", "Texto y preferencias"),
                ("ace54", "ACE 54", "MERCOSUR–México", "Acuerdo marco vigente desde 2006: objetivos y reglas para negociar, sin listas de productos.", "Texto"),
                ("ace55", "ACE 55", "MERCOSUR–México, sector automotor", "Texto y origen. Vigente para Paraguay desde 2011; su apéndice con México está reservado para uso futuro, sin lista de productos.", "Texto"),
                ("ace64", "ACE 64", "Paraguay–Venezuela", "Texto y lista de 47 productos de Paraguay (firmado en 2008; la ALADI no informa su entrada en vigor).", "Texto y lista"),
                ("ace13", "ACE 13", "Argentina–Paraguay, sector automotor", "Texto, 653 productos con su requisito de origen y el cupo de autopartes hasta 2025.", "Texto y lista"),
                ("ace74", "ACE 74", "Brasil–Paraguay, sector automotor", "Texto, 734 productos con su requisito de origen y los cupos de autopartes, autos y maquila.", "Texto y lista"),
                ("ace76", "ACE 76", "MERCOSUR–Panamá", "Acuerdo marco vigente desde 2026 y las preferencias que ya rigen entre Panamá y Paraguay por la ALADI.", "Texto y preferencias"),
                ("ace18", "ACE 18", "MERCOSUR: Argentina, Brasil, Paraguay y Uruguay", "Texto, régimen de origen vigente, requisito de origen de cada producto e índice de 222 protocolos.", "Texto y origen"),
                ("ue", "Unión Europea", "MERCOSUR–Unión Europea", "Acuerdo Interino de Comercio: texto completo y los cronogramas de desgravación en tablas, con el arancel de partida de Paraguay.", "Texto y listas"),
                ("singapur", "Singapur", "MERCOSUR–Singapur", "Texto en español de la Ley N° 7.522/2025, vigente para Paraguay desde el 01/02/2026, y el cronograma de cada producto.", "Texto y listas"),
                ("efta", "EFTA", "MERCOSUR–EFTA", "Texto completo en español y listas de productos del acuerdo con Islandia, Liechtenstein, Noruega y Suiza (firmado en 2025, sin vigencia para Paraguay).", "Texto y listas"),
                ("india", "India", "MERCOSUR–India", "Texto, 5 anexos y la preferencia de cada producto entre Paraguay e India.", "Texto y preferencias"),
                ("israel", "Israel", "MERCOSUR–Israel", "Texto completo en español, las listas de concesiones y los cupos propios de Paraguay.", "Texto y listas"),
                ("palestina", "Palestina", "MERCOSUR–Palestina", "Texto completo en español y listas de concesiones, con los cupos previstos para Paraguay (firmado en 2011, sin vigencia para Paraguay).", "Texto y listas"),
                ("egipto", "Egipto", "MERCOSUR–Egipto", "Texto del Tratado en español y las listas de desgravación con la categoría de Paraguay.", "Texto y listas"),
                ("taiwan", "Taiwán", "Paraguay–Taiwán", "Texto, las ocho Decisiones del Comité Conjunto y el arancel de cada producto.", "Texto y listas"),
                ("sacu", "SACU", "MERCOSUR–Unión Aduanera de África del Sur", "Texto, 7 anexos y la preferencia de cada producto entre Paraguay y la SACU.", "Texto y preferencias"),
                ("aapr38", "AAP.R N° 38", "Paraguay–México", "Texto, régimen de origen, prórrogas y la preferencia de cada producto entre Paraguay y México.", "Texto y preferencias"),
                ("arpar4", "AR.PAR N° 4", "Preferencia Arancelaria Regional", "Los 13 países de la ALADI: textos, porcentajes que Paraguay recibe y da, y los productos que cada país dejó afuera.", "Texto y excepciones"),
                ("aram3", "AR.AM N° 3", "Apertura de mercados en favor de Paraguay", "Los productos paraguayos que cada uno de los otros 12 países de la ALADI libera de aranceles, con sus textos.", "Texto y listas"),
                ("sgpc", "SGPC", "Sistema Global de Preferencias Comerciales", "El acuerdo entre países en desarrollo, el Protocolo de la Ronda de São Paulo (firmado en 2010, todavía sin vigencia) y sus ocho listas.", "Texto y listas")]
    cards = "".join(f'<a class="card" href="{c}/"><div class="n">{n}</div><h3>{t}</h3><p>{d}</p><span class="est">{s}</span></a>'
                    for c, n, t, d, s in tarjetas)
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Textos de los acuerdos comerciales de Paraguay</title>
<meta name="description" content="Los 26 acuerdos comerciales de Paraguay (ALADI, MERCOSUR con la Unión Europea, Singapur, Israel, Egipto, India y otros socios, Paraguay–Taiwán), ordenados, sin duplicados y buscables: texto completo, protocolos, preferencias y régimen de origen.">
<link rel="icon" href="favicon.svg" type="image/svg+xml"><link rel="icon" href="favicon-32.png" sizes="32x32" type="image/png"><link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="canonical" href="{URL}">
<meta property="og:type" content="website">
<meta property="og:locale" content="es_PY">
<meta property="og:title" content="Textos de los acuerdos comerciales de Paraguay">
<meta property="og:description" content="Texto completo, protocolos, preferencias y régimen de origen de los acuerdos de Paraguay, ordenados y buscables.">
<meta property="og:url" content="{URL}">
<meta property="og:image" content="{URL}img/tarjeta_light.png">
<meta name="twitter:card" content="summary_large_image">
<script>(function(){{try{{var x=localStorage.getItem("tema");if(x==="light"||x==="dark")document.documentElement.setAttribute("data-theme",x);}}catch(e){{}}}})();</script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Public+Sans:ital,wght@0,400..700;1,400&display=swap" rel="stylesheet">
<link rel="stylesheet" href="comun.css">
</head>
<body>
<div class="aviso-top">Proyecto independiente. No representa ni cuenta con el respaldo de la ALADI, del MERCOSUR ni de ningún gobierno.</div>
<header>
  <div class="wrap">
    <div class="marca"><span><b>Textos de los acuerdos comerciales de Paraguay</b><br><small>Ordenados, sin duplicados y buscables</small></span></div>
    <h1>Los acuerdos comerciales de Paraguay, <em>completos y en un solo lugar</em></h1>
    <p class="lead">Los 26 acuerdos comerciales de Paraguay y las preferencias del SGP: cada uno con su texto, sus anexos, protocolos y listas, tomados de la fuente oficial (ALADI, Gaceta Oficial y otras) y pasados a texto, con buscadores y lo que tiene de especial para Paraguay.</p>
  </div>
</header>
<main class="wrap">
<h2>Los acuerdos</h2>
<div class="acuerdos">{cards}</div>
<h2>Preferencias sin acuerdo</h2>
<div class="acuerdos"><a class="card" href="sgp/"><div class="n">SGP</div><h3>Sistema Generalizado de Preferencias</h3><p>Qué países le bajan aranceles a Paraguay por decisión propia, cuáles dejaron de hacerlo y cuánto se usó.</p><span class="est">Situación y uso</span></a></div>
<h2>Cuánto de lo que vende Paraguay entraría sin arancel aunque no hubiera acuerdo</h2>
<p>Una preferencia le da ventaja a Paraguay cuando el socio cobra arancel a los demás países. En algunos acuerdos la rebaja avanza por etapas y en otros es fija. El gráfico compara cinco socios de la ALADI: Perú, Ecuador, Colombia, Bolivia y Chile (en Perú, con el arancel de 2025; en los demás, con el de 2026).</p>
{dw("6bAo8", "Ventaja real del acuerdo por socio", 420, 'Datos: <a href="tablas/ventaja_real_por_socio.csv" download>CSV</a> · <a href="tablas/ventaja_real_por_socio.xlsx" download>Excel</a>.')}
<p class="note">Más gráficos en <a href="https://silvia-mov.github.io/graficos/">El comercio exterior de Paraguay en gráficos</a>.</p>
<h2>Cómo se arma cada acuerdo</h2>
<div class="card"><p>Se reúnen los archivos oficiales: los de la <b>ALADI</b> para los acuerdos que se registran allí y, para los demás, los de la Gaceta Oficial, el Congreso y los ministerios de Paraguay y de los socios. Se quitan las copias repetidas y se pasan a texto: con <code>pdftotext</code> los que tienen texto y con OCR (<code>tesseract</code>) los escaneados. Las listas de productos se leen como tablas cuando hace falta para Paraguay. Los PDF originales no se publican aquí; cada página indica la fuente.</p>
<p class="note">Código en <a href="https://github.com/silvia-mov/textos-acuerdos-paraguay">GitHub</a>. Datos de comercio y uso de los acuerdos: <a href="https://silvia-mov.github.io/comercio-exterior-paraguay-acuerdos/">Comercio exterior de Paraguay y acuerdos comerciales</a>.</p></div>
</main>
<footer>
  <div class="wrap">
<p class="opinar">¿Te sirvió? <a href="https://docs.google.com/forms/d/e/1FAIpQLScvZS0MEjtm4eZQuG5_QPY3cTsFqNsOM29HmYQn4VNWbOGXxw/viewform?usp=pp_url&amp;entry.462514542=Textos%20de%20acuerdos" target="_blank" rel="noopener">Calificá esta página</a> · <a href="https://docs.google.com/forms/d/e/1FAIpQLScvZS0MEjtm4eZQuG5_QPY3cTsFqNsOM29HmYQn4VNWbOGXxw/viewform?usp=pp_url&amp;entry.462514542=Textos%20de%20acuerdos&amp;entry.2133594474=Reportar%20un%20error" target="_blank" rel="noopener">Reportá un error</a> · <a href="https://docs.google.com/forms/d/e/1FAIpQLScvZS0MEjtm4eZQuG5_QPY3cTsFqNsOM29HmYQn4VNWbOGXxw/viewform?usp=pp_url&amp;entry.462514542=Textos%20de%20acuerdos&amp;entry.2133594474=Dejar%20un%20comentario" target="_blank" rel="noopener">Dejá un comentario</a> (anónimo).</p>
Fuentes: textos oficiales de la ALADI, la Gaceta Oficial y otros organismos; cada página indica la suya. Código con licencia MIT en <a href="https://github.com/silvia-mov/textos-acuerdos-paraguay">GitHub</a>. Proyecto independiente: no representa ni cuenta con el respaldo de la ALADI, del MERCOSUR ni de ningún gobierno. Más proyectos en <a href="https://silvia-mov.github.io/">silvia-mov.github.io</a>.</div>
  <div class="wrap cita" style="margin-top:8px">Cómo citar: Ortiz Valenzano, S. M. (2026). <i>Textos de los acuerdos comerciales de Paraguay</i>. Zenodo. <a href="https://doi.org/10.5281/zenodo.24783044">https://doi.org/10.5281/zenodo.24783044</a></div>
  <div class="flag" style="margin-top:14px;text-align:center"><a href="https://info.flagcounter.com/E3Xa"><picture><source media="(prefers-color-scheme: dark)" srcset="https://s05.flagcounter.com/count2/E3Xa/bg_1D1A1B/txt_F6F1F1/border_3D3738/columns_3/maxflags_15/viewers_0/labels_1/pageviews_1/flags_0/percent_0/"><img src="https://s05.flagcounter.com/count2/E3Xa/bg_FCF9F9/txt_3A3536/border_E8DFE0/columns_3/maxflags_15/viewers_0/labels_1/pageviews_1/flags_0/percent_0/" alt="Visitas por país (Flag Counter)" loading="lazy" style="max-width:100%;height:auto;border:0"></picture></a></div>
</footer>
<script src="tema.js"></script>
</body>
</html>
"""


def kpi_ace72():
    p = DOCS / "ace72" / "index.html"
    h = p.read_text(encoding="utf-8")
    import re
    v, l = kpi_uso("CO", "Colombia")
    h = re.sub(r'<div class="kpi"><div class="v">[^<]*</div><div class="l">(documentos, elegidos entre[^<]*|de lo que Paraguay exportó a Colombia[^<]*)</div></div>',
               f'<div class="kpi"><div class="v">{v}</div><div class="l">{l}</div></div>', h)
    p.write_text(h, encoding="utf-8")


def grafico_ace72():
    p = DOCS / "ace72" / "index.html"
    h = p.read_text(encoding="utf-8")
    h = re.sub(r"<!-- grafico -->.*?<!-- /grafico -->\n\n", "", h, flags=re.S)
    i = h.index("<h2>Disposiciones especiales para Paraguay")
    p.write_text(h[:i] + "<!-- grafico -->\n" + grafico("ace72") + "<!-- /grafico -->\n\n" + h[i:], encoding="utf-8")


def uso_ace72():
    p = DOCS / "ace72" / "index.html"
    h = p.read_text(encoding="utf-8")
    i = h.index("<h2>Cuánto de lo que Paraguay vende")
    j = h.index("</p>", h.index('<p class="note">', i)) + 4
    nuevo = (uso.seccion("CO", "Colombia", 2019, 
                         texto_extra=" El acuerdo rige entre Paraguay y Colombia desde el 29/01/2019; el cambio de 2019 se compara con 2018, "
                                     "cuando regía el ACE 59.")
             + '\n<p class="note">' + uso.NOTA + " Las importaciones desde Colombia con el ACE 72 fueron USD 27,8 millones FOB en 2025.</p>")
    p.write_text(h[:i] + nuevo + h[j:], encoding="utf-8")


def grafico_cupo(d, g, cupo, titulo, unidad_cupo):
    """Barras apiladas por año (con ACE 72 / sin acuerdo) y una línea con el cupo: lo vendido frente a la referencia."""
    x = d[d.CONTINGENTE == g].set_index("AÑO")
    anios = list(x.index)
    con = x.CON_ACE72_T
    sin, sd = x.SIN_ACUERDO_T, x.OTRO_O_SIN_DATO_T
    bruto = max(max(cupo(a) for a in anios), (con + sin + sd).max()) * 1.12
    paso = next(p for p in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 2500, 5000) if bruto / p <= 4)
    tope = paso * -(-bruto // paso)
    W, H, iz, ab, ar = 440, 220, 44, 24, 16
    ancho = (W - iz - 10) / len(anios)
    y = lambda v: ar + (H - ar - ab) * (1 - v / tope)
    partes = []
    for k in [paso * n for n in range(int(tope // paso) + 1)]:            # líneas guía suaves, en números redondos
        partes.append(f'<line x1="{iz}" x2="{W - 10}" y1="{y(k):.1f}" y2="{y(k):.1f}" stroke="var(--line)"/>'
                      f'<text x="{iz - 6}" y="{y(k) + 4:.1f}" text-anchor="end" font-size="12" fill="var(--text2)">{uso.num(k, 0)}</text>')
    for i, a in enumerate(anios):
        x0 = iz + i * ancho + ancho * 0.22
        w = ancho * 0.56
        c, s, o = float(con[a]), float(sin[a]), float(sd[a])
        if o:
            partes.append(f'<rect x="{x0:.1f}" y="{y(c + s + o):.1f}" width="{w:.1f}" height="{y(c + s) - y(c + s + o):.1f}" fill="var(--text2)" rx="2"><title>{a}: {uso.num(o, 0)} t sin el dato del acuerdo</title></rect>')
        if s:
            partes.append(f'<rect x="{x0:.1f}" y="{y(c + s):.1f}" width="{w:.1f}" height="{y(c) - y(c + s):.1f}" fill="var(--s4)" rx="2"><title>{a}: {uso.num(s, 0)} t sin acuerdo</title></rect>')
        if c:
            partes.append(f'<rect x="{x0:.1f}" y="{y(c):.1f}" width="{w:.1f}" height="{y(0) - y(c):.1f}" fill="var(--s3)" rx="2"><title>{a}: {uso.num(c, 0)} t con el ACE 72</title></rect>')
        tot = c + s + o
        if tot or max(cupo(b) for b in anios) / tope > 0.1:      # el 0 no se escribe si taparía la línea del cupo
            partes.append(f'<text x="{x0 + w / 2:.1f}" y="{y(tot) - 5:.1f}" text-anchor="middle" font-size="12.5" font-weight="{700 if tot else 400}" fill="var({"--text" if tot else "--text2"})">{uso.num(tot, 0)}</text>')
        partes.append(f'<text x="{x0 + w / 2:.1f}" y="{H - 8}" text-anchor="middle" font-size="12" fill="var(--text2)">{str(a)[2:] if W < 500 else a}{"*" if a == uso.PARCIAL else ""}</text>')
    pts = " ".join(f"{iz + i * ancho + ancho / 2:.1f},{y(cupo(a)):.1f}" for i, a in enumerate(anios))
    partes.append(f'<polyline points="{pts}" fill="none" stroke="var(--text)" stroke-width="2" stroke-dasharray="6 4"/>')
    partes.append(f'<text x="{iz + ancho * 0.2:.1f}" y="{y(cupo(anios[0])) - 8:.1f}" text-anchor="start" font-size="13" font-weight="700" fill="var(--text)">cupo: {unidad_cupo}</text>')
    return (f'<figure class="graf"><figcaption>{titulo}</figcaption><svg viewBox="0 0 {W} {H}" role="img" aria-label="{e(titulo)}">'
            + "".join(partes) + "</svg></figure>")


def contingentes_ace72():
    """Contingentes del ACE 72 y lo que vendió Paraguay (datos de la DNIT, python/contingentes_ace72.py)."""
    d = pd.read_csv(DOCS / "ace72/tablas/contingentes_ventas_paraguay.csv")
    G = ["Carne bovina deshuesada, despojos, carne salada y tripas", "Leche y nata en polvo",
         "Preparaciones y conservas de carne", "Leche maternizada"]
    t = lambda x: uso.num(x, 0)
    def tot(g):
        x = d[d.CONTINGENTE == g]
        return float(x.CON_ACE72_T.sum()), float(x.SIN_ACUERDO_T.sum()), float(x.OTRO_O_SIN_DATO_T.sum())
    cc, cs, cd = tot(G[0]); ct = cc + cs + cd; pt = sum(tot(G[2]))
    tarjetas = [
        (f"{uso.num(100 * cc / ct, 0)}%", "Carne bovina deshuesada, despojos, carne salada y tripas",
         f"Vendió {t(ct)} t a Colombia entre 2019 y 2026: {t(cc)} t declaradas con el acuerdo, {t(cs)} t sin acuerdo y {t(cd)} t sin ese dato.",
         "Cupo de 3.299 t, con 2% más por año (unas 3.789 t en 2026), compartido con todo el MERCOSUR. Fuera del cupo, preferencia fija: 25% para la carne y los despojos; 14,3% para las tripas y estómagos (partida 0504)."),
        ("100%", "Preparaciones y conservas de carne",
         f"Vendió {t(pt)} t entre 2022 y 2026, todas declaradas con el acuerdo. Cada año fue más que el cupo.",
         "Cupo de 4.538 kg por año, solo para Paraguay. Lo que pasa del cupo entra con 70% de preferencia fija."),
        ("—", "Cortes finos de carne bovina",
         "No tienen código propio en la NCM: se cuentan con la carne deshuesada.",
         "Cupo de 5.294 t para todo el MERCOSUR, pero son categoría C: 100% desde 2018, así que el cupo ya no limita."),
        (f"{t(sum(tot(G[1])))} t", "Leche en polvo y leche maternizada",
         f"Vendió {t(sum(tot(G[1])))} t de leche en polvo en 2026, sin declarar el acuerdo, y nada de leche maternizada entre 2019 y 2026.",
         "Leche y nata de la partida 0402 (en polvo, concentradas o azucaradas): 303 t por año en conjunto, solo Paraguay, sin rebaja fuera del cupo. Leche maternizada (1901.10.10): 300 t para todo el MERCOSUR en categoría A y el resto en categoría C, las dos en 100% desde 2018.")]
    cards = "".join(f'<div class="card"><div class="v">{v}</div><h3>{h}</h3><p>{p}</p><div class="src">{s}</div></div>'
                    for v, h, p, s in tarjetas)
    cupo_carne = lambda a: 3299 * 1.02 ** (a - 2019)
    graf1 = grafico_cupo(d, G[0], cupo_carne, "Carne bovina, despojos y tripas vendidos a Colombia (toneladas)", "unas 3.800 t")
    graf2 = grafico_cupo(d, G[2], lambda a: 4.538, "Conservas de carne vendidas a Colombia (toneladas)", "4,5 t")
    ley = ('<div class="ley"><span><i style="background:var(--s3)"></i>Con el ACE 72</span><span><i style="background:var(--s4)"></i>Sin acuerdo</span><span><i style="background:var(--text2)"></i>Sin el dato</span>'
           '<span><i style="background:none;border-top:2px dashed var(--text);border-radius:0;height:0;width:18px;vertical-align:3px"></i>Cupo</span></div>')
    html_ = ('<h2>Los contingentes: el cupo y lo que vendió Paraguay</h2>\n'
             '<p>Colombia da a Paraguay rebaja total para una cantidad fija por año (Paraguay no da contingentes a Colombia). '
             f'Lo vendido de carne quedó cada año por debajo del cupo de todo el MERCOSUR, y el {uso.num(100 * cs / ct, 0)}% salió sin declarar ningún acuerdo. '
             'Las conservas de carne salieron declaradas con el acuerdo, en cantidades mayores que el cupo. Estos datos no muestran cuánto del cupo se usó al llegar a Colombia.</p>\n'
             f'<div class="disp dos">{cards}</div>\n'
             f'<div class="card">{ley}<div class="grafs">{graf1}{graf2}</div>'
             '<p class="note">* Enero a noviembre. Toneladas netas de los despachos de exportación definitivos de la DNIT con destino a Colombia, '
             'según el acuerdo que declaró el exportador (en 2025, 28 t de despojos figuran sin ese dato). Solo datos de Paraguay: la DNIT no muestra cuánto del cupo asignó Colombia '
             'a cada despacho ni lo que usaron los otros países del MERCOSUR. Carne: NCM 0201.30, 0202.30, 0206.10, 0206.21, 0206.22, 0206.29, 0210.20 '
             'y 0504.00 (la partida 0504 incluye tripas de otras especies). Conservas: 1602.10, 1602.49, 1602.50 y 1602.90. Leche en polvo: 0402. '
             'Leche maternizada: 1901.10. Cupos: Anexo II, Apéndice 3.3 (el de carne, calculado con el 2% anual). Datos: '
             '<a href="tablas/contingentes_ventas_paraguay.csv" download>CSV</a> · <a href="tablas/contingentes_ventas_paraguay.xlsx" download>Excel</a>.</p></div>\n\n')
    p = DOCS / "ace72" / "index.html"
    h = p.read_text(encoding="utf-8")
    i = h.index("<h2>Los contingentes")
    j = h.index("<h2>Cuánto de lo que Paraguay vende")
    p.write_text(h[:i] + html_ + h[j:], encoding="utf-8")


def bilaterales_ace72():
    p = DOCS / "ace72" / "index.html"
    h = p.read_text(encoding="utf-8")
    ini, fin = "<!-- bilaterales -->", "<!-- /bilaterales -->"
    if ini in h:
        h = h[:h.index(ini)] + h[h.index(fin) + len(fin):].lstrip("\n")
    sec = ini + "\n" + bilaterales("ace72_colombia", "Colombia", "ace72") + "\n" + fin + "\n\n"
    i = h.index("<h2>Qué dice el Acuerdo")
    p.write_text(h[:i] + sec + h[i:], encoding="utf-8")


def aranceles_ace72():
    p = DOCS / "ace72" / "index.html"
    h = p.read_text(encoding="utf-8")
    ini, fin = "<!-- aranceles -->", "<!-- /aranceles -->"
    if ini in h:
        h = h[:h.index(ini)] + h[h.index(fin) + len(fin):].lstrip("\n")
    sec = ini + "\n" + aranceles.seccion("colombia", "Colombia", "ace72", DOCS,
        "El arancel general de Colombia promedia 6,7% y la mitad de los productos entra libre para todos. Los promedios más altos están en las "
        "prendas (40%), los lácteos (38%) y la carne (33%). El arancel aplicado es de 2026 y usa los códigos del Sistema Armonizado de 2022; "
        "el techo consolidado usa los de 2017. En algunos códigos el alcance cambió entre las dos ediciones, así que las dos cifras pueden no "
        "ser de los mismos productos.", lambda a, b: {i: t for i, t in tarjetas_peru(a, b).items() if i < 2}) + "\n" + fin + "\n\n"
    i = h.index("<!-- bilaterales -->")
    p.write_text(h[:i] + sec + h[i:], encoding="utf-8")


LINEA_ACE72 = [
    ("18/10/2004", "El MERCOSUR firma con Colombia, Ecuador y Venezuela el ACE 59, antecedente del ACE 72.", False),
    ("21/07/2017", "Firma del ACE 72 en Mendoza (se depositó en la ALADI el 04/10/2017).", False),
    ("20/12/2017", "Entra en vigor entre Colombia y Argentina.", False),
    ("20/12/2017", "Entra en vigor entre Colombia y Brasil.", False),
    ("01/01/2018", "Todas las categorías llegan al 100% (en diciembre de 2017, las categorías B, C, D y E daban 92%, 93%, 94% y 95%).", False),
    ("11/06/2018", "Entra en vigor entre Colombia y Uruguay.", False),
    ("23/07/2018", "Se firma el Primer Protocolo Adicional, sobre servicios (sin vigor, según la ALADI).", False),
    ("14/01/2019", "Decreto N° 1113: Paraguay incorpora el Acuerdo a su ordenamiento jurídico.", True),
    ("29/01/2019", "Entra en vigor entre Colombia y Paraguay. Las categorías A a E ya daban 100%. Colombia aplica el Acuerdo de forma provisional.", True),
    ("04/09/2019", "Primera reunión de la Comisión Administradora del ACE 72, en Bogotá.", False),
    ("19/08/2020", "Decreto N° 3959: Paraguay mantiene también el ACE 59 con Colombia hasta que se cumplan los artículos 39 y 43 del ACE 72, y acepta los certificados de origen de los dos.", True),
    ("07/07/2021", "Acta de Rectificación (fórmula del contenido regional en los acuerdos automotores).", False),
    ("01/12/2021", "Segunda reunión de la Comisión Administradora del ACE 72.", False),
    ("29/04/2022", "Se firman los Protocolos Segundo (Brasil–Colombia) y Tercero (Argentina–Colombia), sobre el certificado de origen. Paraguay no participa.", False),
    ("28/07/2022", "Se firma el Cuarto Protocolo Adicional (zonas francas, Brasil–Colombia). Paraguay no participa.", False),
    ("17/07/2023", "Empieza la aplicación provisional del Segundo Protocolo Adicional (Brasil–Colombia).", False),
    ("26/10/2023", "Entra en vigor el Cuarto Protocolo Adicional (Brasil–Colombia).", False),
    ("30/09/2024", "Colombia denuncia el Apéndice 5.1 (automotor Brasil–Colombia).", False),
    ("06/11/2025", "Declaración de cancilleres (Brasil y Colombia): se suspenden por un año, desde el 09/09/2025, los efectos de la denuncia del Apéndice 5.1.", False),
    ("11/06/2026", "Colombia deposita en la ALADI la revocatoria de la denuncia del Apéndice 5.1 (nota del 29/05/2026).", False)]


def linea_ace72():
    """Línea de tiempo y lista de documentos (python/ace72_revision.py deja los datos en indice.json)."""
    p = DOCS / "ace72" / "index.html"
    h = p.read_text(encoding="utf-8")
    i, j = h.index('<div class="tlx">'), h.index("</table></details>") + len("</table></details>")
    assert i < j
    h = h[:i] + linea_svg.svg(LINEA_ACE72, "Colombia") + linea_svg.tabla(LINEA_ACE72) + h[j:]
    d = pd.DataFrame(json.loads((DOCS / "ace72" / "indice.json").read_text(encoding="utf-8"))).rename(columns=str.upper)
    d["LISTA"] = d.TABLA.map({True: "sí", False: ""})
    d["SINTESIS"] = d["LECTURA"] = ""
    lista = documentos_ace59(["Acuerdo", "Rectificaciones y protocolos", "Normas de Paraguay", "Contingentes", "Guías de otros países"], d)
    i, j = h.index('<div id="docs">'), h.index("<h2>Cómo se armó</h2>")
    p.write_text(h[:i] + f'<div id="docs">\n{lista}\n</div>\n\n' + h[j:], encoding="utf-8")


def main():
    kpi_ace72()
    linea_ace72()
    uso_ace72()
    grafico_ace72()
    bilaterales_ace72()
    aranceles_ace72()
    contingentes_ace72()
    print("JSON de productos:", productos_json())
    for a in ACUERDOS:
        if a["carpeta"] == "ace58":
            c = cifras_ace58()
            a |= {k: con_cifras(a[k], c) for k in ("disposiciones", "productos", "nota_busca", "como")}
        (DOCS / a["carpeta"] / "index.html").write_text(pagina(a), encoding="utf-8")
    (DOCS / "index.html").write_text(portada(), encoding="utf-8")
    urls = [URL] + [f"{URL}{c}/" for c in ["ace72", "ace35", "ace58", "ace36", "ace59", "ace62", "ace54", "ace55", "ace64", "ace18", "ace13", "ace74", "ace76", "sacu", "taiwan", "egipto", "israel", "palestina", "india", "efta", "ue", "singapur", "aapr38", "arpar4", "aram3", "sgpc", "sgp"]]
    (DOCS / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
                                      "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    (DOCS / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {URL}sitemap.xml\n", encoding="utf-8")
    print("páginas listas")


if __name__ == "__main__":
    main()

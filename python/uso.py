"""Tabla de uso del acuerdo para cada página: exportaciones de Paraguay al socio y cuánto salió declarado con un acuerdo, con la
variación respecto del año anterior. Datos: exportaciones_por_pais.csv del repositorio comercio-exterior-paraguay-acuerdos
(despachos definitivos de la DNIT, FOB, 2011 en adelante; el último año es parcial)."""
from pathlib import Path

import pandas as pd

DATOS = Path(__file__).resolve().parent / "datos" / "utilizacion_por_socio.csv"
PARCIAL = 2026          # año con datos parciales (enero a noviembre)


def num(x, d=1):
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct_uso(p):
    """Porcentaje sin decimales; con uno si el redondeo daría 0% y hubo algún uso."""
    return num(p, 1 if 0 < p < 0.5 else 0)


def flecha(v, unidad, chico=False):
    """Cambio con flecha. Con chico=True, los cambios de menos de medio punto se muestran con un decimal."""
    if v is None:
        return '<span class="chica">—</span>'
    if chico and 0.05 <= abs(v) < 0.5:
        s, c = ("▲", "var(--s1)") if v > 0 else ("▼", "var(--s3)")
        return f'<span style="color:{c};font-weight:700">{s}</span> {num(abs(v), 1)} {unidad}'
    if abs(v) < 0.5:
        return f'<span class="chica">= {num(abs(v), 0)}{'' if unidad == '%' else ' '}{unidad}</span>'
    s, c = ("▲", "var(--s1)") if v > 0 else ("▼", "var(--s3)")
    return f'<span style="color:{c};font-weight:700">{s}</span> {num(abs(v), 0)}{'' if unidad == '%' else ' '}{unidad}'


def serie(codigo, desde, hasta=9999):
    d = pd.read_csv(DATOS)
    s = d[d.CODIGO_PAIS == codigo].sort_values("AÑO").set_index("AÑO")
    return s, [a for a in s.index if desde <= a <= hasta]


def tabla(codigo, socio, desde, hasta=9999):
    """HTML de la tabla y un resumen (último año completo)."""
    s, anios = serie(codigo, desde, hasta)
    filas = []
    for a in anios:
        r = s.loc[a]
        exp, con = r.DNIT_EXPORTADO_USD / 1e6, r.DNIT_CON_ACUERDO_USD / 1e6
        pct = 100 * con / exp if exp else 0
        ve = vp = None
        if a - 1 in s.index and a != PARCIAL:
            p = s.loc[a - 1]
            pe = p.DNIT_EXPORTADO_USD / 1e6
            ve = 100 * (exp - pe) / pe if pe else None
            vp = pct - 100 * p.DNIT_CON_ACUERDO_USD / p.DNIT_EXPORTADO_USD if p.DNIT_EXPORTADO_USD else None
        filas.append(f"<tr><td>{a}{'*' if a == PARCIAL else ''}</td><td>{num(exp)}</td><td>{flecha(ve, '%')}</td>"
                     f"<td>{num(con)}</td><td>{pct_uso(pct)}%</td><td>{flecha(vp, 'pts.', 0 < pct < 0.5 or (vp is not None and 0 < pct - vp < 0.5))}</td></tr>")
    return (f'<div class="tw"><table class="num"><thead><tr><th>Año</th><th>Exportado a {socio}<br>(mill. USD)</th><th>Cambio</th>'
            f'<th>Con acuerdo<br>(mill. USD)</th><th>% con acuerdo</th><th>Cambio</th></tr></thead><tbody>'
            + "".join(filas) + "</tbody></table></div>")


def resumen(codigo, desde):
    s, anios = serie(codigo, desde)
    ult = max(a for a in anios if a != PARCIAL)
    r = s.loc[ult]
    return ult, r.DNIT_EXPORTADO_USD / 1e6, 100 * r.DNIT_CON_ACUERDO_USD / r.DNIT_EXPORTADO_USD


NOTA = ("Solo mercadería de origen paraguayo: no cuenta lo que se reexporta. Cambio: frente al año anterior. * Enero a noviembre: no se compara con el año anterior, que está completo. FOB, despachos definitivos de la DNIT; "
        "▲ sube, ▼ baja; el cambio del porcentaje se mide en puntos. «Con acuerdo»: exportaciones en las que se declaró en Paraguay algún acuerdo "
        "comercial con ese socio; no muestra el arancel que se cobró al llegar. Datos y método: <a href=\"https://silvia-mov.github.io/comercio-exterior-paraguay-acuerdos/\">"
        "Comercio exterior de Paraguay y acuerdos comerciales</a>. Una parte de lo que sale sin acuerdo puede no tener rebaja o no "
        "cumplir las reglas de origen.")


def seccion(codigo, socio, desde, titulo=None, hasta=9999, texto_extra=""):
    ult, exp, pct = resumen(codigo, desde) if hasta == 9999 else (None, None, None)
    t = titulo or f"Cuánto de lo que Paraguay vende a {socio} sale con un acuerdo"
    intro = (f"<p>En {ult}, Paraguay exportó a {socio} USD {num(exp)} millones de mercadería de origen paraguayo, según los despachos de la DNIT, y el "
             f"<b>{pct_uso(pct)}%</b> salió declarado con un acuerdo comercial.{texto_extra}</p>") if ult else f"<p>{texto_extra}</p>"
    return f"<h2>{t}</h2>\n{intro}\n{tabla(codigo, socio, desde, hasta)}"

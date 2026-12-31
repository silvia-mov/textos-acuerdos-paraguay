"""Línea de tiempo horizontal, a escala real, con una fila por país (Paraguay, los demás y el acuerdo en común).
Lee la lista `linea` de cada acuerdo: [(fecha, texto, es_paraguay)]. La lista completa se muestra además como tabla."""
import re
from datetime import date
from html import escape as e

HOY = date(2026, 12, 31)
PAISES = ["Argentina", "Brasil", "Uruguay"]


def fecha(f):
    """dd/mm/aaaa, aaaa o 'aaaa y aaaa' → date (mitad de año si solo hay año); None si no es fecha."""
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", f.strip())
    if m:
        return date(int(m[3]), int(m[2]), int(m[1]))
    m = re.match(r"(\d{4})", f.strip())
    return date(int(m[1]), 7, 1) if m else None


def fila(texto, py, socio):
    if py:
        return "Paraguay"
    for p in PAISES:
        if re.search(rf"\b(entre|de|con|para|y)\s+{p}\b|^{p}\b", texto):
            return p
    if re.search(r"Firma del MERCOSUR", texto):
        return "MERCOSUR"
    if socio and re.search(r"Firma de la " + re.escape(socio.replace("la ", "")), texto):
        return socio[0].upper() + socio[1:]
    return "Acuerdo"


def corta(t):
    """Etiqueta breve para el gráfico; el texto completo queda en la tabla."""
    r = [(r"Comisión Administradora del ACE 72", "Reunión"), (r"Declaración de cancilleres", "Suspensión"), (r"empieza a regir el ACE 72", "Colombia: ACE 72"), (r"Terminan las negociaciones", "Fin de la negociación"), (r"Acuerdo Marco", "Acuerdo Marco"), (r"^Protocolo de Adecuación", "Protocolo de Adecuación"),
         (r"Entendimiento", "Entendimiento"), (r"Acta con los Anexos", "Acta y anexos"), (r"Acta de Rectificación", "Acta de rectificación"),
         (r"ACE 59, antecedente", "ACE 59"), (r"Primer Protocolo Adicional al Acuerdo con la India", "Protocolo Adicional"), (r"Protocolo Adicional|Protocolos Segundo", "Protocolos"), (r"Primeras ventas", "Primeras ventas"),
         (r"Grupo Mercado Común", "Res. GMC"), (r"Gaceta", "Gaceta"), (r"Mensaje|envía", "Mensaje al Senado"),
         (r"Senado paraguayo|El Senado|Senado lo", "Senado"), (r"Comisión", "Dictamen"), (r"Diputados", "Diputados"),
         (r"aplicación provisional", "Aplicación provisional")]
    m = re.search(r"Ley N° ([\d.]+)", t)
    if re.search(r"promulga", t):
        return f"Ley {m[1]}" if m else "Promulgación"
    for p, s in r:
        if re.search(p, t):
            return s
    m2 = re.search(r"Decreto N° ([\d.]+)", t)
    if m2 and not re.search(r"vigor", t):
        return f"Decreto {m2[1]}"
    if re.search(r"sanciona", t):
        return "Sanción"
    m = re.search(r"Decisi\w+ N° ([\d, y]+?)(?:\s|\(|$|:)", t)
    if m:
        return "Decisión " + m[1].strip().rstrip(",")
    m = re.search(r"Protocolos? (\d+)(?: \(\w+\))?(?: y (\d+))?", t)
    if m:
        return "Prot. " + m[1] + (f" y {m[2]}" if m[2] else "")
    if re.search(r"[Ff]irma", t):
        return "Firma"
    if re.search(r"vigor|\b[Rr]igen?\b|Empiezan las preferencias", t):
        return "Vigencia"
    m = re.search(r"[Cc]ategor\w+ (\w)\b.*100%", t)
    if m:
        return f"Cat. {m[1]} al 100%"
    if "100%" in t:
        return "100%"
    return " ".join(t.split()[:2]).rstrip(":")


def svg(linea, socio="", leyenda="Barra clara: antes de regir · barra oscura: vigente hasta hoy", vigencia=True):
    """vigencia=False: sin barra oscura, para cuando lo principal de la página todavía no rige."""
    ev = [(fecha(f), f, t, py) for f, t, py in linea]
    ev = [x for x in ev if x[0]]
    if not ev:
        return ""
    a0 = min(d for d, *_ in ev).year
    a1 = max(max(d for d, *_ in ev).year, HOY.year) + 1
    W, X0, X1 = 860, 120, 845
    X = lambda d: X0 + (d.toordinal() - date(a0, 1, 1).toordinal()) / (date(a1, 1, 1).toordinal() - date(a0, 1, 1).toordinal()) * (X1 - X0)
    orden = ["Acuerdo", "MERCOSUR"]
    filas = {}
    for d, f, t, py in ev:
        filas.setdefault(fila(t, py, socio), []).append((d, f, t, py))
    nombres = [n for n in orden if n in filas] + [n for n in filas if n not in orden and n != "Paraguay"]
    nombres = (["Paraguay"] if "Paraguay" in filas else []) + nombres
    # vigencia común (fila Acuerdo) se aplica a las filas sin vigencia propia
    def vig(lst):
        v = [d for d, f, t, py in lst if corta(t) in ("Vigencia", "Aplicación provisional") and "Decisi" not in t and "Protocolo" not in t]
        return min(v) if v else None
    comun = vig(filas.get("Acuerdo", []))
    fin = X(HOY) if max(d for d, *_ in ev) > HOY else X1  # con fechas futuras, la barra oscura termina hoy
    s, y = [], 14
    for n in nombres:
        lst = sorted(filas[n])
        # etiquetas en niveles para que no se pisen
        niveles = {}
        pos = []
        for d, f, t, py in lst:
            lab = corta(t); w = len(lab) * 6.3 + 8; x = min(max(X(d), X0 - 10 + w / 2), W - w / 2)
            for k in (-1, 1, -2, 2, -3, 3, -4, 4):
                if all(abs(x - xx) > (w + ww) / 2 for xx, ww in niveles.get(k, [])):
                    niveles.setdefault(k, []).append((x, w)); pos.append((d, f, t, X(d), x, lab, k)); break
        arriba = -min([k for *_, k in pos if k < 0] or [0]); abajo = max([k for *_, k in pos if k > 0] or [0])
        yc = y + arriba * 15 + 10
        cls = "py" if n == "Paraguay" else "ot"
        v = (vig(lst) or comun) if vigencia else None
        s.append(f'<text x="0" y="{yc + 4:.0f}" class="pa {cls}">{e("Todos" if n == "Acuerdo" else n)}</text>')
        s.append(f'<rect x="{X0}" y="{yc - 4:.0f}" width="{X1 - X0}" height="8" class="tr"/>')
        if v:
            s.append(f'<rect x="{X(v):.1f}" y="{yc - 4:.0f}" width="{fin - X(v):.1f}" height="8" class="vg {cls}"/>')
        for d, f, t, x, tx, lab, k in pos:
            ty = yc + (k * 15 - 4 if k < 0 else k * 15 + 8)
            s.append(f'<line x1="{x:.1f}" y1="{yc - 8:.0f}" x2="{x:.1f}" y2="{yc + 8:.0f}" class="mk {cls}"><title>{e(f)}: {e(t)}</title></line>')
            s.append(f'<text x="{tx:.1f}" y="{ty:.0f}" text-anchor="middle" class="lb {cls}">{e(lab)}<title>{e(f)}: {e(t)}</title></text>')
        y = yc + 10 + abajo * 15 + 18
    paso = next(p for p in (1, 2, 5, 10) if (a1 - a0) / p <= 9)
    s.append(f'<line x1="{X0}" y1="{y}" x2="{X1}" y2="{y}" class="ej"/>')
    ult = -99
    for yr in range(a0, a1 + 1):
        x = X(date(yr, 1, 1))
        if ((yr - a0) % paso == 0 or yr == a1) and x - ult > 40:
            ult = x
            s.append(f'<line x1="{x:.1f}" y1="{y}" x2="{x:.1f}" y2="{y + 5}" class="ej"/><text x="{x:.1f}" y="{y + 19}" text-anchor="middle" class="ax">{yr}</text>')
    hoy = X(HOY)
    s.append(f'<text x="{X1}" y="{y + 36}" text-anchor="end" class="ax">{e(leyenda)}</text>')
    return (f'<div class="tlx"><svg viewBox="0 0 {W} {y + 44}" role="img" aria-label="Línea de tiempo del acuerdo; '
            f'el detalle está en la tabla de fechas">{"".join(s)}</svg></div>')


def tabla(linea):
    filas = "".join(f'<tr{" class=py" if py else ""}><td>{e(f)}</td><td>{t}</td></tr>' for f, t, py in linea)
    return (f'<details class="tlt"><summary>Todas las fechas ({len(linea)})</summary>'
            f'<table><thead><tr><th>Fecha</th><th>Hecho</th></tr></thead><tbody>{filas}</tbody></table></details>')

"""Sistema Andino de Franjas de Precios (SAFP) para el ACE 59.

Arma dos tablas en docs/ace59/tablas/ (CSV y Excel):
  1. ecuador_franja_precios: códigos del arancel de Ecuador marcados con franja (marcador o vinculado), según el
     buscador oficial de la aduana de Ecuador (SENAE, mesadeservicios.aduana.gob.ec/arancel).
  2. can_franja_precios_quincenal: precio de referencia, derecho variable (o rebaja) y arancel total de cada producto
     marcador, según las circulares quincenales de la Secretaría General de la Comunidad Andina
     (www.comunidadandina.org/franja-de-precios). En las circulares 417 a 442, 444, 446, 448 y 450 a 600 la tabla de
     derechos es una imagen: sus valores están en python/datos/ace59/franja_circulares_escaneadas.csv, leídos dos veces y
     mirados en la imagen donde las lecturas no coincidían. Controles: arancel total = derecho + arancel del marcador, y
     precio igual al que la resolución del mismo PDF trae como texto.
La tabla de preferencias congeladas de Ecuador a Paraguay se arma aparte: python/ace59_preferencias.py.

Uso: python python/franja_precios.py [carpeta_cache]
La carpeta de caché guarda los PDF de las circulares para no volver a bajarlos (por defecto /tmp/can_safp).
"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd
import requests

RAIZ = Path(__file__).resolve().parent.parent
TABLAS = RAIZ / "docs" / "ace59" / "tablas"
ESCANEADAS = RAIZ / "python" / "datos" / "ace59" / "franja_circulares_escaneadas.csv"
SENAE = "https://mesadeservicios.aduana.gob.ec/arancel/rest/data/list"
CAN = "https://www.comunidadandina.org"
PRODUCTOS = ["Carne de cerdo", "Trozos de pollo", "Leche entera", "Trigo", "Cebada", "Maíz amarillo", "Maíz blanco",
             "Arroz blanco", "Soya en grano", "Aceite crudo de soya", "Aceite crudo de palma", "Azúcar crudo", "Azúcar blanco"]


def guardar(df, nombre):
    TABLAS.mkdir(parents=True, exist_ok=True)
    df.to_csv(TABLAS / f"{nombre}.csv", index=False, encoding="utf-8-sig")
    df.to_excel(TABLAS / f"{nombre}.xlsx", index=False)
    print(nombre, len(df))


def arancel_ecuador():
    """Todo el arancel de Ecuador, capítulo por capítulo (la consulta devuelve hasta 1.000 filas; los capítulos 29 y 84
    llegan al tope, pero no tienen productos con franja)."""
    filas = []
    for cap in range(1, 98):
        r = requests.post(SENAE, json={"codigo_subpartida": f"{cap:02d}"}, timeout=90)
        r.raise_for_status()
        filas += r.json().get("data", [])
        time.sleep(0.5)
    a = pd.DataFrame(filas)
    s = a[a["codigo_producto_safp"].notna()].copy()
    s = s.rename(columns={"codigo_subpartida": "SUBPARTIDA_10", "codigo_complementario": "COMPLEMENTARIO",
                          "codigo_suplementario": "SUPLEMENTARIO", "descripcion_elemento": "DESCRIPCION",
                          "codigo_producto_safp": "FRANJA", "codigo_tipo_producto_safp": "TIPO",
                          "fecha_inicio_vigencia": "DESDE", "nombre_norma": "NORMA"})
    s["SA6"] = s["SUBPARTIDA_10"].str[:6]
    guardar(s[["SUBPARTIDA_10", "COMPLEMENTARIO", "SUPLEMENTARIO", "SA6", "DESCRIPCION", "FRANJA", "TIPO", "DESDE", "NORMA"]],
            "ecuador_franja_precios")


MESES = {m: i for i, m in enumerate(["ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO", "SEPTIEMBRE",
                                      "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"], 1)}
MESES["SETIEMBRE"] = 9
# Circulares con la tabla escaneada como imagen: valores leídos de la imagen (producto marcador: derecho variable, arancel total,
# precio de referencia).
LECTURA_MANUAL = {
    692: ("2024-01-16", {"Carne de cerdo": (0, 20, 2443), "Trozos de pollo": (164, 184, 1059), "Leche entera": (31, 51, 3144),
                         "Trigo": (0, 15, 312), "Cebada": (11, 26, 226), "Maíz amarillo": (15, 30, 230), "Maíz blanco": (4, 19, 278),
                         "Arroz blanco": (-20, 0, 701), "Soya en grano": (0, 15, 537), "Aceite crudo de soya": (4, 24, 899),
                         "Aceite crudo de palma": (0, 20, 987), "Azúcar crudo": (-10, 10, 487), "Azúcar blanco": (-16, 4, 631)}),
    749: ("2026-06-01", {"Carne de cerdo": (0, 20, 2887), "Trozos de pollo": (155, 175, 1370), "Leche entera": (20, 40, 3589),
                         "Trigo": (2, 17, 326), "Cebada": (-9, 6, 279), "Maíz amarillo": (23, 38, 243), "Maíz blanco": (22, 37, 261),
                         "Arroz blanco": (17, 37, 459), "Soya en grano": (9, 24, 498), "Aceite crudo de soya": (0, 20, 1206),
                         "Aceite crudo de palma": (-3, 17, 1476), "Azúcar crudo": (48, 68, 357), "Azúcar blanco": (39, 59, 469)}),
}


def vigencia_pdf(t):
    """Fecha de inicio de la quincena según el propio comunicado («... ENTRE EL 1 Y EL 15 DE JUNIO DE 2026»). La fecha que
    publica el sitio de la CAN tiene errores en algunas circulares (otro mes); la del PDF es la correcta."""
    m = re.search(r"ENTRE EL\s+(\d+)\s+Y\s+(?:EL\s+)?\d+\s+DE\s+([A-ZÁÉÍÓÚ]+)\s+DE\s+(\d{4})", t.upper())
    if not m or m.group(2) not in MESES:
        return None
    dia = 16 if int(m.group(1)) >= 15 else 1
    return f"{m.group(3)}-{MESES[m.group(2)]:02d}-{dia:02d}"


def leer_circular(pdf):
    """Tabla «Precios de referencia, rebajas arancelarias, derechos adicionales y arancel total» del producto marcador."""
    t = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout
    i = t.find("REBAJAS ARANCELARIAS")
    if i < 0:
        return []
    desde = vigencia_pdf(t[i:i + 600])
    filas = []
    for linea in t[i:i + 6000].splitlines():
        for p in PRODUCTOS:
            if linea.strip().startswith(p):
                resto = linea[linea.find(p) + len(p):]
                pct = re.findall(r"-?\d+%", resto)
                # cantidad de subpartidas y precio; los miles van con coma, punto o espacio según la circular (1,332; 1.332; 1 332)
                num = re.match(r"\s*\d+\s+(\d{1,3}(?:[ ,.]\d{3})+|\d+)(?![\d%])", resto)
                if len(pct) >= 2:
                    filas.append({"VIGENCIA_DESDE": desde, "PRODUCTO": p,
                                  "PRECIO_REFERENCIA_USD_T": float(re.sub(r"\D", "", num[1])) if num else None,
                                  "DERECHO_VARIABLE_PCT": float(pct[0][:-1]), "ARANCEL_TOTAL_NMF_PCT": float(pct[1][:-1]),
                                  "LECTURA": "texto del PDF"})
    return filas


def circulares_can(cache):
    cache.mkdir(parents=True, exist_ok=True)
    todo, p = [], 1
    while True:
        r = requests.get(f"{CAN}/api/circulares-sistema-andino-de-franja-de-precios/", timeout=60,
                         params={"pagination[pageSize]": 100, "pagination[page]": p, "sort[0]": "publish_date:desc", "populate": "*"})
        d = r.json()["data"]
        todo += d["data"]
        if p >= d["meta"]["pagination"]["pageCount"]:
            break
        p += 1
    escaneadas = {k: g.drop(columns="CIRCULAR").to_dict("records") for k, g in pd.read_csv(ESCANEADAS).groupby("CIRCULAR")}
    filas = []
    for c in todo:
        com, cod = c.get("comunicado"), str(c.get("circular_code") or "")
        if not com or not cod.isdigit():
            continue
        pdf = cache / f"C{int(cod):04d}.pdf"
        if int(cod) not in escaneadas and not pdf.exists():
            r = requests.get(f"{CAN}/can-files{com['url']}", timeout=90)
            if not r.ok:
                continue
            pdf.write_bytes(r.content)
            time.sleep(0.5)
        leidas = escaneadas.get(int(cod)) or leer_circular(pdf)
        if not leidas and int(cod) in LECTURA_MANUAL:
            desde, vals = LECTURA_MANUAL[int(cod)]
            leidas = [{"VIGENCIA_DESDE": desde, "PRODUCTO": k, "PRECIO_REFERENCIA_USD_T": v[2], "DERECHO_VARIABLE_PCT": v[0],
                       "ARANCEL_TOTAL_NMF_PCT": v[1], "LECTURA": "imagen escaneada, leída a mano"} for k, v in vals.items()]
        sitio = vigencia_pdf(str(c.get("duration") or ""))
        for f in leidas:
            # control: si la fecha del PDF queda a más de 60 días de la publicación (p. ej. la circular 657 dice 2025 y es de
            # 2022), se usa la del sitio
            if f["VIGENCIA_DESDE"] and c.get("publish_date") and sitio and \
                    abs((pd.Timestamp(f["VIGENCIA_DESDE"]) - pd.Timestamp(c["publish_date"])).days) > 60:
                f = {**f, "VIGENCIA_DESDE": sitio, "LECTURA": f["LECTURA"] + " (fecha corregida con la del sitio)"}
            filas.append({"CIRCULAR": int(cod), "VIGENCIA": c.get("duration"), "PUBLICADA": c.get("publish_date"), **f,
                          "ENLACE_CIRCULAR": f"{CAN}/can-files{com['url']}"})
    d = pd.DataFrame(filas).sort_values(["VIGENCIA_DESDE", "PRODUCTO"])
    guardar(d, "can_franja_precios_quincenal")




if __name__ == "__main__":
    cache = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/can_safp")
    arancel_ecuador()
    circulares_can(cache)

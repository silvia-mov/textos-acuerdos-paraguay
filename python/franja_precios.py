"""Sistema Andino de Franjas de Precios (SAFP) y preferencias congeladas de Ecuador a Paraguay (ACE 59).

Arma tres tablas en docs/ace59/tablas/ (CSV y Excel):
  1. ecuador_franja_precios: códigos del arancel de Ecuador marcados con franja (marcador o vinculado), según el
     buscador oficial de la aduana de Ecuador (SENAE, mesadeservicios.aduana.gob.ec/arancel).
  2. can_franja_precios_quincenal: precio de referencia, derecho variable (o rebaja) y arancel total de cada producto
     marcador, según las circulares quincenales de la Secretaría General de la Comunidad Andina.
  3. ecuador_a_paraguay_preferencias_congeladas: productos del Apéndice 3.7 del ACE 59 (Ecuador otorga a Paraguay)
     que no se desgravan por el artículo 24 y conservan una preferencia fija.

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
AP37 = RAIZ / "docs" / "ace59" / "textos" / "anexo_ii_ap_3_7.txt"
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


def leer_circular(pdf):
    """Tabla «Precios de referencia, rebajas arancelarias, derechos adicionales y arancel total» del producto marcador."""
    t = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout
    i = t.find("REBAJAS ARANCELARIAS")
    if i < 0:
        return []
    filas = []
    for linea in t[i:i + 6000].splitlines():
        for p in PRODUCTOS:
            if linea.strip().startswith(p):
                resto = linea[linea.find(p) + len(p):]
                pct = re.findall(r"-?\d+%", resto)
                num = [n for n in re.findall(r"-?\d[\d,\.]*%?", resto) if not n.endswith("%")]
                if len(pct) >= 2:
                    filas.append({"PRODUCTO": p, "PRECIO_REFERENCIA_USD_T": float(num[1].replace(",", "")) if len(num) > 1 else None,
                                  "DERECHO_VARIABLE_PCT": float(pct[0][:-1]), "ARANCEL_TOTAL_NMF_PCT": float(pct[1][:-1])})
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
    filas = []
    for c in todo:
        com, cod = c.get("comunicado"), str(c.get("circular_code") or "")
        if not com or not cod.isdigit():
            continue
        pdf = cache / f"C{int(cod):04d}.pdf"
        if not pdf.exists():
            r = requests.get(f"{CAN}/can-files{com['url']}", timeout=90)
            if not r.ok:
                continue
            pdf.write_bytes(r.content)
            time.sleep(0.5)
        for f in leer_circular(pdf):
            filas.append({"CIRCULAR": int(cod), "VIGENCIA": c.get("duration"), "PUBLICADA": c.get("publish_date"), **f})
    d = pd.DataFrame(filas).sort_values(["PUBLICADA", "PRODUCTO"])
    guardar(d, "can_franja_precios_quincenal")


def preferencias_congeladas():
    """Apéndice 3.7 (texto reconocido de la imagen): ítem por ítem, si no se desgrava (artículo 24 o «no se desgrava») y
    cuál es su preferencia fija (punto inicial de desgravación, o la de fuera del cupo cuando hay cupo)."""
    t = AP37.read_text(encoding="utf-8")
    pos = [(m.start(), m.group(1)) for m in re.finditer(r"(?<!\d)(\d{8})(?!\d)", t)]
    filas = []
    for i, (p, cod) in enumerate(pos):
        b = re.sub(r"\s+", " ", t[p:pos[i + 1][0] if i + 1 < len(pos) else p + 700][:700])
        if not re.search(r"Art[íi]culo 2[4A]|no se desgrava|no sujeto", b, re.I):
            continue
        fuera = re.search(r"[Ff]uera de\S? [Cc]upo:? ?(\d+) ?%", b)
        inicial = re.search(r"Punto\s*\S*\s*\S*de\s*desgravaci\S*:? ?(\d+) ?%", b, re.I)
        fija = re.search(r"preferencia fija de ?(\d+) ?%", b, re.I)
        pref = int(fuera.group(1)) if fuera else int(inicial.group(1)) if inicial else int(fija.group(1)) if fija else None
        filas.append({"NALADISA96": cod, "SA6_APROX": cod[:6], "PREFERENCIA_FIJA_PCT": pref,
                      "CON_CUPO": bool(re.search(r"CUPO", b)), "NOTA": b[:240]})
    d = pd.DataFrame(filas).drop_duplicates("NALADISA96")
    guardar(d, "ecuador_a_paraguay_preferencias_congeladas")


if __name__ == "__main__":
    cache = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/can_safp")
    preferencias_congeladas()
    arancel_ecuador()
    circulares_can(cache)

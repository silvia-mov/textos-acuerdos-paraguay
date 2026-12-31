"""Estimación de los aranceles que no se pagaron en la UE por el SGP, 2002 a 2018 (página docs/sgp/).

Uso: python3 python/sgp_ahorro_ue.py

Datos: python/datos/sgp/ue_importaciones_con_sgp.csv
  VALOR_EUR y PESO_KG: Eurostat, Comext, importaciones por régimen arancelario, archivos anuales tariff_AAAA52, origen Paraguay.
    https://ec.europa.eu/eurostat/api/dissemination/files/?dir=comext%2FCOMEXT_DATA%2FPREFERENCES
  REGIMEN: U20 = entró con SGP y pagó cero; U21 = entró con SGP y pagó una tasa reducida.
  ARANCEL_NMF: derecho convencional de la Nomenclatura Combinada de cada año (Oficina de Publicaciones de la UE).
    Para 2002 a 2004 se usa el de 2005, el primero con el anexo en texto (columna ANIO_DEL_ARANCEL).

Rebaja con tasa reducida (Reglamento (CE) n.º 732/2008, artículo 6): 3,5 puntos en los derechos en porcentaje, 20% en los
textiles y 30% en los derechos por cantidad; no se aplica el mínimo y se mantiene el máximo. Se usa para todos los años.
El elemento agrícola (EA) y los derechos por azúcar y harina no se cuentan. El alcohol se pasa de kilos a litros con 0,80 kg por litro.
Es una estimación propia, no un dato oficial.
"""
import re
from pathlib import Path

import pandas as pd

ARCHIVO = Path(__file__).parent / "datos" / "sgp" / "ue_importaciones_con_sgp.csv"
KG_POR_LITRO = 0.80
numero = lambda t: float(t.replace(",", "."))


def ahorro(r):
    """Euros que no se pagaron en una fila; None si no hay arancel."""
    t, v, kg, reducida = r.ARANCEL_NMF, r.VALOR_EUR, r.PESO_KG, r.REGIMEN == "U21"
    if not t:
        return None
    if "€/hl" in t:
        return kg / KG_POR_LITRO / 100 * numero(t.split()[0]) * (0.3 if reducida else 1)
    pct = numero(re.match(r"\(?([\d,]+)", t)[1])
    baja = pct * 0.2 if 50 <= int(r.CODIGO_NC[:2]) <= 63 else min(3.5, pct)
    if m := re.search(r"MIN ([\d,]+) € MAX ([\d,]+) €/100 kg", t):
        minimo, maximo = (numero(x) * kg / 100 for x in m.groups())
        normal = min(max(v * pct / 100, minimo), maximo)
        return normal - min(v * (pct - baja) / 100, maximo, normal) if reducida else normal
    if reducida:
        return v * baja / 100
    m = re.search(r"\+ ([\d,]+) €/100 kg", t)
    return v * pct / 100 + (numero(m[1]) * kg / 100 if m else 0)


d = pd.read_csv(ARCHIVO, dtype={"CODIGO_NC": str, "ARANCEL_NMF": str, "ANIO_DEL_ARANCEL": str}, keep_default_na=False)
d["AHORRO"] = pd.to_numeric(d.apply(ahorro, axis=1))
con = d[d.AHORRO.notna()]
total = d.VALOR_EUR.sum()
print(f"Entró con SGP: {total / 1e6:.1f} millones de euros")
print(f"Ahorro estimado: {con.AHORRO.sum() / 1e6:.1f} millones de euros, sobre el {con.VALOR_EUR.sum() / total:.2%} de lo que entró con SGP")
print((con.groupby("CODIGO_NC")[["VALOR_EUR", "AHORRO"]].sum().sort_values("AHORRO", ascending=False).head(10) / 1e6).round(2).to_string())

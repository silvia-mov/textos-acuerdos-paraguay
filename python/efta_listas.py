"""Arma docs/efta/tablas: las cuatro listas arancelarias del Acuerdo MERCOSUR–EFTA (Anexos II a V) en español,
de los Excel que el Poder Ejecutivo adjuntó al expediente S-2603906 del Senado (SILpy, archivo «Texto Word y Excel»).
Uso: python python/efta_listas.py"""
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
DATOS = Path(__file__).resolve().parent / "datos" / "efta_listas_senado"
# archivo, salida, filas de encabezado a saltar, nombres de columnas
LISTAS = [
    ("anexo_ii_mercosur.xlsx", "anexo_ii_mercosur_otorga_a_la_aelc", 1,
     ["NCM_2025", "DESCRIPCION", "CATEGORIA", "BASE_ARGENTINA", "BASE_BRASIL", "BASE_PARAGUAY", "BASE_URUGUAY", "COMENTARIOS"]),
    ("anexo_iii_islandia.xlsx", "anexo_iii_islandia_otorga_al_mercosur", 2,
     ["CODIGO_ISLANDIA_SA2022", "DESCRIPCION", "CATEGORIA", "AD_VALOREM_PCT", "ESPECIFICO_ISK"]),
    ("anexo_iv_noruega.xlsx", "anexo_iv_noruega_otorga_al_mercosur", 2,
     ["CODIGO_NORUEGA_SA2022", "DESCRIPCION", "CATEGORIA", "ARANCEL_AD_VALOREM", "ARANCEL_ESPECIFICO"]),
    ("anexo_v_suiza.xlsx", "anexo_v_suiza_otorga_al_mercosur", 2,
     ["CODIGO_SUIZA_SA2022", "DESCRIPCION", "CATEGORIA", "UNIDAD", "ARANCEL_PREFERENCIAL", "NMF_MENOS", "DISPOSICIONES_ESPECIALES"]),
]


def main():
    sal = RAIZ / "docs" / "efta" / "tablas"
    sal.mkdir(parents=True, exist_ok=True)
    for arch, nombre, salto, cols in LISTAS:
        d = pd.read_excel(DATOS / arch, header=None, dtype=str).iloc[salto:, :len(cols)]
        d.columns = cols
        d = d.apply(lambda c: c.str.replace(r"\s+", " ", regex=True).str.strip())
        d = d[d[cols[0]].notna() & d["CATEGORIA"].notna()]       # solo las líneas con categoría (no los títulos)
        d.to_csv(sal / f"{nombre}.csv", index=False, encoding="utf-8-sig")
        print(nombre, len(d), d["CATEGORIA"].value_counts().head(6).to_dict())


if __name__ == "__main__":
    main()

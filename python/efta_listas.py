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


def corregir(d, nombre):
    """Lo que la planilla de Excel cambió al guardar códigos y porcentajes como números, según la lista del texto auténtico en inglés."""
    if "noruega" in nombre:
        c = "CODIGO_NORUEGA_SA2022"
        d[c] = d[c].str.replace(r"^(\d{7})(?=[xy]?$)", r"0\1", regex=True)          # perdían el cero inicial
        for cod, viejo, bien in [("02091000", "2.719", "271,9 %"), ("01205901y", "2.68", "268 %"), ("15141119", "1.58", "158 %"), ("01701141y", "0.659", "65,9 %")]:
            i = d.index[d[c] == cod]
            assert list(d.loc[i, "ARANCEL_AD_VALOREM"]) == [viejo], cod
            d.loc[i, "ARANCEL_AD_VALOREM"] = bien
        d[c] = d[c].str.replace(r"^0(\d{7}[xy])$", r"\1", regex=True)               # 1701141x es así en el original
        d["ARANCEL_ESPECIFICO"] = d["ARANCEL_ESPECIFICO"].str.replace(r"^(\d+)\.(\d+)$", r"\1,\2", regex=True)
    if "islandia" in nombre:
        d["CODIGO_ISLANDIA_SA2022"] = d["CODIGO_ISLANDIA_SA2022"].str.replace("0602.9l041", "0602.9041", regex=False)
    if "suiza" in nombre:
        d["ARANCEL_PREFERENCIAL"] = d["ARANCEL_PREFERENCIAL"].replace({"67025": "67,025", "78475": "78,475"})


def main():
    sal = RAIZ / "docs" / "efta" / "tablas"
    sal.mkdir(parents=True, exist_ok=True)
    for arch, nombre, salto, cols in LISTAS:
        d = pd.read_excel(DATOS / arch, header=None, dtype=str).iloc[salto:, :len(cols)]
        d.columns = cols
        d = d.apply(lambda c: c.str.replace(r"\s+", " ", regex=True).str.strip())
        # las líneas con categoría (no los títulos) y las dos de harina de soja de Noruega (2304001x y 2304001y), que traen arancel sin categoría
        sin = d["CATEGORIA"].isna() & d[cols[0]].str.contains(r"^\d{7,8}[xy]?$", na=False) & d[cols[3]].notna()
        assert list(d.loc[sin, cols[0]]) == (["2304001x", "2304001y"] if "noruega" in nombre else []), nombre
        d = d[d[cols[0]].notna() & (d["CATEGORIA"].notna() | sin)].copy()
        corregir(d, nombre)
        d.to_csv(sal / f"{nombre}.csv", index=False, encoding="utf-8-sig")
        print(nombre, len(d), d["CATEGORIA"].value_counts().head(6).to_dict())


if __name__ == "__main__":
    main()

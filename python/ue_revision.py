"""Revisión del Acuerdo Interino MERCOSUR–Unión Europea: textos y cronogramas tomados del Diario Oficial de la UE (L 2026/184, en español),
en lugar de los que se leían de los PDF por posición. Los datos están en python/datos/ue (ver revision_comun.py) y con las tablas se arma
el buscador de productos.

Lo llama ue_armar.py al final; también se puede correr solo:
    python python/ue_revision.py
"""
from collections import defaultdict

import pandas as pd

from csv_a_excel import convertir
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer

TABLAS = RAIZ / "docs" / "ue" / "tablas"
PROPIAS = {"0/EP": "la parte en porcentaje se elimina desde el inicio; sigue el derecho específico",
           "7/EP": "la parte en porcentaje se elimina el 1 de enero del año 7; sigue el derecho específico",
           "10/EP": "la parte en porcentaje se elimina el 1 de enero del año 10; sigue el derecho específico",
           "FP30 %": "rebaja fija de 30% del arancel", "FP50 %": "rebaja fija de 50% del arancel",
           "50 %": "rebaja de 50% del arancel, que se completa en el año 4", "BA": "75 euros por tonelada",
           "15V": "sin rebaja hasta el año 6; después baja hasta cero el 1 de enero del año 15"}


def categoria(c):
    if c == "0":
        return "libre de arancel desde el inicio"
    if c == "E":
        return "excluido: sin rebaja"
    if c.isdigit():
        return f"baja hasta cero el 1 de enero del año {c}"
    return PROPIAS.get(c.replace("FP ", "FP"), f"regla propia, código {c} (cupo u otra condición): ver el Anexo 2-A")


def punto(c):
    return f"{c[:4]}.{c[4:6]}.{c[6:]}" if c[:8].isdigit() else c


def codigos_2026(origen, salida, lista, col, base):
    """Tabla que une los códigos de 2026 (datos/ue/nc_2026.csv y ncm_2026.csv, planillas de Siscomex) con los del cronograma.
    Devuelve, para cada código del cronograma, los de 2026 que salen de él y no son el mismo."""
    c = lista.set_index(col)
    c.index = c.index.str[:8]
    d = leer(RAIZ / "python" / "datos" / "ue" / f"{origen}.csv")
    unico = lambda refs, k: " / ".join(dict.fromkeys(c.loc[r, k] for r in refs)) if refs else ""
    nuevos, filas = defaultdict(list), []
    for r in d.itertuples():
        refs = [x for x in r.CODIGOS_ANTERIORES.split() if x != "?"]
        falta = [x for x in refs if x not in c.index]
        refs = [x for x in refs if x in c.index]
        nota = (f"la planilla cita también {', '.join(map(punto, falta))}, que no está en el cronograma" if falta else
                "en la planilla no se puede leer el código anterior" if not refs else "")
        filas.append([r.CODIGO_2026, r.EN_VARIAS_LINEAS, r.CATEGORIA, ", ".join(map(punto, refs)),
                      c.loc[refs[0], base[0]] if len(refs) == 1 else f"(reúne {len(refs)} códigos)" if refs else "",
                      unico(refs, "CATEGORIA"), unico(refs, base[1]) if len(refs) <= 20 else "varios", nota])
        for x in refs:
            if r.CODIGO_2026 != punto(x) and len(refs) <= 20:      # los que reúnen más códigos (desechos, módulos de pantalla) quedan solo en la tabla
                nuevos[x].append(r.CODIGO_2026)
    t = pd.DataFrame(filas, columns=["CODIGO_2026", "EN_VARIAS_LINEAS", "CATEGORIA", f"{col}_DEL_CRONOGRAMA", f"{base[0]}_DEL_CRONOGRAMA",
                                     "CATEGORIA_DEL_CRONOGRAMA", base[1], "NOTA_DE_ESTA_PAGINA"])
    t.to_csv(TABLAS / f"{salida}.csv", index=False, encoding="utf-8-sig")
    convertir(TABLAS / f"{salida}.csv")
    print(salida, len(t), t.CODIGO_2026.nunique())
    return {k: list(dict.fromkeys(v)) for k, v in nuevos.items()}


def revisar():
    aplicar("ue")
    pct = lambda v: f"{v}%" if v.replace(",", "").replace(".", "").isdigit() else v
    d = leer(TABLAS / "apendice_2_A_1_cronograma_ue.csv")
    n = codigos_2026("nc_2026", "cronograma_ue_codigos_2026", d, "NC", ("DESIGNACION", "TIPO_BASICO"))
    f = [[punto(r.NC), r.DESIGNACION, 0, pct(r.TIPO_BASICO), categoria(r.CATEGORIA) + (f". Nota: {r.NOTAS}" if r.NOTAS else ""), n.get(r.NC, [])]
         for r in d.itertuples()]
    d = leer(TABLAS / "apendice_2_A_2_cronograma_mercosur.csv")
    n = codigos_2026("ncm_2026", "cronograma_mercosur_codigos_2026", d, "NCM", ("DESCRIPCION", "TIPO_BASICO_PARAGUAY"))
    f += [[punto(r.NCM), r.DESCRIPCION, 1, pct(r.TIPO_BASICO_PARAGUAY), categoria(r.CATEGORIA) + (f". {r.OBSERVACIONES}" if r.OBSERVACIONES else ""), n.get(r.NCM[:8], [])]
          for r in d.itertuples()]
    guardar_preferencias("ue", f)


if __name__ == "__main__":
    revisar()

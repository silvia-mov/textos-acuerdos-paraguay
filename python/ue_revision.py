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
           "15V": "sin rebaja hasta el año 6; después baja hasta cero el 1 de enero del año 15. Además, Paraguay tiene un cupo de 750 unidades por año, "
                  "para todos los vehículos de esta categoría juntos, que pagan la mitad del arancel de partida hasta el final del año 8"}
# Anexo 2-A, sección A, apartado 6, letras i), j) y k): lo que cobra Paraguay a los vehículos que la NCM 2012 no separaba
HIBRIDO = ("Paraguay cobra 14,3% desde el inicio hasta el año 5; 11,4% del año 6 al 8; 8,6% del 9 al 11; 5,7% del 12 al 14; 2,9% del 15 al 17, "
           "y queda libre el 1 de enero del año 18")
HIDROGENO = ("sin rebaja hasta el año 6; 14,3% del año 7 al 12; 11,4% del 13 al 15; 8,6% del 16 al 18; 5,7% del 19 al 21; 2,9% del 22 al 24, "
             "y queda libre el 1 de enero del año 25")
OTROS = ("sin rebaja hasta el año 6; 14,3% del año 7 al 17; 11,4% del 18 al 20; 8,6% del 21 al 23; 5,7% del 24 al 26; 2,9% del 27 al 29, "
         "y queda libre el 1 de enero del año 30")
CILINDRADA = "10%, 15% o 20% según la cilindrada"
VEHICULOS = [("8703.40.00", "Automóviles híbridos con motor de explosión (encendido por chispa) y eléctrico, sin recarga por enchufe", CILINDRADA, f"{HIBRIDO} (Anexo 2-A, sección A, apartado 6, letra i)"),
             ("8703.50.00", "Automóviles híbridos con motor diésel y eléctrico, sin recarga por enchufe", CILINDRADA, f"{HIBRIDO} (Anexo 2-A, sección A, apartado 6, letra i)"),
             ("8703.60.00", "Automóviles híbridos con motor de explosión (encendido por chispa) y eléctrico, con recarga por enchufe", CILINDRADA, f"{HIBRIDO} (Anexo 2-A, sección A, apartado 6, letra i)"),
             ("8703.70.00", "Automóviles híbridos con motor diésel y eléctrico, con recarga por enchufe", CILINDRADA, f"{HIBRIDO} (Anexo 2-A, sección A, apartado 6, letra i)"),
             ("8703.80.00", "Automóviles eléctricos", "20%", f"{HIBRIDO} (Anexo 2-A, sección A, apartado 6, letra i)"),
             ("8703.80.00", "Automóviles con pilas de combustible de hidrógeno", "20%", f"{HIDROGENO} (Anexo 2-A, sección A, apartado 6, letra j)"),
             ("8703.90.00", "Los demás vehículos de turismo (sin los eléctricos ni los de hidrógeno, que van en 8703.80)", "20%", f"{OTROS} (Anexo 2-A, sección A, apartado 6, letra k)")]
BIODIESEL = ". Además, Paraguay puede vender 50.000 toneladas por año libres de arancel desde el inicio (Anexo 2-A, sección B, punto 23)"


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
    Devuelve, para cada código del cronograma, los de 2026 que salen de él y no son el mismo, y las filas de aviso del buscador para los
    códigos de 2026 que no se pueden unir con un producto: los que reúnen más de 20 códigos y los que tienen una referencia ilegible o ausente."""
    c = lista.set_index(col)
    c.index = c.index.str[:8]
    d = leer(RAIZ / "python" / "datos" / "ue" / f"{origen}.csv")
    unico = lambda refs, k: " / ".join(dict.fromkeys(c.loc[r, k] for r in refs)) if refs else ""
    nuevos, filas, otras = defaultdict(list), [], defaultdict(list)
    junto = lambda s: s.replace(" ", "")
    avisos, lado = [], 0 if col == "NC" else 1
    lista_en = "la descarga del cronograma " + ("de la Unión Europea" if col == "NC" else "del MERCOSUR") + " con los códigos de 2026"
    for r in d.itertuples():
        refs = [x for x in r.CODIGOS_ANTERIORES.split() if x != "?"]
        falta = [x for x in refs if x not in c.index]
        refs = [x for x in refs if x in c.index]
        nota = (f"la planilla cita también {', '.join(map(punto, falta))}, que no está en el cronograma" if falta else
                "en la planilla no se puede leer el código anterior" if not refs else "")
        filas.append([r.CODIGO_2026, r.EN_VARIAS_LINEAS, r.CATEGORIA, ", ".join(map(punto, refs)),
                      c.loc[refs[0], base[0]] if len(refs) == 1 else f"(reúne {len(refs)} códigos)" if refs else "",
                      unico(refs, "CATEGORIA"), unico(refs, base[1]) if len(refs) <= 20 else "varios", nota])
        if len(refs) > 20:
            cats = {c.loc[x, "CATEGORIA"] for x in refs}
            assert len(cats) == 1, (r.CODIGO_2026, cats)
            del_cronograma = categoria(cats.pop())
            q = f"en el cronograma, los {len(refs)} códigos anteriores dicen: {del_cronograma}"
            if categoria(r.CATEGORIA) != del_cronograma:
                q += f". La planilla de Brasil pone otra categoría para este código: {categoria(r.CATEGORIA)}. Por eso no se puede dar un solo resultado"
            avisos.append([r.CODIGO_2026, f"Código de 2026 que, según la planilla de Brasil, reúne {len(refs)} códigos del cronograma", lado, "según el código anterior",
                           f"{q}. La lista de códigos está en {lista_en}", []])
        elif not refs:
            avisos.append([r.CODIGO_2026, "Otra fila de este código de 2026 en la planilla de Brasil, sin código anterior legible", lado, "sin dato",
                           f"no se sabe a qué producto del cronograma corresponde ni qué prevé para Paraguay. La planilla de Brasil pone: {categoria(r.CATEGORIA)}. "
                           f"La fila está en {lista_en}", []])
        elif falta:
            avisos.append([r.CODIGO_2026, f"Otro código anterior que cita la planilla de Brasil: {', '.join(map(punto, falta))}", lado, "sin dato",
                           "ese código no está en el cronograma, así que no se sabe qué prevé", []])
        for x in refs:
            if len(refs) > 20 or r.CATEGORIA.endswith("*"):         # los que reúnen más códigos (desechos, módulos de pantalla) llevan una fila de aviso;
                continue                                            # los vehículos con asterisco van aparte (VEHICULOS)
            if r.CODIGO_2026 != punto(x):
                nuevos[x].append(r.CODIGO_2026)
            if junto(r.CATEGORIA) != junto(c.loc[x, "CATEGORIA"]):
                otras[x].append(f"{r.CODIGO_2026} ({categoria(r.CATEGORIA)})")
    t = pd.DataFrame(filas, columns=["CODIGO_2026", "EN_VARIAS_LINEAS", "CATEGORIA", f"{col}_DEL_CRONOGRAMA", f"{base[0]}_DEL_CRONOGRAMA",
                                     "CATEGORIA_DEL_CRONOGRAMA", base[1], "NOTA_DE_ESTA_PAGINA"])
    t.to_csv(TABLAS / f"{salida}.csv", index=False, encoding="utf-8-sig")
    convertir(TABLAS / f"{salida}.csv")
    print(salida, len(t), t.CODIGO_2026.nunique())
    print("  con otra categoría en la planilla:", len({x.split(" ")[0] for v in otras.values() for x in v}), "códigos de 2026")
    return ({k: list(dict.fromkeys(v)) for k, v in nuevos.items()},
            {k: ". En la planilla de Brasil, con otra categoría: " + "; ".join(dict.fromkeys(v)) for k, v in otras.items()}, avisos)


def revisar():
    aplicar("ue")
    pct = lambda v: f"{v}%" if v.replace(",", "").replace(".", "").isdigit() else v
    d = leer(TABLAS / "apendice_2_A_1_cronograma_ue.csv")
    n, o, avisos_ue = codigos_2026("nc_2026", "cronograma_ue_codigos_2026", d, "NC", ("DESIGNACION", "TIPO_BASICO"))
    f = [[punto(r.NC), r.DESIGNACION, 0, pct(r.TIPO_BASICO), categoria(r.CATEGORIA) + (f". Nota: {r.NOTAS}" if r.NOTAS else "") + (BIODIESEL if r.NC.startswith("3826") else "") + o.get(r.NC, ""),
          n.get(r.NC, [])]
         for r in d.itertuples()]
    d = leer(TABLAS / "apendice_2_A_2_cronograma_mercosur.csv")
    n, o, avisos_ms = codigos_2026("ncm_2026", "cronograma_mercosur_codigos_2026", d, "NCM", ("DESCRIPCION", "TIPO_BASICO_PARAGUAY"))
    ex = d[d.NCM.str.startswith("Ex ")]                                      # productos con línea propia dentro de un código (adalimumab)
    propia = {x.NCM.removeprefix("Ex "): f". Excepción: {x.DESCRIPCION.lower()} tiene su propia línea (Ex {punto(x.NCM.removeprefix('Ex '))}): {categoria(x.CATEGORIA)}" for x in ex.itertuples()}
    assert ex.NCM.str.removeprefix("Ex ").is_unique and set(propia) <= set(d.NCM)

    def da(r):
        c = categoria(r.CATEGORIA)
        if r.TIPO_BASICO_PARAGUAY == "0" and r.CATEGORIA not in ("0", "E"):
            c += ". Paraguay ya parte de 0%"
        return c + "".join(f". {x}" for x in (r.OBSERVACIONES, r.NOTA_DE_ESTA_PAGINA.rstrip(".")) if x) + propia.get(r.NCM, "") + o.get(r.NCM[:8], "")
    f += [[punto(r.NCM), r.DESCRIPCION, 1, pct(r.TIPO_BASICO_PARAGUAY), da(r), n.get(r.NCM[:8], [])] for r in d.itertuples() if r.NCM != "87039000"]
    v = {x: list(d.TIPO_BASICO_PARAGUAY[d.NCM.str.startswith(x)].unique()) for x in ("87032", "87033", "87039")}
    assert v == {"87032": ["10", "15", "20"], "87033": ["10", "15", "20"], "87039": ["20"]}, v
    f += [[c, x, 1, b, t, []] for c, x, b, t in VEHICULOS]
    print("  avisos en el buscador:", len(avisos_ue), len(avisos_ms))
    guardar_preferencias("ue", f + avisos_ue + avisos_ms)


if __name__ == "__main__":
    revisar()

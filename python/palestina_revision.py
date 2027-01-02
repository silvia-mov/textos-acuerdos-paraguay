"""Arma docs/palestina: Tratado de Libre Comercio MERCOSUR–Palestina, traducción al español que publica el Ministerio de Economía
y Finanzas de Uruguay (PDF escaneado, leído dos veces con OCR y revisado sobre la imagen), y las listas de concesiones en inglés que
publica Siscomex (Brasil). Los datos están en python/datos/palestina (ver revision_comun.py).
Las condiciones de cada producto se escriben igual que en el tratado con Israel: se usan las mismas funciones. También la partida y la
subpartida en español (datos/israel/partidas_es_sa2002.csv, completada con
datos/palestina/partidas_es_sa2002.csv): las dos listas tienen los mismos códigos que las de Israel.
Uso: python python/palestina_revision.py"""
import re

from csv_a_excel import convertir
from israel_revision import NOTAS, categoria, condicion, rubro
from revision_comun import RAIZ, aplicar, guardar_preferencias, leer

TABLAS = RAIZ / "docs" / "palestina" / "tablas"


def revisar():
    aplicar("palestina")
    filas = []
    partidas = {r.CODIGO: r.DESCRIPCION for pais in ("israel", "palestina") for r in leer(RAIZ / "python" / "datos" / pais / "partidas_es_sa2002.csv").itertuples()}
    for da_paraguay, nombre in ((0, "anexo_II_concesiones_de_palestina"), (1, "anexo_I_concesiones_del_mercosur")):
        d = leer(TABLAS / f"{nombre}.csv")
        d["CATEGORIA_PARAGUAY"] = d.TARIFF_REDUCTION_CATEGORY.map(categoria)
        assert set(d.CATEGORIA_PARAGUAY) <= set("ABCDE")
        # el Tratado no rige para Paraguay: los aumentos de cupo van en presente, con la fecha en que empiezan
        d["CONDICION_PARAGUAY_ES"] = [re.sub(r"que subió (3% por año durante \d+ años)", r"que sube \1, desde el 1 de enero siguiente a la entrada en vigor", condicion(s, r, c))
                                      for s, r, c in zip(d.SPECIFIED_CONDITIONS, d.REMARKS, d.CUSTOMS_HEADING)]
        assert d.CONDICION_PARAGUAY_ES.str.contains("1 de enero siguiente").sum() == (d.SPECIFIED_CONDITIONS.str.contains("beginning on January 1st following").sum())
        d["RUBRO_ES"] = [rubro(partidas, c) for c in d.CUSTOMS_HEADING]
        assert d.RUBRO_ES.ne("").all()
        # la misma fila repetida que en la lista de Israel: categoría A, con la nota de un cupo que no la nombra
        notas = d.CUSTOMS_HEADING.map({} if da_paraguay else {"16041420": NOTAS[0]["16041420"]}).fillna("")
        if notas.any():
            d["NOTA"] = notas
        d.to_csv(TABLAS / f"{nombre}.csv", index=False, encoding="utf-8-sig")
        convertir(TABLAS / f"{nombre}.csv")
        print(nombre, d.CATEGORIA_PARAGUAY.value_counts().to_dict(), d.CONDICION_PARAGUAY_ES.ne("").sum())
        if not da_paraguay:
            p = TABLAS / "palestina_condiciones_para_paraguay.csv"
            propia = (d.TARIFF_REDUCTION_CATEGORY + d.SPECIFIED_CONDITIONS).str.contains("Paraguay")
            d[propia].drop(columns="NOTA").to_csv(p, index=False, encoding="utf-8-sig")
            convertir(p)
            print("propias de Paraguay:", propia.sum())
        filas += [[f"{c[:4]}.{c[4:6]}.{c[6:]}", f"{es} › {x}", da_paraguay, k, "; ".join(t for t in (o, n) if t)]
                  for c, es, x, k, o, n in zip(d.CUSTOMS_HEADING, d.RUBRO_ES, d.DESCRIPTION, d.CATEGORIA_PARAGUAY, d.CONDICION_PARAGUAY_ES, notas)]
    guardar_preferencias("palestina", filas)


if __name__ == "__main__":
    revisar()

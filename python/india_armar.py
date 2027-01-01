"""Arma docs/india: Acuerdo de Comercio Preferencial MERCOSUR–India, texto en español de la Ley N° 3.317/2007 (Paraguay),
tomado de la página de la ley en la BACN (datos/india_bacn_ley3317.txt). La ley aprueba el Acuerdo de 2004; sus Anexos I a V
(listas, origen, salvaguardias, controversias) se firmaron en 2005. Los Anexos III a V se reemplazan después por un texto
digital comprobado con el OCR de la ley (ver india_revision.py).
Uso: python python/india_armar.py"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ace35_armar import limpiar  # noqa: E402
from csv_a_excel import convertir  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
REF = "Ley N° 3.317/2007 (BACN)"
OCR = Path(__file__).resolve().parent / "datos" / "india_anexos_ocr"
LISTAS = Path(__file__).resolve().parent / "datos" / "india_listas"
REF_ANX = "Ley N° 3.317/2007, PDF de la BACN (52 páginas), leído con OCR"
# Anexos III a V en español: págs. 27 a 52 del PDF de la ley en la BACN (bacn.gov.py/archivos/3367/20150507090410.pdf)
ANEXOS = [("anexo_3", "Anexo III – Reglas de origen", "ANEXO III", "ANEXO IV"),
          ("anexo_4", "Anexo IV – Medidas de salvaguardia", "ANEXO IV", "ANEXO V"),
          ("anexo_5", "Anexo V – Procedimiento de solución de controversias", "ANEXO V", None)]


def anexos_ocr():
    paginas = []
    for n in range(27, 53):
        ls = (OCR / f"p-{n:02d}.pgm.txt").read_text(encoding="utf-8").splitlines()
        ls = [l for l in ls if not re.search(r"PODER LEGISLA|^\W*LEY N\W*\s*3317|P[áa]g\s*N", l, re.I)]
        paginas.append("\n".join(ls))
    t = "\n".join(paginas)
    t = re.sub(r"ANEXO [lI1]{3}\b", "ANEXO III", t)
    t = t[:t.rindex("Artículo 6.3")] + "Artículo 6.3.”" if "Artículo 6.3" in t else t
    return t


def listas():
    """Anexos I y II (en inglés): copias con texto del MEF de Uruguay, iguales a las de la ley."""
    import pdfplumber
    out = {}
    for arch, cols in [("AnnexI_MER_offer_e.pdf", ["N", "NCM", "DESCRIPTION", "MARGEN_PREFERENCIA_PCT", "AEC_PCT", "OBSERVACIONES"]),
                       ("AnnexII_India_offer_e.pdf", ["N", "HS_INDIA", "DESCRIPTION", "MARGEN_PREFERENCIA_PCT", "OBSERVACIONES"])]:
        with pdfplumber.open(LISTAS / arch) as pdf:
            filas = [r for pg in pdf.pages for tb in pg.extract_tables() for r in tb if r and r[0] and r[0].strip().isdigit()]
        d = pd.DataFrame(filas, columns=cols)
        d = d.apply(lambda c: c.fillna("").str.replace("\n", " ").str.replace(r"\s+", " ", regex=True).str.strip())
        d["MARGEN_PREFERENCIA_PCT"] = d["MARGEN_PREFERENCIA_PCT"].str.rstrip("%")
        d["OBSERVACIONES"] = d["OBSERVACIONES"].str.replace("Tariffratequota", "Tariff rate quota")
        d["SOLO_PARAGUAY"] = d["OBSERVACIONES"].str.contains("Paraguay").map({True: "sí", False: ""})
        out[arch] = d
    return out["AnnexI_MER_offer_e.pdf"], out["AnnexII_India_offer_e.pdf"]


def main():
    sal = RAIZ / "docs" / "india"
    (sal / "textos").mkdir(parents=True, exist_ok=True)
    b = (Path(__file__).resolve().parent / "datos" / "india_bacn_ley3317.txt").read_text(encoding="utf-8")
    i, j = b.index("como sigue:") + len("como sigue:"), b.index("Artículo 2º.-")
    docs = [("ley_3317", "Ley N° 3.317/2007, que aprueba el Acuerdo (encabezado, artículo final y sanción)", "Ley paraguaya",
             b[:i].strip() + "\n\n[...texto del Acuerdo...]\n\n" + b[j:].strip() +
             "\n\nPromulgada el 20/09/2007 y publicada el 03/10/2007 (fechas de la BACN)."),
            ("acuerdo", "Texto del Acuerdo de Comercio Preferencial MERCOSUR–India (18 capítulos)", "Acuerdo", b[i:j].strip().strip("“”\""))]
    filas, textos = [], []
    for id_, tit, grupo, bruto in docs:
        t = limpiar(bruto.replace("\t", " "), False)
        (sal / "textos" / f"{id_}.txt").write_text(t, encoding="utf-8")
        filas.append(dict(ID=id_, TITULO=tit, SINTESIS="", GRUPO=grupo, FECHA="", ARCHIVO_ALADI=REF, PAGINAS="", LECTURA="texto (BACN)", LISTA="", ENLACE=""))
        textos.append(dict(id=id_, titulo=tit, sintesis="", grupo=grupo, fecha="", paginas="", lectura="texto (BACN)", tabla=False, texto=t))
    t_anx = anexos_ocr()
    for id_, tit, ini, fin in ANEXOS:
        a = t_anx.index(ini)
        t = limpiar(t_anx[a:t_anx.index(fin) if fin else None], False)
        (sal / "textos" / f"{id_}.txt").write_text(t, encoding="utf-8")
        filas.append(dict(ID=id_, TITULO=tit, SINTESIS="", GRUPO="Anexos", FECHA="", ARCHIVO_ALADI=REF_ANX, PAGINAS="", LECTURA="OCR", LISTA="", ENLACE=""))
        textos.append(dict(id=id_, titulo=tit, sintesis="", grupo="Anexos", fecha="", paginas="", lectura="OCR", tabla=False, texto=t))
    (sal / "tablas").mkdir(exist_ok=True)
    m, i = listas()
    m.to_csv(sal / "tablas" / "anexo_1_mercosur_otorga_a_india.csv", index=False, encoding="utf-8-sig")
    i.to_csv(sal / "tablas" / "anexo_2_india_otorga_al_mercosur.csv", index=False, encoding="utf-8-sig")
    for arch in ("anexo_1_mercosur_otorga_a_india", "anexo_2_india_otorga_al_mercosur"):   # la revisión comprueba que estén los Excel
        convertir(sal / "tablas" / f"{arch}.csv")
    for id_, tit, n, arch in [("anexo_1", "Anexo I – Lista de concesiones del MERCOSUR a India (en inglés, tabla en Excel)", len(m), "anexo_1_mercosur_otorga_a_india"),
                              ("anexo_2", "Anexo II – Lista de concesiones de India al MERCOSUR (en inglés, tabla en Excel)", len(i), "anexo_2_india_otorga_al_mercosur")]:
        filas.append(dict(ID=id_, TITULO=tit, SINTESIS="", GRUPO="Listas de concesiones", FECHA="", ARCHIVO_ALADI="Anexos I y II firmados el 19/03/2005, en inglés",
                          PAGINAS="", LECTURA=f"tabla ({n} filas)", LISTA="sí", ENLACE=f"tablas/{arch}.xlsx"))
    print("Paraguay:", m[m.SOLO_PARAGUAY == "sí"][["NCM", "OBSERVACIONES"]].values.tolist(), i[i.SOLO_PARAGUAY == "sí"][["HS_INDIA", "OBSERVACIONES"]].values.tolist())
    pd.DataFrame(filas).to_csv(sal / "catalogo.csv", index=False, encoding="utf-8-sig")
    (sal / "textos.json").write_text(json.dumps(textos, ensure_ascii=False), encoding="utf-8")
    (sal / "indice.json").write_text(json.dumps([{k: v for k, v in t.items() if k != "texto"} for t in textos], ensure_ascii=False), encoding="utf-8")
    import india_revision
    india_revision.revisar()


if __name__ == "__main__":
    main()

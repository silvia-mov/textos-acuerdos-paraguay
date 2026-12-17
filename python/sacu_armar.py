"""Arma docs/sacu: Acuerdo Preferencial de Comercio MERCOSUR–SACU, texto en español de la Ley N° 4.560/2012
(Paraguay). La ley y el texto del Acuerdo salen de la página de la ley en la BACN (datos/sacu_bacn_ley4560.txt);
los anexos, del PDF escaneado de la BACN leído con OCR (tesseract -l spa), una página por archivo.
Uso: python python/sacu_armar.py [carpeta_ocr]   (por defecto python/datos/sacu_ley4560_ocr, un .txt por página)"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ace35_armar import limpiar  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
PDF = "Ley N° 4.560/2012 (BACN), 121 páginas"

# id, título, grupo, páginas (desde, hasta), es_lista
DOCS = [
    ("ley_4560", "Ley N° 4.560/2012, que aprueba el Acuerdo (encabezado y artículos finales)", "Ley paraguaya", None, False),
    ("acuerdo", "Texto del Acuerdo Preferencial de Comercio MERCOSUR–SACU", "Acuerdo", (1, 9), False),
    ("anexo_1", "Anexo I – Oferta del MERCOSUR a la SACU (SA 2007, en inglés)", "Listas de preferencias", (10, 29), True),
    ("anexo_2", "Anexo II – Oferta de la SACU al MERCOSUR (SA 2007, en inglés)", "Listas de preferencias", (30, 53), True),
    ("anexo_3", "Anexo III – Definición de «productos originarios» y métodos de cooperación administrativa", "Régimen de origen", (54, 69), False),
    ("anexo_3_apendices_1_2", "Anexo III, Apéndices I y II – Notas introductorias y requisitos específicos de origen", "Régimen de origen", (70, 89), False),
    ("anexo_3_apendice_3", "Anexo III, Apéndice III – Modelos de certificado de origen", "Régimen de origen", (90, 94), False),
    ("anexo_3_apendice_4", "Anexo III, Apéndice IV – Entendimiento sobre zonas francas", "Régimen de origen", (95, 95), False),
    ("anexo_4", "Anexo IV – Medidas de salvaguardia", "Otros anexos", (96, 101), False),
    ("anexo_5", "Anexo V – Procedimiento de solución de controversias", "Otros anexos", (102, 107), False),
    ("anexo_6", "Anexo VI – Medidas sanitarias y fitosanitarias (con su Apéndice I)", "Otros anexos", (108, 114), False),
    ("anexo_7", "Anexo VII – Asistencia administrativa mutua en materia aduanera", "Otros anexos", (115, 121), False),
]
SIN_TRANSCRIBIR = {"anexo_1": "no transcripta: lista en inglés, el OCR no la lee bien",
                   "anexo_2": "no transcripta: lista en inglés, el OCR no la lee bien"}
BASURA = re.compile(r"bicenten|independencia nacional|poder legislativo|^\W*ley n\W*\s*4560|p[áa]g\.?\s*n", re.I)


def pagina(ocr, n):
    lineas = (ocr / f"p-{n:03d}.pgm.txt").read_text(encoding="utf-8").splitlines()
    out = []
    for i, l in enumerate(lineas):
        if i < 8 and (BASURA.search(l) or not re.search(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{4,}", l)):
            continue            # sello y encabezado de cada página
        out.append(re.sub(r"^[|¡!/\\ ]+|[|¡!/\\ ]+$", "", l))
    return "\n".join(out)


def main(ocr):
    ocr = Path(ocr)
    sal = RAIZ / "docs" / "sacu"
    (sal / "textos").mkdir(parents=True, exist_ok=True)
    b = (Path(__file__).resolve().parent / "datos" / "sacu_bacn_ley4560.txt").read_text(encoding="utf-8")
    i, j = b.index("como sigue:") + len("como sigue:"), b.index("(VER PDF)")
    ley_txt = (b[:i].strip() + "\n\n[...texto del Acuerdo y sus anexos...]\n\n" + b[j + 9:].strip() +
               "\n\nPromulgada el 23/01/2012 y publicada el 25/01/2012 (fechas de la BACN).")
    acuerdo_txt = b[i:j].strip()
    p121 = pagina(ocr, 121)
    p121 = p121[:p121.index("Artículo 6")]
    filas, textos = [], []
    for id_, tit, grupo, pags, lista in DOCS:
        if pags is None:
            bruto, npag = ley_txt, 2
        elif id_ == "acuerdo":
            bruto, npag = acuerdo_txt, 9
        else:
            partes = []
            for n in range(pags[0], pags[1] + 1):
                partes.append(p121 if n == 121 else pagina(ocr, n))
            bruto, npag = "\n".join(partes), pags[1] - pags[0] + 1
        if id_ in SIN_TRANSCRIBIR:
            filas.append(dict(ID=id_, TITULO=tit, SINTESIS="", GRUPO=grupo, FECHA="", ARCHIVO_ALADI=f"{PDF}, págs. {pags[0]}–{pags[1]}",
                              PAGINAS=npag, LECTURA=SIN_TRANSCRIBIR[id_], LISTA="sí"))
            continue
        t = limpiar(bruto, False)
        (sal / "textos" / f"{id_}.txt").write_text(t, encoding="utf-8")
        ref = f"{PDF}, págs. {pags[0]}–{pags[1]}" if pags else f"{PDF}, págs. 1 y 121"
        filas.append(dict(ID=id_, TITULO=tit, SINTESIS="", GRUPO=grupo, FECHA="", ARCHIVO_ALADI=ref, PAGINAS=npag,
                          LECTURA="OCR", LISTA="sí" if lista else ""))
        lect = "texto (BACN)" if pags is None or id_ == "acuerdo" else "OCR"
        filas[-1]["LECTURA"] = lect
        textos.append(dict(id=id_, titulo=tit, sintesis="", grupo=grupo, fecha="", paginas=npag, lectura=lect,
                           tabla=lista, texto=t))
    cat = pd.DataFrame(filas)
    cat.to_csv(sal / "catalogo.csv", index=False, encoding="utf-8-sig")
    (sal / "textos.json").write_text(json.dumps(textos, ensure_ascii=False), encoding="utf-8")
    (sal / "indice.json").write_text(json.dumps([{k: v for k, v in t.items() if k != "texto"} for t in textos],
                                                ensure_ascii=False), encoding="utf-8")
    print("sacu:", len(cat), "documentos")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent / "datos" / "sacu_ley4560_ocr")

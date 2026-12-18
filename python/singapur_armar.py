"""Arma docs/singapur: Acuerdo de Libre Comercio MERCOSUR–Singapur en español, tal como lo aprobó Paraguay por la
Ley N° 7.522/2025. Texto: copias escaneadas del Ministerio de Relaciones Exteriores (Consulta de Tratados, tratado 1341),
una por capítulo o anexo, leídas con OCR (tesseract -l spa) en datos/singapur_ocr/<archivo>/p-N.pgm.txt.
Las listas arancelarias (Apéndices 2-A-1 y 2-A-2, 588 páginas de tablas) no se pasaron a texto.
Uso: python python/singapur_armar.py"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ace35_armar import limpiar  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
OCR = Path(__file__).resolve().parent / "datos" / "singapur_ocr"
ORDEN = Path(__file__).resolve().parent / "datos" / "singapur_orden.json"   # [archivo, título, URL del MRE, páginas]


def grupo(t):
    if t.startswith("Preámbulo") or t.lower().startswith("cap"):
        return "Acuerdo"
    m = re.search(r"(?:Anexo|Apéndice)\s+(\d+)", t)
    if m:
        n = int(m.group(1))
        return {2: "Comercio de bienes", 3: "Reglas de origen", 9: "Inversiones", 10: "Servicios", 11: "Servicios",
                13: "Contratación pública", 15: "Propiedad intelectual", 18: "Solución de controversias"}.get(n, "Otros anexos")
    if re.search(r"Anexo I\b|Inversiones", t):
        return "Inversiones"
    return "Servicios"


def pagina(p):
    ls = p.read_text(encoding="utf-8").splitlines()
    logo = [i for i, l in enumerate(ls[:20]) if re.search(r"MERCOSU[LR]", l)]
    if logo:                       # todo lo que está antes del logo del MERCOSUR es el sello de la página
        ls = ls[logo[0] + 1:]
    return "\n".join(l for l in ls if not l.strip() or any(c.isalpha() for c in l) or re.search(r"\d{4}\.\d{2}", l))


def main():
    sal = RAIZ / "docs" / "singapur"
    (sal / "textos").mkdir(parents=True, exist_ok=True)
    filas, textos, usados = [], [], {}
    for arch, tit, url, pags in json.loads(ORDEN.read_text(encoding="utf-8")):
        tit = re.sub(r"\s+", " ", tit.replace("Capitulo", "Capítulo")).strip()
        base = id_ = re.sub(r"[^a-z0-9]+", "_", tit.lower().translate(str.maketrans("áéíóúñ", "aeioun")))[:60].strip("_")
        usados[base] = usados.get(base, 0) + 1
        if usados[base] > 1:
            id_ = f"{base}_{usados[base]}"
        carpeta = OCR / arch.replace(".pdf", "")
        if not carpeta.exists():   # listas arancelarias: sin texto
            filas.append(dict(ID=id_, TITULO=tit + " (PDF escaneado, no se pasó a texto)", SINTESIS="", GRUPO="Listas arancelarias", FECHA="",
                              ARCHIVO_ALADI=f"MRE, {pags}", PAGINAS=re.sub(r"\D", "", pags), LECTURA="sin texto", LISTA="", ENLACE=""))
            continue
        ps = sorted(carpeta.glob("p-*.txt"), key=lambda p: int(re.search(r"p-(\d+)", p.name).group(1)))
        t = limpiar("\n".join(pagina(p) for p in ps), False)
        (sal / "textos" / f"{id_}.txt").write_text(t, encoding="utf-8")
        g = grupo(tit)
        filas.append(dict(ID=id_, TITULO=tit, SINTESIS="", GRUPO=g, FECHA="", ARCHIVO_ALADI=f"MRE, {pags}", PAGINAS=len(ps),
                          LECTURA="OCR", LISTA="", ENLACE=""))
        textos.append(dict(id=id_, titulo=tit, sintesis="", grupo=g, fecha="", paginas=len(ps), lectura="OCR", tabla=False, texto=t))
    pd.DataFrame(filas).to_csv(sal / "catalogo.csv", index=False, encoding="utf-8-sig")
    (sal / "textos.json").write_text(json.dumps(textos, ensure_ascii=False), encoding="utf-8")
    (sal / "indice.json").write_text(json.dumps([{k: v for k, v in t.items() if k != "texto"} for t in textos], ensure_ascii=False), encoding="utf-8")
    print("singapur:", len(filas), "documentos;", len(textos), "con texto")
    print(pd.DataFrame(filas).GRUPO.value_counts().to_dict())


if __name__ == "__main__":
    main()

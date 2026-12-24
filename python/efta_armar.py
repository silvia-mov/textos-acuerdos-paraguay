"""Arma docs/efta: Acuerdo de Libre Comercio MERCOSUR–AELC (EFTA), firmado en Río de Janeiro el 16/09/2025.
Textos: traducción oficial al español publicada por la Cancillería argentina (65 PDF escaneados con capa de OCR,
https://www.cancilleria.gob.ar/userfiles/ut/<archivo>.pdf), pasados a texto con `pdftotext -layout` y guardados en
datos/efta_cancilleria/. Las cuatro listas arancelarias (Anexos II a V, 149 a 340 páginas) no se pasan a texto: se enlazan.
Uso: python python/efta_armar.py"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ace35_armar import limpiar  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DATOS = Path(__file__).resolve().parent / "datos" / "efta_cancilleria"
URL = "https://www.cancilleria.gob.ar/userfiles/ut/{}.pdf"
REF = "Cancillería argentina (traducción oficial)"
ROMANOS = r"\b(i{1,3}|iv|v|vi{1,3}|ix|x|xi{1,3}|xiv|xv|xvi{1,3}|xix)\b"
LISTAS = {"7": "MERCOSUR", "8": "Islandia", "9": "Noruega", "10": "Suiza"}

ACENTOS = {"capitulo": "capítulo", "apendice": "apéndice", "obstaculos": "obstáculos", "tecnicos": "técnicos", "solucion": "solución",
           "contratacion": "contratación", "publica": "pública", "facilitacion": "facilitación", "declaracion": "declaración",
           "acumulacion": "acumulación", "especificos": "específicos", "clausula": "cláusula", "fisicas": "físicas",
           "geograficas": "geográficas", "vitivinicolas": "vitivinícolas", "investigacion": "investigación", "subcomision": "subcomisión",
           "electricos": "eléctricos", "electronicos": "electrónicos", "dialogos": "diálogos", "promocion": "promoción"}

SIMBOLOS = re.compile(r"[^\wÁÉÍÓÚáéíóúñÑüÜ\s.,;:()\-–\"«»“”/%°ºª'¿?¡!*§&+=]")


def basura(seg):
    """Restos del OCR de los sellos: muchos símbolos o «~», pocas letras."""
    s = seg.strip()
    if not s:
        return True
    if re.fullmatch(r"\(?[0-9a-zA-Z]{1,4}[.)]", s):     # marcas de numeración: «1.», «l.», «(a)»
        return False
    if "~" in s or "\\" in s:
        return True
    letras = len(re.findall(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]", s))
    return len(SIMBOLOS.findall(s)) / len(s) > 0.12 or (letras < 3 and not re.search(r"\d", s))


def depurar(t):
    out = []
    for linea in t.replace("\f", "\n").splitlines():
        segs = re.split(r"\s{6,}", linea.rstrip())
        buenos = [s for s in segs if not basura(s)]
        out.append("   ".join(s.strip() for s in buenos) if buenos else "")
    t = "\n".join(out)
    t = re.sub(r"ES COPIA FIEL DEL ORIGINAL.*", "", t, flags=re.S)      # sello y firma de la copia certificada
    t = re.sub(r"(ARTÍCUL|CAPÍTUL)0\s*(\d)", r"\1O \2", t)
    t = t.replace("GA TT", "GATT")
    t = re.sub(r"MERCO\s+SUR", "MERCOSUR", t)
    t = re.sub(r"(?m)^l\.(\s)", r"1.\1", t)
    t = re.sub(r"(?m)^1O\.", "10.", t)
    return t


def titulo(nombre):
    n = re.sub(r"^\d+\._", "", nombre).replace("_0", "")
    n = n.replace("_-_", ". ").replace("._", ". ").replace("_", " ").strip(". ")
    n = re.sub(ROMANOS, lambda m: m.group(1).upper(), n)
    n = re.sub(r"\bnmf\b", "NMF", n)
    for p in ("paraguay", "argentina", "brasil", "uruguay", "islandia", "liechtenstein", "noruega", "suiza", "mercosur", "omc"):
        n = re.sub(rf"\b{p}\b", p.upper() if p in ("mercosur", "omc") else p.capitalize(), n)
    for a, b in ACENTOS.items():
        n = re.sub(rf"\b{a}\b", b, n)
    n = n[0].upper() + n[1:]
    return re.sub(r"\. ([a-z])", lambda m: ". " + m.group(1).upper(), n)


def grupo(nombre):
    if nombre.startswith("capitulo") or nombre.startswith("0."):
        return "Acuerdo"
    if "anexo_i" in nombre and "anexo_i." not in nombre or "anexo_i_-" in nombre or "_del_anexo_i" in nombre:
        return "Reglas de origen"
    if "comercio_de_servicios" in nombre or re.search(r"anexo_x(ii|iii|iv)\.", nombre):
        return "Servicios"
    if "inversiones" in nombre:
        return "Inversiones"
    if "acta_de_entendimiento" in nombre:
        return "Actas de entendimiento"
    return "Otros anexos"


def orden(nombre):
    if nombre.startswith("capitulo"):
        return (0, int(re.search(r"capitulo_(\d+)", nombre).group(1)))
    return (1, int(nombre.split(".")[0]))


def main():
    sal = RAIZ / "docs" / "efta"
    (sal / "textos").mkdir(parents=True, exist_ok=True)
    pags = dict(l.rsplit(",", 1) for l in (DATOS / "paginas.csv").read_text(encoding="utf-8").split())
    nombres = sorted(pags, key=lambda n: (-1, 0) if n.startswith("0.") else orden(n))
    filas, textos = [], []
    for nom in nombres:
        num = nom.split(".")[0]
        if num in LISTAS:
            tit = f"{titulo(nom)} (PDF escaneado, {pags[nom]} páginas)"
            filas.append(dict(ID=re.sub(r"\W+", "_", nom).strip("_"), TITULO=tit, SINTESIS="", GRUPO="Listas arancelarias", FECHA="",
                              ARCHIVO_ALADI=REF, PAGINAS=pags[nom], LECTURA="PDF (Cancillería argentina)", LISTA=LISTAS[num], ENLACE=URL.format(nom)))
            continue
        id_ = re.sub(r"\W+", "_", re.sub(r"^\d+\._", "", nom)).strip("_")
        id_ = "preambulo" if nom.startswith("0.") else id_[:70]
        t = limpiar(depurar((DATOS / f"{nom}.txt").read_text(encoding="utf-8")), False)
        (sal / "textos" / f"{id_}.txt").write_text(t, encoding="utf-8")
        tit, gr = ("Preámbulo" if nom.startswith("0.") else titulo(nom)), grupo(nom)
        filas.append(dict(ID=id_, TITULO=tit, SINTESIS="", GRUPO=gr, FECHA="", ARCHIVO_ALADI=REF, PAGINAS=pags[nom],
                          LECTURA="OCR (Cancillería argentina)", LISTA="", ENLACE=""))
        textos.append(dict(id=id_, titulo=tit, sintesis="", grupo=gr, fecha="", paginas=pags[nom], lectura="OCR (Cancillería argentina)", tabla=False, texto=t))
    pd.DataFrame(filas).to_csv(sal / "catalogo.csv", index=False, encoding="utf-8-sig")
    (sal / "textos.json").write_text(json.dumps(textos, ensure_ascii=False), encoding="utf-8")
    (sal / "indice.json").write_text(json.dumps([{k: v for k, v in t.items() if k != "texto"} for t in textos], ensure_ascii=False), encoding="utf-8")
    print("efta:", len(filas), "documentos;", len(textos), "con texto")


if __name__ == "__main__":
    main()
    import efta_revision
    efta_revision.revisar()   # reemplaza la lectura con OCR por el texto del expediente del Senado

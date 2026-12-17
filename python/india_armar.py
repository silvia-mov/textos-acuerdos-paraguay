"""Arma docs/india: Acuerdo de Comercio Preferencial MERCOSUR–India, texto en español de la Ley N° 3.317/2007 (Paraguay),
tomado de la página de la ley en la BACN (datos/india_bacn_ley3317.txt). La ley aprueba el Acuerdo de 2004; sus Anexos I a V
(listas, origen, salvaguardias, controversias) se firmaron en 2005 y no figuran en ella.
Uso: python python/india_armar.py"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ace35_armar import limpiar  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
REF = "Ley N° 3.317/2007 (BACN)"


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
    pd.DataFrame(filas).to_csv(sal / "catalogo.csv", index=False, encoding="utf-8-sig")
    (sal / "textos.json").write_text(json.dumps(textos, ensure_ascii=False), encoding="utf-8")
    (sal / "indice.json").write_text(json.dumps([{k: v for k, v in t.items() if k != "texto"} for t in textos], ensure_ascii=False), encoding="utf-8")
    print("india:", len(filas), "documentos")


if __name__ == "__main__":
    main()

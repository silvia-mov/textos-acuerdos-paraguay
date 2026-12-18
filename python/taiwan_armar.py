"""Arma docs/taiwan: Acuerdo de Cooperación Económica Paraguay–Taiwán, texto en español de la Ley N° 5.932/2017,
tomado de la página de la ley en la BACN (datos/taiwan_bacn_ley5932.txt).
Uso: python python/taiwan_armar.py"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ace35_armar import limpiar  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
FUENTE = Path(__file__).resolve().parent / "datos" / "taiwan_bacn_ley5932.txt"
REF = "Ley N° 5.932/2017 (BACN)"
OCR_DEC = Path(__file__).resolve().parent / "datos" / "taiwan_decisiones_ocr"
MIC_DEC = Path(__file__).resolve().parent / "datos" / "taiwan_mic_decisiones"
# Decisiones del Comité Conjunto: texto en español de las copias firmadas del Ministerio de Asuntos Económicos de Taiwán
# (fta.trade.gov.tw/documents/paraguay-se2-1-fN.pdf), leídas con OCR. id, título, archivo, páginas, firma, vigencia
DECISIONES = [
    ("decision_1", "Decisión N° 1 – Funciones y reglas de procedimiento del Comité Conjunto", "f3", range(7, 13), "Taipéi, 12/06/2018", "desde la firma"),
    ("decision_2", "Decisión N° 2 – Puntos de contacto", "f4", [2], "Taipéi, 12/06/2018", "desde la firma"),
    ("decision_3", "Decisión N° 3 – Cupo libre de arancel de 50.000 t de azúcar en bruto y 10.000 t de azúcar refinada", "f5", [3, 4], "Taipéi, 12/02/2019; Asunción, 25/02/2019", "05/09/2019 (MIC)"),
    ("decision_4", "Decisión N° 4 – Concesiones de Taiwán para 30 productos (yerba mate, sésamo, aceites, galletas, jugos, entre otros)", "f5", range(10, 14), "Taipéi, 12/02/2019; Asunción, 25/02/2019", "05/09/2019 (MIC)"),
    ("decision_5", "Decisión N° 5 – Fideos de arroz en la lista de Paraguay", "f5", [19], "Taipéi, 12/02/2019; Asunción, 25/02/2019", "no verificada"),
    ("decision_6", "Decisión N° 6 – 13 productos en la lista de Paraguay", "f5", [23, 24], "Taipéi, 12/02/2019; Asunción, 25/02/2019", "no verificada"),
    ("decision_7", "Decisión N° 7 – Arancel cero en Taiwán para 11 productos (carne de cerdo, despojos bovinos, confitería, entre otros)", "f6", [5, 6], "Taipéi, 08/04/2021; Asunción, 22/04/2021", "15/01/2022 (MIC)"),
    ("decision_8", "Decisión N° 8 – 19 productos nuevos en la lista de Taiwán (carne de cerdo, miel, harina de trigo, prendas, entre otros)", "f8", [7, 8, 9], "Taipéi, 02/08/2024; Asunción, 27/08/2024", "05/07/2025 (MIC)"),
]


def decision(arch, paginas):
    t = "\n".join((OCR_DEC / f"{arch}-{n:0{2 if arch in ('f3', 'f5') else 1}d}.pgm.txt").read_text(encoding="utf-8") for n in paginas)
    t = re.sub(r"DECISI[ÓO]N N\W{0,3}\s*(\d)", r"DECISIÓN N° \1", t)
    return "\n".join(l for l in t.splitlines() if not re.fullmatch(r"\s*\d{1,2}\s*", l))


def main():
    L = [l.rstrip() for l in FUENTE.read_text(encoding="utf-8").splitlines()]
    S = [l.strip() for l in L]
    i_ac = next(k for k, l in enumerate(S) if l.startswith("“ACUERDO DE COOPERACIÓN"))
    i_a1 = next(k for k, l in enumerate(S) if l.startswith("“ANEXO I"))
    i_py = next(k for k, l in enumerate(S) if l.startswith("Lista de Productos de la República del Paraguay"))
    i_a2 = next(k for k, l in enumerate(S) if l.startswith("“ANEXO II"))
    i_fin = next(k for k, l in enumerate(S) if l.startswith("Artículo 2º.-"))
    partes = {
        "ley_5932": ("Ley N° 5.932/2017, que aprueba el Acuerdo (encabezado y artículos finales)", "Ley paraguaya",
                     "\n".join(L[:i_ac]) + "\n\n[...texto del Acuerdo y sus anexos...]\n\n" + "\n".join(L[i_fin:]) +
                     "\n\nPromulgada el 23/10/2017 y publicada el 26/10/2017 (SILpy, Congreso Nacional).", False),
        "acuerdo": ("Texto del Acuerdo de Cooperación Económica", "Acuerdo", "\n".join(L[i_ac:i_a1]), False),
        "anexo_1_taiwan": ("Anexo I – Lista de productos de Taiwán (con notas y cronogramas)", "Anexo I: listas de productos", "\n".join(L[i_a1:i_py]), True),
        "anexo_1_paraguay": ("Anexo I – Lista de productos de Paraguay", "Anexo I: listas de productos", "\n".join(L[i_py:i_a2]), True),
        "anexo_2": ("Anexo II – Reglas de origen", "Reglas de origen", "\n".join(L[i_a2:i_fin]), False),
    }
    for id_, tit, arch, pags, firma, vig in DECISIONES:
        partes[id_] = (tit, "Decisiones del Comité Conjunto", decision(arch, pags) + f"\n\n[Firma: {firma}. Vigencia: {vig}.]", False)
    sal = RAIZ / "docs" / "taiwan"
    (sal / "textos").mkdir(parents=True, exist_ok=True)
    (sal / "tablas").mkdir(exist_ok=True)
    filas, textos = [], []
    for id_, (tit, grupo, bruto, lista) in partes.items():
        t = limpiar(bruto, False)
        (sal / "textos" / f"{id_}.txt").write_text(t, encoding="utf-8")
        dec = id_.startswith("decision_")
        ref, lec = ("Ministerio de Asuntos Económicos de Taiwán, copia firmada", "OCR") if dec else (REF, "texto (BACN)")
        filas.append(dict(ID=id_, TITULO=tit, SINTESIS="", GRUPO=grupo, FECHA="", ARCHIVO_ALADI=ref, PAGINAS="",
                          LECTURA=lec, LISTA="sí" if lista else ""))
        textos.append(dict(id=id_, titulo=tit, sintesis="", grupo=grupo, fecha="", paginas="", lectura=lec,
                           tabla=lista, texto=t))
    pd.DataFrame(filas).to_csv(sal / "catalogo.csv", index=False, encoding="utf-8-sig")
    # Productos que suman las Decisiones 3, 4, 7 y 8, según la lista del MIC (mic.gov.py/lista-de-productos-de-la-republica-de-china-taiwan/)
    d = pd.concat([pd.read_csv(f, dtype=str, encoding="utf-8-sig").assign(DECISION=f.stem.split("_")[-1])
                   for f in sorted(MIC_DEC.glob("MIC_decision_*.csv"))])
    d.columns = ["HS_TAIWAN", "DESCRIPCION", "NOTA", "ARANCEL_2025", "PREFERENCIA", "SITUACION", "OBSERVACIONES", "DECISION"]
    d[["DECISION", "HS_TAIWAN", "DESCRIPCION", "ARANCEL_2025", "PREFERENCIA", "SITUACION", "NOTA"]].to_csv(
        sal / "tablas" / "decisiones_productos_taiwan.csv", index=False, encoding="utf-8-sig")
    (sal / "textos.json").write_text(json.dumps([t for t in textos if not t["tabla"]], ensure_ascii=False), encoding="utf-8")
    (sal / "indice.json").write_text(json.dumps([{k: v for k, v in t.items() if k != "texto"} for t in textos],
                                                ensure_ascii=False), encoding="utf-8")

    # Listas: código y descripción; para Taiwán, nota y cronograma de las Notas 2 y 3
    def lista(a, b):
        out, k = [], a
        while k < b:
            if re.fullmatch(r"\d{7,8}|\d{11}", S[k]) and k + 1 < b and re.search(r"[A-Za-zÁÉÍÓÚáéíóú]{3}", S[k + 1]):
                d, j = [S[k + 1]], k + 2
                while j < b and S[j] and not re.fullmatch(r"\d{7,8}|\d{11}", S[j]) and not S[j].startswith(("Ver Nota", "Nota ", "“ANEXO")):
                    d.append(S[j]); j += 1
                nota = S[j].replace("Ver ", "") if j < b and S[j].startswith("Ver Nota") else ""
                out.append([S[k], " ".join(d), nota]); k = j
            else:
                k += 1
        return out
    tw = lista(i_a1, next(k for k, l in enumerate(S) if l.startswith("Nota 1:")))
    crono = {}
    for nota, n in (("Nota 2", 6), ("Nota 3", 5)):
        a = next(k for k, l in enumerate(S) if l.startswith(nota + ":"))
        b = next((k for k in range(a + 1, i_py) if S[k].startswith("Nota ")), i_py)
        k = a
        while k < b:
            if re.fullmatch(r"\d{8}", S[k]):
                v = [x for x in S[k + 1:k + 1 + n + 2] if re.fullmatch(r"[\d,]+ ?%", x)][:n]
                crono[S[k]] = (nota, v)
            k += 1
    filas = []
    for cod, d, nota in tw:
        nt, v = crono.get(cod, ("", []))
        filas.append({"CODIGO_TAIWAN_2017": cod, "DESCRIPCION": d, "NOTA_EN_LA_LISTA": nota,
                      "CRONOGRAMA": nt, "DERECHO_POR_ETAPA": " → ".join(v)})
    pd.DataFrame(filas).to_csv(sal / "tablas" / "lista_productos_taiwan.csv", index=False, encoding="utf-8-sig")
    py = lista(i_py, i_a2)
    pd.DataFrame([{"CODIGO_PARAGUAY": c, "DESCRIPCION": d} for c, d, _ in py]).to_csv(
        sal / "tablas" / "lista_productos_paraguay.csv", index=False, encoding="utf-8-sig")
    print("taiwan:", len(partes), "documentos;", len(tw), "productos de Taiwán;", len(py), "de Paraguay;",
          len(crono), "con cronograma")


if __name__ == "__main__":
    main()

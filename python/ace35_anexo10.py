"""ACE 35, Anexo 10: arma las dos tablas de márgenes de preferencia iniciales (1996) entre Paraguay y Chile desde el texto
de la ALADI ya revisado (docs/ace35/textos/anexo_10.txt).

  chile_a_paraguay_margenes_iniciales_1996   lo que Chile dio a Paraguay
  paraguay_a_chile_margenes_iniciales_1996   lo que Paraguay dio a Chile; ALCANCE dice si la lista nombra a Paraguay o si
                                             el producto figura en la lista del MERCOSUR sin nombrar ningún país

Uso: python python/ace35_anexo10.py
"""
import re
from pathlib import Path

import pandas as pd

from csv_a_excel import convertir

DOCS = Path(__file__).resolve().parent.parent / "docs" / "ace35"
FUENTE = "Anexo 10 del Acuerdo (ALADI)"
CODIGO = re.compile(r"^(\d{4}(?:\.\d{1,2}){0,2})\s+(.*)")


def limpio(s):
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"(?<=[a-záéíóúñA-ZÑ])- (?=[a-záéíóúñA-ZÑ])", "", s)      # palabra cortada al final del renglón
    return re.sub(r"\s*\*{5,}\s*", ". ", s).strip(". ").replace(" *** ", ". ")


def leer():
    lado, hoja, filas, act = "", 0, [], None
    for l in (DOCS / "textos" / "anexo_10.txt").read_text(encoding="utf-8").split("\n"):
        if m := re.search(r"OTORGADAS POR (\w+) -ANEXO", l):
            lado = m[1]
            continue
        if re.fullmatch(r"\s{20,55}\d{1,3}\s*", l):                       # número de hoja
            hoja = int(l)
            continue
        if not l.strip() or "NALADI/SA" in l or "REGIMEN DEL" in l or re.match(r"\s+Porc\.", l):
            continue
        if m := CODIGO.match(l):
            if "(Cont." in m[2]:
                assert act and act["codigo"] == m[1], (m[1], hoja)        # sigue el mismo producto en otra hoja
                continue
            act = {"lado": lado, "codigo": m[1], "desc": m[2], "pref": [], "hoja": hoja}
            filas.append(act)
        elif m := re.fullmatch(r"\s{60,70}(\d{1,3})\s*", l):
            act["pref"].append([int(m[1]), ""])
        elif act and act["pref"] and len(l) - len(l.lstrip()) >= 70:
            act["pref"][-1][1] += " " + l.strip()
        elif act and not act["pref"]:
            act["desc"] += " " + l.strip()
        elif act:
            raise SystemExit(f"renglón sin ubicar, hoja {hoja}: {l}")
    return filas


def main():
    filas = leer()
    partida = {}
    for f in filas:                                                        # descripción de la partida, para «Los demás»
        if len(f["codigo"]) == 4:
            partida[f["codigo"]] = limpio(f["desc"])
    for lado, nombre in (("CHILE", "chile_a_paraguay"), ("MERCOSUR", "paraguay_a_chile")):
        t = []
        for f in filas:
            if f["lado"] != lado:
                continue
            for pref, obs in f["pref"]:
                nombra = "PARAGUAY" in obs.upper()
                alguno = re.search("ARGENTINA|BRASIL|URUGUAY", obs.upper())
                if not nombra and (alguno or lado == "CHILE" or len(f["pref"]) > 1):
                    continue
                t.append({"NALADISA_93": f["codigo"], "DESCRIPCION": limpio(f["desc"]), "PARTIDA": partida[f["codigo"][:4]],
                          "MARGEN_INICIAL_1996": pref, "OBSERVACION": limpio(obs)}
                         | ({"ALCANCE": "Nombra a Paraguay" if nombra else "Lista del MERCOSUR, sin nombrar país"} if lado == "MERCOSUR" else {})
                         | {"HOJA": f["hoja"], "FUENTE": FUENTE})
        d = pd.DataFrame(t)
        rep = d[d.NALADISA_93.duplicated(keep=False)]
        p = DOCS / "tablas" / f"{nombre}_margenes_iniciales_1996.csv"
        d.to_csv(p, index=False, encoding="utf-8-sig")
        convertir(p)
        print(nombre, len(d), d.MARGEN_INICIAL_1996.value_counts().to_dict(), d.get("ALCANCE", pd.Series(dtype=str)).value_counts().to_dict(), "repetidos:", list(rep.NALADISA_93))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Aggregate APA packaging registration numbers in the three downloaded PDFs.
Requires Poppler (pdftotext, pdfinfo). No network, no scheduled tasks, no raw IDs
written or printed. Validate the Flow column against the PDF when the layout
changes; this pattern was independently checked with pdfplumber on 710 pages.
Usage: python3 reproduce.py foreign_sep.pdf foreign_dec.pdf national_dec.pdf
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

PATTERN = re.compile(r"(?im)\bEmbalagens\s+(PT\d+)\s*$")

def extract(path: Path):
    if not path.is_file():
        raise ValueError(f"No se encuentra el PDF: {path.name}")
    pdf = subprocess.check_output(["pdftotext", "-layout", str(path), "-"], text=True)
    matches = PATTERN.findall(pdf)
    if not matches:
        raise ValueError(f"Sin coincidencias fiables en {path.name}. Revisar diseño del PDF.")
    ids = set(matches)
    info = subprocess.check_output(["pdfinfo", str(path)], text=True)
    pages = int(re.search(r"(?m)^Pages:\s*(\d+)", info).group(1))
    return ids, {"filas_envases": len(matches), "inscripciones_unicas": len(ids),
                 "filas_repetidas": len(matches) - len(ids), "paginas": pages,
                 "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("extranjeros_septiembre", type=Path)
    parser.add_argument("extranjeros_diciembre", type=Path)
    parser.add_argument("nacionales_diciembre", type=Path)
    args = parser.parse_args()
    for executable in ("pdftotext", "pdfinfo"):
        if not shutil.which(executable):
            parser.error(f"Falta {executable} (Poppler).")
    sept, stats1 = extract(args.extranjeros_septiembre)
    dec, stats2 = extract(args.extranjeros_diciembre)
    nat, stats3 = extract(args.nacionales_diciembre)
    union = dec | nat
    data = {"extranjeros_septiembre": stats1, "extranjeros_diciembre": stats2,
            "nacionales_diciembre": stats3,
            "variacion_neta": len(dec) - len(sept),
            "variacion_porcentual": round(100*(len(dec)-len(sept))/len(sept), 2),
            "aparecen_en_diciembre": len(dec-sept), "ausentes_en_diciembre": len(sept-dec),
            "comunes": len(sept&dec), "diciembre_union_unicas": len(union),
            "solapamiento_nacional_extranjero": len(dec&nat),
            "porcentaje_extranjeros_inscripciones": round(100*len(dec)/len(union), 2),
            "nota": "Inscripciones, no empresas. Diferencias entre instantáneas de la APA, no altas o bajas demostradas."}
    print(json.dumps(data, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()

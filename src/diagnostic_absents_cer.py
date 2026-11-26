"""Diagnostic 4 : les valeurs absentes viennent-elles d'images dont l'OCR echoue en entier ?"""
import csv
import statistics as st
from pathlib import Path
from extraction_eval import charger_verite, present_dans_ocr

SPLIT = "train"
DOSSIER = Path("data/processed/ocr_reduire_2500")
ids = Path("data/dev_list.txt").read_text(encoding="utf-8").split()

with open("reports/exp_reduire_2500.csv", encoding="utf-8-sig", newline="") as f:
    lignes = [{k.strip().lower(): v for k, v in r.items()} for r in csv.DictReader(f)]
print("Colonnes du CSV :", list(lignes[0]))
cer = {str(r["id"]).replace(".jpg", ""): float(r["cer"]) for r in lignes}

for champ in ("total", "date"):
    absents, presents = [], []
    for i in ids:
        ref = charger_verite(SPLIT, i)[champ]
        if not ref.strip():
            continue
        texte = (DOSSIER / f"{i}.txt").read_text(encoding="utf-8", errors="replace")
        (presents if present_dans_ocr(champ, ref, texte)[0] else absents).append(i)
    ca = [cer[i] for i in absents]
    cp = [cer[i] for i in presents]
    print(f"\n=== {champ} : {len(absents)} absents, {len(presents)} presents ===")
    print(f"CER median : absents {st.median(ca):.3f} | presents {st.median(cp):.3f}")
    print(f"absents avec CER >= 0,60 : {sum(c >= 0.60 for c in ca)}")
    print(f"absents avec CER de 0,30 a 0,60 : {sum(0.30 <= c < 0.60 for c in ca)}")
    print(f"absents avec CER < 0,30 : {sum(c < 0.30 for c in ca)}")
    print("absents avec CER < 0,30 (OCR correct ailleurs) :",
          [i for i in absents if cer[i] < 0.30][:10])

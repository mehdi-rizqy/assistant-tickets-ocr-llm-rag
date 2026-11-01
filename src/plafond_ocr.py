"""Plafond de l'OCR : quelle part des valeurs de reference figure dans le texte reconnu ?

Aucun extracteur ne peut retrouver une valeur absente du texte. Ces chiffres donnent donc
le maximum atteignable par les regles comme par le LLM (sur ces images, avec cet OCR).
"""
import csv
import statistics
from pathlib import Path

from extraction_eval import (CHAMPS, charger_verite, extraire_dates, extraire_montants,
                             parse_date, present_dans_ocr)

SPLIT = "train"
DOSSIER_OCR = Path("data/processed/ocr_reduire_2500")  # OCR avec le pipeline retenu

ids = Path("data/dev_list.txt").read_text(encoding="utf-8").split()
lignes, nb_montants, nb_dates = [], [], []
for i in ids:
    ref = charger_verite(SPLIT, i)
    texte = (DOSSIER_OCR / f"{i}.txt").read_text(encoding="utf-8", errors="replace")
    ligne = {"id": i}
    for c in CHAMPS:
        if not ref[c].strip():  # pas de reference : champ non evaluable
            ligne[c + "_exact"] = ligne[c + "_approx"] = None
            continue
        exact, approx = present_dans_ocr(c, ref[c], texte)
        ligne[c + "_exact"], ligne[c + "_approx"] = exact, approx
    ligne["tous_approx"] = all(ligne[c + "_approx"] for c in CHAMPS if ligne[c + "_approx"] is not None)
    lignes.append(ligne)
    nb_montants.append(len(extraire_montants(texte)))
    nb_dates.append(len(extraire_dates(texte)))

n = len(lignes)
print(f"Plafond de l'OCR sur {n} images (texte : {DOSSIER_OCR.name})\n")
print(f"{'champ':<10}{'present (exact)':>18}{'present (approx 0,90)':>24}")
for c in CHAMPS:
    evalues = [l for l in lignes if l[c + "_exact"] is not None]
    e = sum(l[c + "_exact"] for l in evalues)
    a = sum(l[c + "_approx"] for l in evalues)
    print(f"{c:<10}{e:>11} / {len(evalues):<4}{a:>17} / {len(evalues):<4}")
tous = sum(l["tous_approx"] for l in lignes)
print(f"\nLes 4 champs presents (approx) dans le meme document : {tous} / {n}")
print(f"Montants candidats par document : moyenne {statistics.mean(nb_montants):.1f}, "
      f"mediane {statistics.median(nb_montants)}")
print(f"Dates candidates par document   : moyenne {statistics.mean(nb_dates):.1f}, "
      f"mediane {statistics.median(nb_dates)}")
inconnues = sum(1 for i in ids if parse_date(charger_verite(SPLIT, i)["date"]) is None)
print(f"Dates de reference non reconnues : {inconnues}")

absents = [l["id"] for l in lignes if l["total_approx"] is False]
if absents:
    print(f"\nTotal absent du texte OCR ({len(absents)} images) :")
    for i in absents[:10]:
        print(f"   {i} : total de reference {charger_verite(SPLIT, i)['total']}")

Path("reports").mkdir(exist_ok=True)
with open("reports/plafond_ocr_dev.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(lignes[0].keys()))
    w.writeheader()
    w.writerows(lignes)
print("\nDetail enregistre dans reports/plafond_ocr_dev.csv")

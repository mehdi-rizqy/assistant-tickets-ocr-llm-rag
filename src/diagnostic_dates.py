"""Diagnostic 3 : que reste-t-il vraiment dans les dates 'perdues' ?"""
import re
from pathlib import Path
from extraction_eval import charger_verite, parse_date, present_dans_ocr

SPLIT = "train"
DOSSIER = Path("data/processed/ocr_reduire_2500")
ids = Path("data/dev_list.txt").read_text(encoding="utf-8").split()
MOIS = re.compile(r"JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC|DATE", re.I)
GENERIQUE = re.compile(r"\d{1,2}\D{0,3}\d{1,2}\D{0,3}\d{2,4}")


def un_chiffre_faux(a, b):
    return len(a) == len(b) and sum(x != y for x, y in zip(a, b)) <= 1


def formes(ref):
    iso = parse_date(ref)
    if iso is None:
        return set()
    a, m, j = iso.split("-")
    return {j + m + a, j + m + a[2:], str(int(j)) + str(int(m)) + a,
            str(int(j)) + str(int(m)) + a[2:]}


proches, a_voir = [], []
for i in ids:
    ref = charger_verite(SPLIT, i)["date"]
    if not ref.strip():
        continue
    texte = (DOSSIER / f"{i}.txt").read_text(encoding="utf-8", errors="replace")
    if present_dans_ocr("date", ref, texte)[0]:
        continue
    cibles = formes(ref)
    trouve = None
    for m in GENERIQUE.finditer(texte):
        chiffres = re.sub(r"\D", "", m.group(0))
        if any(un_chiffre_faux(chiffres, c) for c in cibles):
            trouve = m.group(0)
            break
    if trouve:
        proches.append((i, ref, trouve))
    else:
        lignes = [l.strip() for l in texte.splitlines() if MOIS.search(l)][:3]
        a_voir.append((i, ref, lignes))

print(f"Dates presque lues (un chiffre faux, separateur libre) : {len(proches)}")
for i, ref, t in proches:
    print(f"   {i} : {ref!r} -> {t!r}")
print(f"\nDates vraiment a regarder a l'oeil : {len(a_voir)}")
for i, ref, lignes in a_voir:
    print(f"   {i} : reference {ref!r} ; lignes candidates : {lignes}")

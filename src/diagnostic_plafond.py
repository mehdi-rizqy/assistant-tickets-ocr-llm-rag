"""Diagnostic : pourquoi des totaux et des dates sont-ils absents du texte OCR ?

Pour chaque valeur absente, on cherche une version "souple" (separateurs ou espaces inattendus) :
- retrouvee en version souple : le texte contient la valeur, mais mon extraction est trop stricte ;
- introuvable : l'OCR a vraiment abime la valeur.
"""
import re
from pathlib import Path

from extraction_eval import (charger_verite, extraire_dates, extraire_montants,
                             parse_date, parse_montant, present_dans_ocr)

SPLIT = "train"
DOSSIER_OCR = Path("data/processed/ocr_reduire_2500")
ids = Path("data/dev_list.txt").read_text(encoding="utf-8").split()


def motif_total_souple(ref):
    v = parse_montant(ref)
    if v is None:
        return None
    entier, dec = f"{v:.2f}".split(".")
    return re.compile(rf"(?<!\d){entier}[\s.,:;]{{0,2}}{dec}(?!\d)")


def motif_date_souple(ref):
    iso = parse_date(ref)
    if iso is None:
        return None
    a, m, j = iso.split("-")
    return re.compile(rf"(?<!\d)0?{int(j)}\D{{0,3}}0?{int(m)}\D{{0,3}}(?:{a}|{a[2:]})(?!\d)")


def lignes_avec(texte, mot):
    return [l.strip() for l in texte.splitlines() if mot in l.upper()][:2]


absents = {"total": [], "date": []}
for i in ids:
    ref = charger_verite(SPLIT, i)
    texte = (DOSSIER_OCR / f"{i}.txt").read_text(encoding="utf-8", errors="replace")
    for champ, motif_fn, extraire in (("total", motif_total_souple, extraire_montants),
                                      ("date", motif_date_souple, extraire_dates)):
        exact, _ = present_dans_ocr(champ, ref[champ], texte)
        if exact:
            continue
        motif = motif_fn(ref[champ])
        m = motif.search(texte) if motif else None
        absents[champ].append({"id": i, "ref": ref[champ], "souple": m.group(0) if m else None,
                               "lus": extraire(texte), "texte": texte})

n = len(ids)
for champ, mot, pluriel in (("total", "TOTAL", "TOTAUX"), ("date", "DATE", "DATES")):
    liste = absents[champ]
    souples = [a for a in liste if a["souple"]]
    perdus = [a for a in liste if not a["souple"]]
    print(f"\n=== {pluriel} absents du texte (extraction stricte) : {len(liste)} / {n} ===")
    print(f"   retrouves en version souple : {len(souples)}  (mon extraction est trop stricte)")
    print(f"   introuvables                : {len(perdus)}  (valeur abimee par l'OCR)")
    if souples:
        print(f"\n   Exemples retrouves en version souple (reference -> texte lu) :")
        for a in souples[:5]:
            print(f"      {a['id']} : {a['ref']!r} -> {a['souple']!r}")
    if perdus:
        print(f"\n   Exemples introuvables :")
        for a in perdus[:5]:
            print(f"      {a['id']} : reference {a['ref']!r}")
            print(f"         valeurs lues : {a['lus'][:6]}")
            print(f"         lignes '{mot}' de l'OCR : {lignes_avec(a['texte'], mot)}")

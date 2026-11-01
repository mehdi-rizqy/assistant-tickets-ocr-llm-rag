"""Diagnostic 2 : comment s'expliquent les totaux et les dates absents du texte OCR ?

Categories testees dans cet ordre :
- separateurs : la valeur est la, avec des espaces ou separateurs inattendus ("53. 60") ;
- confusion   : la valeur est la, avec des lettres a la place de chiffres ("I93,OO") ;
- arrondi     : (totaux) un montant lu est a 0,05 pres de la reference ;
- perdu       : rien de tout cela, la valeur est vraiment perdue.
"""
import re
from pathlib import Path

from extraction_eval import (charger_verite, extraire_montants, parse_date,
                             parse_montant, present_dans_ocr)

SPLIT = "train"
DOSSIER_OCR = Path("data/processed/ocr_reduire_2500")
ids = Path("data/dev_list.txt").read_text(encoding="utf-8").split()

CONF = {"0": "[0OoDQ]", "1": "[1IlLi|!]", "2": "[2Zz]", "5": "[5Ss]",
        "6": "[6Gb]", "8": "[8B]", "9": "[9gq]"}


def classes(chiffres):
    """Remplace chaque chiffre par la liste des caracteres que l'OCR peut confondre avec lui."""
    return "".join(CONF.get(c, c) for c in chiffres)


def total_separateurs(ref):
    v = parse_montant(ref)
    if v is None:
        return None
    entier, dec = f"{v:.2f}".split(".")
    return re.compile(rf"(?<!\d){entier}[\s.,:;]{{0,2}}{dec}(?!\d)")


def total_confusion(ref):
    v = parse_montant(ref)
    if v is None:
        return None
    entier, dec = f"{v:.2f}".split(".")
    return re.compile(rf"(?<![0-9]){classes(entier)}[\s.,:;]{{0,2}}{classes(dec)}(?![0-9])")


def date_separateurs(ref):
    iso = parse_date(ref)
    if iso is None:
        return None
    a, m, j = iso.split("-")
    return re.compile(rf"(?<!\d)0?{int(j)}\D{{0,3}}0?{int(m)}\D{{0,3}}(?:{a}|{a[2:]})(?!\d)")


def date_confusion(ref):
    iso = parse_date(ref)
    if iso is None:
        return None
    a, m, j = iso.split("-")
    sep = r"[^0-9A-Za-z]{0,3}"
    jj, mm = classes(str(int(j))), classes(str(int(m)))
    return re.compile(rf"(?<![0-9])[0OoDQ]?{jj}{sep}[0OoDQ]?{mm}{sep}"
                      rf"(?:{classes(a)}|{classes(a[2:])})(?![0-9])")


def categorie(champ, ref, texte):
    fonctions = ((("separateurs", total_separateurs), ("confusion", total_confusion))
                 if champ == "total" else
                 (("separateurs", date_separateurs), ("confusion", date_confusion)))
    for nom, fn in fonctions:
        motif = fn(ref)
        m = motif.search(texte) if motif else None
        if m:
            return nom, m.group(0)
    if champ == "total":
        v = parse_montant(ref)
        proches = [x for x in extraire_montants(texte) if v is not None and 0 < abs(x - v) <= 0.05]
        if proches:
            return "arrondi", f"lu {proches[0]:.2f}"
    return "perdu", None


resultats = {"total": [], "date": []}
for i in ids:
    ref = charger_verite(SPLIT, i)
    texte = (DOSSIER_OCR / f"{i}.txt").read_text(encoding="utf-8", errors="replace")
    for champ in ("total", "date"):
        if not ref[champ].strip():
            continue
        exact, _ = present_dans_ocr(champ, ref[champ], texte)
        if not exact:
            cat, extrait = categorie(champ, ref[champ], texte)
            resultats[champ].append((i, ref[champ], cat, extrait))

n = len(ids)
for champ, titre in (("total", "TOTAUX"), ("date", "DATES")):
    liste = resultats[champ]
    print(f"\n=== {titre} absents (lecture stricte) : {len(liste)} / {n} ===")
    for cat in ("separateurs", "confusion", "arrondi", "perdu"):
        sous = [x for x in liste if x[2] == cat]
        if not sous:
            continue
        print(f"   {cat:<12}: {len(sous)}")
        if cat != "perdu":
            for i, ref, _, extrait in sous[:4]:
                print(f"      {i} : reference {ref!r} -> {extrait!r}")
    perdus = [x[0] for x in liste if x[2] == "perdu"]
    if perdus:
        print(f"   images perdues (a regarder a l'oeil) : {perdus[:8]}")

les_deux = {x[0] for x in resultats["total"]} & {x[0] for x in resultats["date"]}
print(f"\nImages ou le total ET la date sont absents : {len(les_deux)}")

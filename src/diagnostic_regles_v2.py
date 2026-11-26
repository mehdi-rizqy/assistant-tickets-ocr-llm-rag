"""Diagnostic des regressions de la v2 (exploratoire, non commite)."""
import csv
from pathlib import Path

from extracteur_regles import ARRET, ENREG, SUFFIXES, TITRE, eligible, lignes_de

DOSSIER = Path("data/processed/ocr_reduire_2500")
rows = {r["id"]: r for r in csv.DictReader(open("reports/extraction_regles_v2_dev.csv", encoding="utf-8"))}
LOG = []


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    LOG.append(s)


P("=== A. correct alors que la valeur n'est pas 'presente' (plafond) ===")
for i, r in rows.items():
    for c in ("company", "address"):
        if r[c + "_ok"] == "True" and r[c + "_present"] == "False":
            P(f"{i} {c} : ref {r[c + '_ref'][:90]!r}\n      pred {r[c + '_pred'][:90]!r}")


def flags(l):
    alpha = sum(ch.isalpha() for ch in l)
    return (f"S={int(bool(SUFFIXES.search(l)))} E={int(bool(ENREG.search(l)))} "
            f"T={int(bool(TITRE.search(l)))} A={int(bool(ARRET.search(l)))} "
            f"elig={int(eligible(l))} alpha={alpha}/{len(l)}")


P("\n=== B. lignes OCR et filtres, tickets casses ===")
for i in ["X51006327978", "X51006620189", "X51005757323", "X51006502531",
          "X51006557202", "X51005719899", "X51006008197", "X51005447860"]:
    r = rows[i]
    P(f"\n##### {i}")
    P(f"  company : ref {r['company_ref'][:50]!r} | pred {r['company_pred'][:50]!r}")
    P(f"  address : ref {r['address_ref'][:70]!r}")
    P(f"            pred {r['address_pred'][:70]!r}")
    t = (DOSSIER / f"{i}.txt").read_text(encoding="utf-8", errors="replace")
    for k, l in enumerate(lignes_de(t)[:10]):
        P(f"  {k:>2} | {l[:52]:<52} | {flags(l)}")

Path("reports/diag_regles_v2.txt").write_text("\n".join(LOG), encoding="utf-8")
print("\nEcrit dans reports/diag_regles_v2.txt")

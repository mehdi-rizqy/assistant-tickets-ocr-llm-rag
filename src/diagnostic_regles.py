"""Diagnostic des erreurs de la v1 (exploratoire, non commite)."""
import csv
from pathlib import Path

from extraction_eval import comparer, parse_montant
from extracteur_regles import candidats_dates, lignes_de, RE_MONTANT

DOSSIER = Path("data/processed/ocr_reduire_2500")
rows = list(csv.DictReader(open("reports/extraction_regles_v1_dev.csv", encoding="utf-8")))
LOG = []


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    LOG.append(s)


def texte(i):
    return (DOSSIER / f"{i}.txt").read_text(encoding="utf-8", errors="replace")


def lignes_avec(t, valeur):
    out = []
    for l in lignes_de(t):
        for m in RE_MONTANT.finditer(l):
            v = parse_montant(m.group(0))
            if v is not None and abs(v - valeur) < 0.005:
                out.append(l[:90])
                break
    return out[:2]


P("=== A. similarite reelle de comparer sur les erreurs company/address (valeur presente) ===")
for c in ("company", "address"):
    sims = []
    for r in rows:
        if r[c + "_ok"] == "False" and r[c + "_present"] == "True" and r[c + "_pred"]:
            ok, sim = comparer(c, r[c + "_ref"], r[c + "_pred"])
            sims.append((sim, r["id"], ok))
    sims.sort(reverse=True)
    P(f"{c} : {len(sims)} erreurs avec valeur presente et prediction non vide")
    for sim, i, ok in sims[:8]:
        P(f"   {i} sim={sim:.3f} ok={ok}")

P("\n=== B. dates : mauvaise valeur alors que la reference est presente ===")
for r in rows:
    if r["date_ok"] == "False" and r["date_present"] == "True":
        P(f"{r['id']} : ref {r['date_ref']!r} | pred {r['date_pred']!r}")
        for l in lignes_de(texte(r["id"])):
            if candidats_dates(l):
                P("      ligne :", l[:100])

P("\n=== C. totaux : mauvaise valeur alors que la reference est presente ===")
for r in rows:
    if r["total_ok"] == "False" and r["total_present"] == "True" and r["total_pred"]:
        t = texte(r["id"])
        v_ref, v_pred = parse_montant(r["total_ref"]), float(r["total_pred"])
        P(f"{r['id']} : ref {r['total_ref']!r} | pred {r['total_pred']!r}")
        P("      ligne(s) du predit  :", lignes_avec(t, v_pred))
        P("      ligne(s) de la ref  :", lignes_avec(t, v_ref))

P("\n=== D. entreprises : 8 plus mauvaises similarites (valeur presente) ===")
pires = []
for r in rows:
    if r["company_ok"] == "False" and r["company_present"] == "True" and r["company_pred"]:
        pires.append((comparer("company", r["company_ref"], r["company_pred"])[1], r))
pires.sort(key=lambda x: x[0])
for sim, r in pires[:8]:
    P(f"{r['id']} sim={sim:.2f} : ref {r['company_ref']!r} | pred {r['company_pred']!r}")
    for l in lignes_de(texte(r["id"]))[:5]:
        P("      |", l[:90])

P("\n=== E. adresses : 6 plus mauvaises similarites (valeur presente) ===")
pires = []
for r in rows:
    if r["address_ok"] == "False" and r["address_present"] == "True" and r["address_pred"]:
        pires.append((comparer("address", r["address_ref"], r["address_pred"])[1], r))
pires.sort(key=lambda x: x[0])
for sim, r in pires[:6]:
    P(f"{r['id']} sim={sim:.2f}\n   ref  : {r['address_ref'][:100]!r}\n   pred : {r['address_pred'][:100]!r}")
    for l in lignes_de(texte(r["id"]))[:7]:
        P("      |", l[:90])

Path("reports/diag_regles_v1.txt").write_text("\n".join(LOG), encoding="utf-8")
print("\nEcrit dans reports/diag_regles_v1.txt")

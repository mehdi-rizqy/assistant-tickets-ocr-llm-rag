"""Mesure de l'extracteur par regles sur les 100 images de developpement."""
import csv
import sys
from pathlib import Path

from extraction_eval import CHAMPS, charger_verite, comparer, present_dans_ocr
from extracteur_regles import extraire, tous_montants

VERSION = sys.argv[1] if len(sys.argv) > 1 else "v1"
SPLIT = "train"
SEUIL = 0.90
DOSSIER = Path(sys.argv[2] if len(sys.argv) > 2 else "data/processed/ocr_reduire_2500")
ids = Path("data/dev_list.txt").read_text(encoding="utf-8").split()

lignes = []
for i in ids:
    ref = charger_verite(SPLIT, i)
    texte = (DOSSIER / f"{i}.txt").read_text(encoding="utf-8", errors="replace")
    pred = extraire(texte)
    mt = tous_montants(texte)
    pred_base = f"{max(mt):.2f}" if mt else None
    l = {"id": i}
    for c in CHAMPS:
        if not ref[c].strip():
            l.update({c + "_ref": "", c + "_pred": pred[c], c + "_ok": None, c + "_exact": None, c + "_sim": None, c + "_present": None})
            continue
        exact, sim = comparer(c, ref[c], pred[c])
        ok = exact if c in ("total", "date") else sim >= SEUIL
        l.update({c + "_ref": ref[c], c + "_pred": pred[c], c + "_ok": ok, c + "_exact": exact, c + "_sim": round(sim, 3),
                  c + "_present": present_dans_ocr(c, ref[c], texte)[1]})
    ok_b, _ = comparer("total", ref["total"], pred_base)
    l["total_base_ok"] = ok_b
    lignes.append(l)

print(f"Extracteur par regles {VERSION} sur {len(ids)} images de developpement (texte reduire_2500)\n")
print(f"{'champ':<9}{'correct':>10}{'%':>7}{'plafond':>10}{'cond. au plafond':>20}{'au-dessus plafond':>19}")
for c in CHAMPS:
    ev = [l for l in lignes if l[c + "_ok"] is not None]
    n = len(ev)
    ok = sum(l[c + "_ok"] for l in ev)
    pres = [l for l in ev if l[c + "_present"]]
    ok_pres = sum(l[c + "_ok"] for l in pres)
    anomalie = sum(1 for l in ev if l[c + "_ok"] and not l[c + "_present"])
    print(f"{c:<9}{ok:>5}/{n:<4}{100*ok/n:>6.0f}%{len(pres):>10}{ok_pres:>12}/{len(pres):<7}{anomalie:>12}")

print("\nExactitude stricte (egalite apres normalisation) :",
      {c: sum(1 for l in lignes if l[c + "_exact"]) for c in ("company", "address")})
tous = sum(all(l[c + "_ok"] for c in CHAMPS if l[c + "_ok"] is not None) for l in lignes)
print(f"\n4 champs corrects dans le meme document : {tous} / {len(ids)}")
print(f"Baseline triviale du total (plus grand montant) : {sum(l['total_base_ok'] for l in lignes)} / {len(ids)}")

for c in CHAMPS:
    ev = [l for l in lignes if l[c + "_ok"] is False]
    absent = [l for l in ev if not l[c + "_present"]]
    vide = [l for l in ev if l[c + "_present"] and not l[c + "_pred"]]
    fausse = [l for l in ev if l[c + "_present"] and l[c + "_pred"]]
    print(f"\n=== {c} : {len(ev)} erreurs = {len(absent)} valeur absente de l'OCR | "
          f"{len(vide)} rien renvoye | {len(fausse)} mauvaise valeur ===")
    for l in fausse[:6]:
        print(f"   {l['id']} : attendu {l[c + '_ref']!r} | predit {l[c + '_pred']!r}")
    for l in vide[:3]:
        print(f"   {l['id']} : attendu {l[c + '_ref']!r} | rien renvoye")

chemin = f"reports/extraction_regles_{VERSION}_dev.csv"
with open(chemin, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(lignes[0]))
    w.writeheader()
    w.writerows(lignes)
print(f"\nDetail enregistre dans {chemin}")

"""Mesure de l'extracteur LLM sur les 100 images de developpement, avec le critere de 3.1 (comme mesure_regles.py)
et comparaison ticket par ticket avec les regles. Lecture seule : ne relance aucun LLM, aucun test.
Usage : python src/mesure_llm.py [fichier_predictions] [version_regles]"""
import csv
import json
import sys
from pathlib import Path

from extraction_eval import CHAMPS, charger_verite, comparer, present_dans_ocr

PRED = Path(sys.argv[1] if len(sys.argv) > 1 else "reports/resultats_llm_dev.json")
REGLES = sys.argv[2] if len(sys.argv) > 2 else "v2b"
SPLIT = "train"
SEUIL = 0.90          # critere de 3.1
SEUIL_35 = 0.80       # critere de 3.5, rapporte a titre secondaire
DOSSIER = Path(sys.argv[3] if len(sys.argv) > 3 else "data/processed/ocr_reduire_2500")   # texte OCR que le LLM a lu
LISTE = sys.argv[4] if len(sys.argv) > 4 else "data/dev_list.txt"   # liste des tickets mesures
ids = Path(LISTE).read_text(encoding="utf-8").split()
preds = json.loads(PRED.read_text(encoding="utf-8"))

manquants = [i for i in ids if i not in preds]
echecs = [i for i in ids if i in preds and "error" in preds[i]]
print(f"Texte OCR du plafond : {DOSSIER}")
print(f"Extracteur LLM : {len(ids) - len(manquants)} predictions sur {len(ids)} images ; "
      f"{len(echecs)} echecs d'extraction (comptes comme faux) : {echecs} ; sans prediction : {manquants}\n")

lignes = []
for i in ids:
    ref = charger_verite(SPLIT, i)
    texte = (DOSSIER / f"{i}.txt").read_text(encoding="utf-8", errors="replace")
    p = preds.get(i, {})
    l = {"id": i, "echec": "error" in p or i not in preds}
    for c in CHAMPS:
        pred = None if l["echec"] else p.get(c)
        if pred is not None and not isinstance(pred, str):
            pred = str(pred)
        if not ref[c].strip():
            l.update({c + "_ref": "", c + "_pred": pred, c + "_ok": None, c + "_ok80": None, c + "_present": None})
            continue
        exact, sim = comparer(c, ref[c], pred)
        ok = exact if c in ("total", "date") else sim >= SEUIL
        ok80 = exact if c in ("total", "date") else sim >= SEUIL_35
        l.update({c + "_ref": ref[c], c + "_pred": pred, c + "_ok": ok, c + "_ok80": ok80,
                  c + "_exact": exact, c + "_sim": round(sim, 3),
                  c + "_present": present_dans_ocr(c, ref[c], texte)[1]})
    lignes.append(l)

print(f"{'champ':<9}{'correct':>10}{'%':>7}{'plafond':>10}{'cond. au plafond':>20}{'au-dessus plafond':>19}{'seuil 0,80 (3.5)':>18}")
for c in CHAMPS:
    ev = [l for l in lignes if l[c + "_ok"] is not None]
    n = len(ev)
    ok = sum(l[c + "_ok"] for l in ev)
    pres = [l for l in ev if l[c + "_present"]]
    ok_pres = sum(l[c + "_ok"] for l in pres)
    anomalie = sum(1 for l in ev if l[c + "_ok"] and not l[c + "_present"])
    ok80 = sum(l[c + "_ok80"] for l in ev)
    print(f"{c:<9}{ok:>5}/{n:<4}{100 * ok / n:>6.0f}%{len(pres):>10}{ok_pres:>12}/{len(pres):<7}{anomalie:>12}{ok80:>14}/{n}")
tous = sum(all(l[c + "_ok"] for c in CHAMPS if l[c + "_ok"] is not None) for l in lignes)
print(f"\n4 champs corrects dans le meme document : {tous} / {len(ids)}")

for c in CHAMPS:
    ev = [l for l in lignes if l[c + "_ok"] is False]
    absent = [l for l in ev if not l[c + "_present"]]
    vide = [l for l in ev if l[c + "_present"] and not l[c + "_pred"]]
    fausse = [l for l in ev if l[c + "_present"] and l[c + "_pred"]]
    print(f"=== {c} : {len(ev)} erreurs = {len(absent)} valeur absente de l'OCR | {len(vide)} rien renvoye | {len(fausse)} mauvaise valeur ===")
    for l in fausse[:5]:
        print(f"   {l['id']} : attendu {l[c + '_ref'][:60]!r} | predit {str(l[c + '_pred'])[:60]!r}")

chemin_r = Path(f"reports/extraction_regles_{REGLES}_dev.csv")
if chemin_r.exists():
    with open(chemin_r, encoding="utf-8") as f:
        R = {r["id"]: r for r in csv.DictReader(f)}
    print(f"\n=== Comparaison ticket par ticket : LLM contre regles {REGLES} (critere de 3.1, 100 images de developpement) ===")
    print(f"{'champ':<9}{'les deux':>9}{'LLM seul':>10}{'regles seules':>15}{'aucun':>7}{'ecart LLM-regles (points)':>28}")
    for c in CHAMPS:
        both = llm = reg = non = 0
        for l in lignes:
            if l[c + "_ok"] is None:
                continue
            a, b = l[c + "_ok"], R[l["id"]][c + "_ok"] == "True"
            both += a and b
            llm += a and not b
            reg += b and not a
            non += (not a) and (not b)
        n = both + llm + reg + non
        print(f"{c:<9}{both:>9}{llm:>10}{reg:>15}{non:>7}{100 * (llm - reg) / n:>+28.0f}")
    both4 = sum(1 for l in lignes if all(l[c + "_ok"] for c in CHAMPS if l[c + "_ok"] is not None)
                and all(R[l["id"]][c + "_ok"] == "True" for c in CHAMPS if l[c + "_ok"] is not None))
    print(f"4 champs : LLM {tous}, regles {sum(all(r[c + '_ok'] == 'True' for c in CHAMPS if r[c + '_ok'] != '') for r in R.values())}, les deux {both4}")
else:
    print(f"\n(pas de {chemin_r} : comparaison aux regles ignoree)")

chemin = Path(f"reports/extraction_{PRED.stem}.csv")
with open(chemin, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=sorted({k for l in lignes for k in l}))
    w.writeheader()
    w.writerows(lignes)
print(f"\nDetail enregistre dans {chemin}")

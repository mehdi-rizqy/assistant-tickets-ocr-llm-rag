"""Evaluation finale 3.6 (et validation sur le developpement) : regles v2b contre LLM v2, critere de 3.1.
Usage : python src/evaluer_comparaison.py --split test --liste data/test247_list.txt --ocr data/processed/test_ocr_reduire_2500
        --llm-brut reports/resultats_llm_test_v2.json --llm-pp reports/resultats_llm_test_v2_P.json --prefixe test247
        [--temps reports/resultats_llm_test_v2_temps.csv]
Regle de decision Q2 (reports/protocole_3-6.md) : ecart apparie LLM - regles, IC a 95 % par bootstrap (2000, graine 42),
test du signe exact ; IC > 0 : LLM meilleur ; IC < 0 : regles meilleures ; sinon difference non demontree."""
import argparse
import csv
import json
import math
import random
import statistics as st
import time
from pathlib import Path

from extraction_eval import CHAMPS, charger_verite, comparer, present_dans_ocr
from extracteur_regles import extraire, tous_montants

SEUIL, BOOT, GRAINE = 0.90, 2000, 42
ap = argparse.ArgumentParser()
ap.add_argument("--split", required=True, choices=["train", "test"])
ap.add_argument("--liste", required=True)
ap.add_argument("--ocr", required=True)
ap.add_argument("--llm-brut", required=True)
ap.add_argument("--llm-pp", required=True)
ap.add_argument("--prefixe", required=True)
ap.add_argument("--temps")
a = ap.parse_args()

LOG = []


def P(s=""):
    print(s)
    LOG.append(s)


ids = Path(a.liste).read_text(encoding="utf-8").split()
brut = json.loads(Path(a.llm_brut).read_text(encoding="utf-8"))
pp = json.loads(Path(a.llm_pp).read_text(encoding="utf-8"))
refs = {i: charger_verite(a.split, i) for i in ids}
textes = {i: (Path(a.ocr) / f"{i}.txt").read_text(encoding="utf-8", errors="replace") for i in ids}
manquants = [i for i in ids if i not in brut or i not in pp]
if manquants:
    raise SystemExit(f"predictions LLM manquantes pour {len(manquants)} tickets, par exemple {manquants[:3]}")


def juge(c, ref, pred):
    if not ref.strip():
        return None
    if pred is not None and not isinstance(pred, str):
        pred = str(pred)
    exact, sim = comparer(c, ref, pred)
    return bool(exact) if c in ("date", "total") else bool(sim >= SEUIL)


# predictions de chaque bras
t0 = time.perf_counter()
regles = {i: extraire(textes[i]) for i in ids}
ms_regles = (time.perf_counter() - t0) / len(ids) * 1000


def depuis_llm(D):
    return {i: {c: (None if "error" in D[i] else D[i].get(c)) for c in CHAMPS} for i in ids}


def baseline_total(i):
    m = tous_montants(textes[i])
    return f"{max(m):.2f}" if m else None


PRED = {"regles_v2b": regles, "llm_v2_brut": depuis_llm(brut), "llm_v2_pp": depuis_llm(pp)}
OK = {arm: {i: {c: juge(c, refs[i][c], PRED[arm][i][c]) for c in CHAMPS} for i in ids} for arm in PRED}
PRES = {i: {c: (present_dans_ocr(c, refs[i][c], textes[i])[1] if refs[i][c].strip() else None) for c in CHAMPS} for i in ids}
base = {i: juge("total", refs[i]["total"], baseline_total(i)) for i in ids}


def quatre(arm, i):
    return all(OK[arm][i][c] for c in CHAMPS if OK[arm][i][c] is not None)


P(f"=== Evaluation : {a.liste} ({len(ids)} tickets), split {a.split}, texte OCR {a.ocr} ===")
P("Critere de 3.1 : date et total exacts ; similarite >= 0,90 pour company et address.\n")
P(f"{'bras':<14}{'champ':<9}{'correct':>9}{'%':>6}{'plafond':>9}{'cond. plafond':>16}{'hors plafond':>14}")
for arm in PRED:
    for c in CHAMPS:
        ev = [i for i in ids if OK[arm][i][c] is not None]
        ok = sum(OK[arm][i][c] for i in ev)
        pres = [i for i in ev if PRES[i][c]]
        okp = sum(OK[arm][i][c] for i in pres)
        hors = sum(1 for i in ev if OK[arm][i][c] and not PRES[i][c])
        P(f"{arm:<14}{c:<9}{ok:>5}/{len(ev):<3}{100 * ok / len(ev):>6.0f}{len(pres):>9}{okp:>11}/{len(pres):<4}{hors:>14}")
    P(f"{arm:<14}{'4 champs':<9}{sum(quatre(arm, i) for i in ids):>5}/{len(ids):<3}")
plaf4 = sum(all(PRES[i][c] for c in CHAMPS if PRES[i][c] is not None) for i in ids)
P(f"Plafond de l'OCR : les 4 champs sont presents (approx 0,90) dans le meme texte pour {plaf4} / {len(ids)} tickets")
ev_t = [i for i in ids if base[i] is not None]
P(f"\nBaseline triviale du total (plus grand montant) : {sum(base[i] for i in ev_t)} / {len(ev_t)}")

P("\n=== Erreurs : valeur absente de l'OCR | rien renvoye | mauvaise valeur ===")
for arm in PRED:
    for c in CHAMPS:
        err = [i for i in ids if OK[arm][i][c] is False]
        ab = [i for i in err if not PRES[i][c]]
        vide = [i for i in err if PRES[i][c] and not PRED[arm][i][c]]
        P(f"{arm:<14}{c:<9}{len(err):>4} erreurs = {len(ab)} | {len(vide)} | {len(err) - len(ab) - len(vide)}")
echecs = [i for i in ids if "error" in pp[i]]
P(f"\nEchecs d'extraction du LLM (comptes comme faux) : {len(echecs)} {echecs[:10]}")


def signe(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, j) for j in range(k + 1)) / 2 ** n)


def compare(x, y):
    """x = regles, y = LLM (listes de bool). Renvoie ecart en points, IC95, comptes, p du signe."""
    n = len(x)
    d = [int(v) - int(u) for u, v in zip(x, y)]
    rng = random.Random(GRAINE)
    boots = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n * 100 for _ in range(BOOT))
    lo, hi = boots[int(0.025 * BOOT)], boots[int(0.975 * BOOT) - 1]
    both = sum(u and v for u, v in zip(x, y))
    llm = sum((not u) and v for u, v in zip(x, y))
    reg = sum(u and not v for u, v in zip(x, y))
    return sum(d) / n * 100, lo, hi, both, llm, reg, n - both - llm - reg, signe(llm, reg)


P("\n=== COMPARAISON PRINCIPALE : LLM v2 + P contre regles v2b (apparie, ticket par ticket) ===")
P(f"{'champ':<10}{'les deux':>9}{'LLM seul':>10}{'regles seules':>15}{'aucun':>7}{'ecart (pts)':>13}{'IC 95 %':>20}{'p signe':>9}  verdict")
for c in list(CHAMPS) + ["4 champs"]:
    if c == "4 champs":
        x = [quatre("regles_v2b", i) for i in ids]
        y = [quatre("llm_v2_pp", i) for i in ids]
    else:
        ev = [i for i in ids if OK["regles_v2b"][i][c] is not None]
        x = [OK["regles_v2b"][i][c] for i in ev]
        y = [OK["llm_v2_pp"][i][c] for i in ev]
    ecart, lo, hi, both, llm, reg, none, p = compare(x, y)
    verdict = "LLM meilleur" if lo > 0 else ("regles meilleures" if hi < 0 else "difference non demontree")
    P(f"{c:<10}{both:>9}{llm:>10}{reg:>15}{none:>7}{ecart:>+13.1f}{f'[{lo:+.1f} ; {hi:+.1f}]':>20}{p:>9.3f}  {verdict}")

P("\n=== Information : effet du post-traitement P (LLM v2 brut contre LLM v2 + P) ===")
for c in CHAMPS:
    ev = [i for i in ids if OK["llm_v2_brut"][i][c] is not None]
    corr = sum((not OK["llm_v2_brut"][i][c]) and OK["llm_v2_pp"][i][c] for i in ev)
    cass = sum(OK["llm_v2_brut"][i][c] and not OK["llm_v2_pp"][i][c] for i in ev)
    P(f"{c:<9} corriges {corr} | casses {cass}")

P("\n=== Durees ===")
P(f"Regles : {ms_regles:.2f} ms par ticket (extraction seule, hors OCR)")
if a.temps and Path(a.temps).exists():
    with open(a.temps, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    sec = [float(r["secondes"]) for r in rows]
    statuts = {}
    for r in rows:
        statuts[r["statut"]] = statuts.get(r["statut"], 0) + 1
    P(f"LLM : mediane {st.median(sec):.1f} s, moyenne {st.mean(sec):.1f} s, max {max(sec):.1f} s sur {len(sec)} tickets ; statuts {statuts}")

with open(f"reports/{a.prefixe}_resultats.csv", "w", newline="", encoding="utf-8") as f:
    champs_csv = ["id"] + [f"{c}_ref" for c in CHAMPS] + [f"{c}_present" for c in CHAMPS]
    for arm in PRED:
        champs_csv += [f"{arm}_{c}_pred" for c in CHAMPS] + [f"{arm}_{c}_ok" for c in CHAMPS]
    w = csv.DictWriter(f, fieldnames=champs_csv)
    w.writeheader()
    for i in ids:
        row = {"id": i}
        for c in CHAMPS:
            row[f"{c}_ref"] = refs[i][c]
            row[f"{c}_present"] = PRES[i][c]
        for arm in PRED:
            for c in CHAMPS:
                row[f"{arm}_{c}_pred"] = PRED[arm][i][c]
                row[f"{arm}_{c}_ok"] = OK[arm][i][c]
        w.writerow(row)
Path(f"reports/{a.prefixe}_resume.txt").write_text("\n".join(LOG), encoding="utf-8")
print(f"\nDetail : reports/{a.prefixe}_resultats.csv ; resume : reports/{a.prefixe}_resume.txt")

"""Analyse robuste de l'experience 2.3 : tient compte du bruit de mesure."""
import csv
import statistics
from pathlib import Path

SEUILS = (0.01, 0.05)  # seuil fin, puis seuil tenant compte du bruit de mesure


def lire(chemin):
    with open(chemin, encoding="utf-8") as f:
        return {l["id"]: float(l["cer"]) for l in csv.DictReader(f) if l["cer"] != ""}


noms = sorted(p.stem[4:] for p in Path("reports").glob("exp_*.csv"))
donnees = {n: lire(Path("reports") / f"exp_{n}.csv") for n in noms}
orig = donnees["original"]
niveau = lire("reports/resultats_baseline.csv")  # difficulte mesuree avec Pillow (autre lecture)
communs = sorted(set.intersection(*(set(d) for d in donnees.values())) & set(niveau))

print(f"Images : {len(communs)}\n")
print("PARTIE 1 : images ameliorees / degradees selon le seuil de changement")
print(f"{'pipeline':<22}" + "".join(f"{'seuil ' + str(s):>22}" for s in SEUILS))
for n in noms:
    if n == "original":
        continue
    deltas = [donnees[n][i] - orig[i] for i in communs]
    cases = ""
    for s in SEUILS:
        cases += f"{sum(x < -s for x in deltas)} mieux / {sum(x > s for x in deltas)} pire".rjust(22)
    print(f"{n:<22}{cases}")

tranches = [("niveau < 0.10", 0.0, 0.10), ("0.10 a 0.30", 0.10, 0.30),
            ("0.30 a 0.60", 0.30, 0.60), ("niveau >= 0.60", 0.60, 99.0)]
print("\nPARTIE 2 : effet selon la difficulte, mesuree sur une AUTRE lecture (baseline Pillow)")
print("Case : ecart moyen de CER (negatif = mieux) et [mieux/pire] au seuil 0.05\n")
print(f"{'pipeline':<22}" + "".join(f"{t[0]:>20}" for t in tranches))
eff = [sum(1 for i in communs if a <= niveau[i] < b) for _, a, b in tranches]
print(f"{'(nombre d images)':<22}" + "".join(f"{e:>20}" for e in eff))
for n in noms:
    if n == "original":
        continue
    ligne = f"{n:<22}"
    for _, a, b in tranches:
        ids = [i for i in communs if a <= niveau[i] < b]
        if not ids:
            ligne += f"{'-':>20}"
            continue
        d = [donnees[n][i] - orig[i] for i in ids]
        ligne += f"{statistics.mean(d):+.3f} [{sum(x < -0.05 for x in d)}/{sum(x > 0.05 for x in d)}]".rjust(20)
    print(ligne)

"""Analyse complementaire de l'experience 2.3 : selon le niveau de depart et pour les grandes images."""
import csv
import statistics
from pathlib import Path

SEUIL = 0.01   # ecart de CER en dessous duquel on dit "inchange"
GRANDE = 2500  # plus grand cote (px) au-dessus duquel une image est "grande"


def lire(nom):
    with open(Path("reports") / f"exp_{nom}.csv", encoding="utf-8") as f:
        return {l["id"]: {"cer": float(l["cer"]), "cote": int(l["cote"])}
                for l in csv.DictReader(f) if l["cer"] != ""}


noms = sorted(p.stem[4:] for p in Path("reports").glob("exp_*.csv"))
donnees = {n: lire(n) for n in noms}
orig = donnees["original"]
communs = sorted(set.intersection(*(set(d) for d in donnees.values())))

tranches = [("depart < 0.10", 0.0, 0.10), ("0.10 a 0.30", 0.10, 0.30),
            ("0.30 a 0.60", 0.30, 0.60), ("depart >= 0.60", 0.60, 99.0)]

print("PARTIE A : effet selon la qualite de depart de l'image (CER de l'original)")
print("Chaque case : ecart moyen de CER (negatif = mieux) et [ameliorees/degradees]\n")
print(f"{'pipeline':<22}" + "".join(f"{t[0]:>20}" for t in tranches))
effectifs = [sum(1 for i in communs if a <= orig[i]["cer"] < b) for _, a, b in tranches]
print(f"{'(nombre d images)':<22}" + "".join(f"{e:>20}" for e in effectifs))
for n in noms:
    if n == "original":
        continue
    ligne = f"{n:<22}"
    for _, a, b in tranches:
        ids = [i for i in communs if a <= orig[i]["cer"] < b]
        if not ids:
            ligne += f"{'-':>20}"
            continue
        deltas = [donnees[n][i]["cer"] - orig[i]["cer"] for i in ids]
        mieux = sum(x < -SEUIL for x in deltas)
        pire = sum(x > SEUIL for x in deltas)
        ligne += f"{statistics.mean(deltas):+.3f} [{mieux}/{pire}]".rjust(20)
    print(ligne)

print(f"\nPARTIE B : les images de plus de {GRANDE} px (CER)")
cols = [c for c in ("original", "reduire_2500", "reduire_3600") if c in donnees]
grandes = sorted((i for i in communs if orig[i]["cote"] > GRANDE),
                 key=lambda i: -orig[i]["cote"])
print(f"{'image':<14}{'px':>6}" + "".join(f"{c:>15}" for c in cols))
for i in grandes:
    print(f"{i:<14}{orig[i]['cote']:>6}" + "".join(f"{donnees[c][i]['cer']:>15.3f}" for c in cols))

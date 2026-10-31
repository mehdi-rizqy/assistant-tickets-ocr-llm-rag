"""Synthese de l'experience 2.3 : compare chaque pipeline a l'original, image par image."""
import csv
import statistics
from pathlib import Path

import numpy as np

SEUIL_CHANGEMENT = 0.01   # ecart de CER en dessous duquel on dit "inchange"
GRANDE = 2500             # plus grand cote (px) au-dessus duquel une image est "grande"


def lire(nom):
    with open(Path("reports") / f"exp_{nom}.csv", encoding="utf-8") as f:
        out = {}
        for l in csv.DictReader(f):
            if l["cer"] != "":
                out[l["id"]] = {"cer": float(l["cer"]), "wer": float(l["wer"]),
                                "s": float(l["secondes"]), "cote": int(l["cote"])}
        return out


def intervalle(deltas, n=2000):
    """Intervalle de confiance a 95 % (bootstrap) de l'ecart moyen."""
    rng = np.random.default_rng(42)
    d = np.array(deltas)
    moyennes = [rng.choice(d, size=len(d), replace=True).mean() for _ in range(n)]
    return np.percentile(moyennes, 2.5), np.percentile(moyennes, 97.5)


noms = sorted(p.stem[4:] for p in Path("reports").glob("exp_*.csv"))
if "original" not in noms:
    raise SystemExit("exp_original.csv est introuvable : lance d'abord l'experience.")
donnees = {n: lire(n) for n in noms}
communs = sorted(set.intersection(*(set(d) for d in donnees.values())))
if not communs:
    raise SystemExit("Aucune image commune a tous les pipelines.")
orig = donnees["original"]
grandes = [i for i in communs if orig[i]["cote"] > GRANDE]
autres = [i for i in communs if orig[i]["cote"] <= GRANDE]

lignes = []
for n in noms:
    d = donnees[n]
    cers = [d[i]["cer"] for i in communs]
    deltas = [d[i]["cer"] - orig[i]["cer"] for i in communs]
    lo, hi = intervalle(deltas)
    lignes.append({
        "nom": n,
        "cer_moy": statistics.mean(cers),
        "cer_med": statistics.median(cers),
        "wer_moy": statistics.mean(d[i]["wer"] for i in communs),
        "ecart": statistics.mean(deltas), "lo": lo, "hi": hi,
        "mieux": sum(x < -SEUIL_CHANGEMENT for x in deltas),
        "pire": sum(x > SEUIL_CHANGEMENT for x in deltas),
        "egal": sum(abs(x) <= SEUIL_CHANGEMENT for x in deltas),
        "cer_gr": statistics.mean(d[i]["cer"] for i in grandes) if grandes else float("nan"),
        "cer_au": statistics.mean(d[i]["cer"] for i in autres) if autres else float("nan"),
        "temps": statistics.mean(d[i]["s"] for i in communs),
    })
lignes.sort(key=lambda r: r["cer_moy"])

print(f"Images comparees : {len(communs)} (grandes > {GRANDE} px : {len(grandes)}, autres : {len(autres)})")
print(f"Seuil 'inchange' : ecart de CER inferieur a {SEUIL_CHANGEMENT}\n")

print("TABLEAU 1 : qualite globale (tri par CER moyen croissant)")
print(f"{'pipeline':<22}{'CER moy':>9}{'CER med':>9}{'WER moy':>9}{'ecart moyen':>13}{'IC 95 %':>18}{'temps':>8}")
for r in lignes:
    ic = f"[{r['lo']:+.3f}; {r['hi']:+.3f}]"
    print(f"{r['nom']:<22}{r['cer_moy']:>9.3f}{r['cer_med']:>9.3f}{r['wer_moy']:>9.3f}"
          f"{r['ecart']:>+13.3f}{ic:>18}{r['temps']:>7.1f}s")

print("\nTABLEAU 2 : image par image, et selon la taille")
print(f"{'pipeline':<22}{'ameliorees':>11}{'degradees':>10}{'inchangees':>11}"
      f"{'CER grandes':>13}{'CER autres':>12}")
for r in lignes:
    print(f"{r['nom']:<22}{r['mieux']:>11}{r['pire']:>10}{r['egal']:>11}"
          f"{r['cer_gr']:>13.3f}{r['cer_au']:>12.3f}")

meilleur_par_image = [min(donnees[n][i]["cer"] for n in noms) for i in communs]
print(f"\nBorne optimiste : si on pouvait choisir le meilleur pipeline pour chaque image, "
      f"le CER moyen serait {statistics.mean(meilleur_par_image):.3f}.")
print("ATTENTION : ce choix utilise la reponse correcte, donc il est impossible en pratique.")

with open(Path("reports") / "synthese_experience.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["pipeline", "cer_moyen", "cer_median", "wer_moyen", "ecart_moyen",
                "ic95_bas", "ic95_haut", "ameliorees", "degradees", "inchangees",
                "cer_grandes", "cer_autres", "secondes_par_image"])
    for r in lignes:
        w.writerow([r["nom"], f"{r['cer_moy']:.4f}", f"{r['cer_med']:.4f}", f"{r['wer_moy']:.4f}",
                    f"{r['ecart']:.4f}", f"{r['lo']:.4f}", f"{r['hi']:.4f}", r["mieux"],
                    r["pire"], r["egal"], f"{r['cer_gr']:.4f}", f"{r['cer_au']:.4f}", f"{r['temps']:.2f}"])
print("\nTableau enregistre dans reports/synthese_experience.csv")

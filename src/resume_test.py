"""Synthese 2.4 : applique mecaniquement la regle de decision fixee a l'avance."""
import csv
import statistics
from pathlib import Path

import numpy as np

SEUIL = 0.05   # seuil de changement (tient compte du bruit de mesure)
GRANDE = 2500  # plus grand cote (px) au-dessus duquel une image est "grande"
BASE = "reduire_2500"
CANDIDATS = ["reduire+contraste", "reduire+bords+marge"]


def lire(nom):
    with open(Path("reports") / f"test_{nom}.csv", encoding="utf-8") as f:
        return {l["id"]: {"cer": float(l["cer"]), "wer": float(l["wer"]),
                          "s": float(l["secondes"]), "cote": int(l["cote"])}
                for l in csv.DictReader(f) if l["cer"] != ""}


def intervalle(deltas, n=2000):
    """Intervalle de confiance a 95 % (bootstrap) de l'ecart moyen."""
    rng = np.random.default_rng(42)
    d = np.array(deltas)
    m = [rng.choice(d, size=len(d), replace=True).mean() for _ in range(n)]
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def compare(a, b, ids):
    """Compare le pipeline a au pipeline b (ecart = a - b)."""
    deltas = [a[i]["cer"] - b[i]["cer"] for i in ids]
    lo, hi = intervalle(deltas)
    return {"ecart": statistics.mean(deltas), "lo": lo, "hi": hi,
            "mieux": sum(x < -SEUIL for x in deltas), "pire": sum(x > SEUIL for x in deltas)}


noms = ["original", BASE] + CANDIDATS
donnees = {n: lire(n) for n in noms}
ids = sorted(set.intersection(*(set(d) for d in donnees.values())))
orig = donnees["original"]
grandes = [i for i in ids if orig[i]["cote"] > GRANDE]
autres = [i for i in ids if orig[i]["cote"] <= GRANDE]
print(f"Images de test comparees : {len(ids)} (grandes > {GRANDE} px : {len(grandes)}, autres : {len(autres)})\n")

print("TABLEAU 1 : qualite globale")
print(f"{'pipeline':<22}{'CER moy':>9}{'CER med':>9}{'WER moy':>9}{'CER grandes':>13}{'CER autres':>12}{'temps':>8}")
for n in noms:
    d = donnees[n]
    cg = statistics.mean(d[i]["cer"] for i in grandes) if grandes else float("nan")
    ca = statistics.mean(d[i]["cer"] for i in autres) if autres else float("nan")
    print(f"{n:<22}{statistics.mean(d[i]['cer'] for i in ids):>9.3f}"
          f"{statistics.median(d[i]['cer'] for i in ids):>9.3f}"
          f"{statistics.mean(d[i]['wer'] for i in ids):>9.3f}{cg:>13.3f}{ca:>12.3f}"
          f"{statistics.mean(d[i]['s'] for i in ids):>7.1f}s")

print(f"\nTABLEAU 2 : comparaisons appariees (seuil de changement {SEUIL})")
print(f"{'comparaison':<42}{'ecart moyen':>12}{'IC 95 %':>20}{'mieux/pire':>12}")
lignes = []
for a, b in [(BASE, "original")] + [(c, BASE) for c in CANDIDATS]:
    r = compare(donnees[a], donnees[b], ids)
    lignes.append((a, b, r))
    titre = f"{a} contre {b}"
    ic = f"[{r['lo']:+.3f}; {r['hi']:+.3f}]"
    print(f"{titre:<42}{r['ecart']:>+12.3f}{ic:>20}{r['mieux']:>8} /{r['pire']:>3}")

print("\nVERDICT (regle fixee a l'avance)")
r_base = lignes[0][2]
if r_base["hi"] < 0:
    etat_base = "CONFIRMEE (l'IC exclut 0 du cote des gains)"
elif r_base["lo"] > 0:
    etat_base = "REFUTEE (l'IC exclut 0 du cote des pertes)"
else:
    etat_base = "NON CONCLUANTE (l'IC contient 0) : on la garde par defaut, sans preuve"
print(f"- Base {BASE} contre original : {etat_base}")

if r_base["lo"] > 0:
    print("\nPIPELINE RETENU : original (la base est significativement pire que l'original)")
else:
    adoptes = []
    for a, b, r in lignes[1:]:
        ok_ic = r["hi"] < 0
        ok_nb = r["mieux"] >= r["pire"]
        verdict = "ADOPTE" if ok_ic and ok_nb else "REFUSE"
        print(f"- {a} contre {BASE} : IC exclut 0 : {'oui' if ok_ic else 'non'} ; "
              f"mieux >= pire : {'oui' if ok_nb else 'non'} -> {verdict}")
        if ok_ic and ok_nb:
            adoptes.append(a)
    if adoptes:
        meilleur = min(adoptes, key=lambda n: statistics.mean(donnees[n][i]["cer"] for i in ids))
        print(f"\nPIPELINE RETENU : {meilleur}")
    else:
        print(f"\nPIPELINE RETENU : {BASE} (aucun candidat ne satisfait la regle)")

with open(Path("reports") / "synthese_test.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["comparaison", "ecart_moyen", "ic95_bas", "ic95_haut", "mieux", "pire"])
    for a, b, r in lignes:
        w.writerow([f"{a} contre {b}", f"{r['ecart']:.4f}", f"{r['lo']:.4f}", f"{r['hi']:.4f}",
                    r["mieux"], r["pire"]])
print("\nTableau enregistre dans reports/synthese_test.csv")

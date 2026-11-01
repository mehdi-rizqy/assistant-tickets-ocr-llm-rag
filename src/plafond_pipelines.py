"""Plafond par variante d'OCR : quelle variante de texte contient le plus de valeurs de reference ?

Exploratoire, sur les images de developpement seulement. La presence utilise la bonne reponse :
c'est un plafond, pas un resultat operationnel.
"""
import csv
from itertools import combinations
from pathlib import Path

from extraction_eval import CHAMPS, charger_verite, present_dans_ocr

SPLIT = "train"
BASE = "reduire_2500"
ids = Path("data/dev_list.txt").read_text(encoding="utf-8").split()
dossiers = sorted(p for p in Path("data/processed").glob("ocr_*") if p.is_dir())
noms = [p.name[4:] for p in dossiers]
refs = {i: charger_verite(SPLIT, i) for i in ids}

# presence[nom][i][champ] : True / False, ou None si le champ n'a pas de reference
presence = {}
for nom, dossier in zip(noms, dossiers):
    presence[nom] = {}
    for i in ids:
        fichier = dossier / f"{i}.txt"
        texte = fichier.read_text(encoding="utf-8", errors="replace") if fichier.exists() else ""
        presence[nom][i] = {c: (present_dans_ocr(c, refs[i][c], texte)[1] if refs[i][c].strip() else None)
                            for c in CHAMPS}


def compter(variantes):
    """Compte les valeurs presentes dans AU MOINS UNE des variantes donnees."""
    par_champ = {c: 0 for c in CHAMPS}
    evalues = {c: 0 for c in CHAMPS}
    tous = 0
    for i in ids:
        ok_doc = True
        for c in CHAMPS:
            valeurs = [presence[v][i][c] for v in variantes]
            if valeurs[0] is None:
                continue
            evalues[c] += 1
            if any(valeurs):
                par_champ[c] += 1
            else:
                ok_doc = False
        tous += ok_doc
    return par_champ, evalues, tous


def ligne(titre, variantes):
    p, ev, tous = compter(variantes)
    return (titre, p, tous)


def afficher(lignes):
    print(f"{'variante':<52}{'company':>9}{'date':>7}{'address':>9}{'total':>7}{'4 champs':>10}")
    for titre, p, tous in lignes:
        print(f"{titre:<52}{p['company']:>9}{p['date']:>7}{p['address']:>9}{p['total']:>7}{tous:>10}")


print(f"Valeurs de reference presentes dans le texte OCR (approx. 0,90), sur {len(ids)} images")
ev0 = compter([noms[0]])[1]
print("Images evaluables par champ :", ev0, "\n")
print("VARIANTES SEULES (une seule lecture)")
afficher(sorted((ligne(n, [n]) for n in noms), key=lambda x: -x[2]))

print(f"\nPAIRES AVEC {BASE} (la valeur doit figurer dans l'une OU l'autre lecture)")
paires = [ligne(f"{BASE} + {n}", [BASE, n]) for n in noms if n != BASE]
afficher(sorted(paires, key=lambda x: -x[2])[:6])

print("\nTOUTES LES VARIANTES REUNIES")
afficher([ligne("union (borne optimiste, choisie avec la reponse)", noms)])

with open("reports/plafond_pipelines_dev.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["variante", *CHAMPS, "quatre_champs"])
    for titre, p, tous in [ligne(n, [n]) for n in noms] + paires + [ligne("union (borne optimiste)", noms)]:
        w.writerow([titre, *[p[c] for c in CHAMPS], tous])
print("\nDetail enregistre dans reports/plafond_pipelines_dev.csv")



"""Compare deux mesures du LLM ticket par ticket (corrigees, cassees) et sur les 4 champs.
Usage : python src/comparer_llm.py extraction_A.csv extraction_B.csv   (fichiers de reports/ ecrits par mesure_llm.py)"""
import csv
import sys

CHAMPS = ("company", "date", "address", "total")
nom_a, nom_b = sys.argv[1], sys.argv[2]


def lire(n):
    with open(f"reports/{n}", encoding="utf-8") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


A, B = lire(nom_a), lire(nom_b)
print(f"A = {nom_a}\nB = {nom_b}\n")
print(f"{'champ':<9}{'A':>5}{'B':>5}{'corrigees':>11}{'cassees':>9}{'net':>6}")
somme = 0
for c in CHAMPS:
    ids = [i for i in A if A[i][c + "_ok"] != ""]
    corr = [i for i in ids if A[i][c + "_ok"] == "False" and B[i][c + "_ok"] == "True"]
    cass = [i for i in ids if A[i][c + "_ok"] == "True" and B[i][c + "_ok"] == "False"]
    somme += len(corr) - len(cass)
    print(f"{c:<9}{sum(A[i][c + '_ok'] == 'True' for i in ids):>5}{sum(B[i][c + '_ok'] == 'True' for i in ids):>5}{len(corr):>11}{len(cass):>9}{len(corr) - len(cass):>+6}")
    for i in cass:
        print(f"   CASSE {i} : attendu {B[i][c + '_ref'][:50]!r} | A {A[i][c + '_pred'][:50]!r} | B {B[i][c + '_pred'][:50]!r}")


def quatre(D):
    return sum(all(r[c + "_ok"] == "True" for c in CHAMPS if r[c + "_ok"] != "") for r in D.values())


print(f"\nSomme (corrigees - cassees) sur les 4 champs : {somme:+d}")
print(f"4 champs corrects dans le meme document : A {quatre(A)} | B {quatre(B)}")

"""Comparaison de deux versions ticket par ticket : python src\comparer_versions.py v2 v2b"""
import csv
import sys

CHAMPS = ("company", "date", "address", "total")
a, b = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("v1", "v2")


def lire(v):
    return {r["id"]: r for r in csv.DictReader(open(f"reports/extraction_regles_{v}_dev.csv", encoding="utf-8"))}


A, B = lire(a), lire(b)
print(f"{'champ':<9}{a:>6}{b:>6}{'corrigees':>11}{'cassees':>9}{'net':>6}")
for c in CHAMPS:
    corr = [i for i in A if A[i][c + "_ok"] == "False" and B[i][c + "_ok"] == "True"]
    cass = [i for i in A if A[i][c + "_ok"] == "True" and B[i][c + "_ok"] == "False"]
    na = sum(r[c + "_ok"] == "True" for r in A.values())
    nb = sum(r[c + "_ok"] == "True" for r in B.values())
    print(f"{c:<9}{na:>6}{nb:>6}{len(corr):>11}{len(cass):>9}{len(corr) - len(cass):>+6}")
    for i in cass:
        print(f"   CASSE {i} : attendu {B[i][c + '_ref'][:60]!r} | {a} {A[i][c + '_pred'][:60]!r} | {b} {B[i][c + '_pred'][:60]!r}")

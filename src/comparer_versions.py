"""Comparaison v1 / v2 ticket par ticket (exploratoire)."""
import csv

CHAMPS = ("company", "date", "address", "total")
v1 = {r["id"]: r for r in csv.DictReader(open("reports/extraction_regles_v1_dev.csv", encoding="utf-8"))}
v2 = {r["id"]: r for r in csv.DictReader(open("reports/extraction_regles_v2_dev.csv", encoding="utf-8"))}
print(f"{'champ':<9}{'v1':>6}{'v2':>6}{'corrigees':>11}{'cassees':>9}{'net':>6}")
for c in CHAMPS:
    corr = [i for i in v1 if v1[i][c + "_ok"] == "False" and v2[i][c + "_ok"] == "True"]
    cass = [i for i in v1 if v1[i][c + "_ok"] == "True" and v2[i][c + "_ok"] == "False"]
    n1 = sum(r[c + "_ok"] == "True" for r in v1.values())
    n2 = sum(r[c + "_ok"] == "True" for r in v2.values())
    print(f"{c:<9}{n1:>6}{n2:>6}{len(corr):>11}{len(cass):>9}{len(corr) - len(cass):>+6}")
    for i in cass:
        print(f"   CASSE {i} : attendu {v2[i][c + '_ref']!r} | v1 {v1[i][c + '_pred']!r} | v2 {v2[i][c + '_pred']!r}")

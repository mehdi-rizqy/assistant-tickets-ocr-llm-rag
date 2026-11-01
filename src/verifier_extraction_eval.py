"""Verifie que l'outil de mesure de l'extraction fonctionne comme prevu."""
from pathlib import Path

from extraction_eval import (CHAMPS, charger_verite, comparer, extraire_dates,
                             extraire_montants, normaliser_texte, parse_date)

echecs = 0


def verifier(nom, condition):
    global echecs
    print(f"[{'OK' if condition else 'ECHEC'}] {nom}")
    if not condition:
        echecs += 1


print("=== Tests unitaires ===")
verifier("normalisation du texte", normaliser_texte("Ojc Marketing Sdn. Bhd.") == "OJC MARKETING SDN BHD")
verifier("societe : casse et ponctuation ignorees",
         comparer("company", "OJC MARKETING SDN BHD", "ojc marketing, sdn bhd")[0])
verifier("societe : vraie difference detectee",
         not comparer("company", "OJC MARKETING SDN BHD", "OJC MARKETING")[0])
verifier("adresse : ponctuation ignoree",
         comparer("address", "NO 2 & 4, JALAN BAYU 4, JOHOR", "NO 2 & 4 JALAN BAYU 4 JOHOR.")[0])
verifier("date : 15/01/2019 = 2019-01-15", comparer("date", "15/01/2019", "2019-01-15")[0])
verifier("date : 25 DEC 2018 = 25/12/2018", comparer("date", "25 DEC 2018", "25/12/2018")[0])
verifier("date : 03-02-16 = 03/02/2016", comparer("date", "03-02-16", "03/02/2016")[0])
verifier("date : jour different detecte", not comparer("date", "15/01/2019", "16/01/2019")[0])
verifier("total : 193.00 = RM 193,00", comparer("total", "193.00", "RM 193,00")[0])
verifier("total : 1,234.50 = 1234.5", comparer("total", "1,234.50", "1234.5")[0])
verifier("total : montant different detecte", not comparer("total", "193.00", "193.50")[0])
verifier("valeur vide jamais correcte", not comparer("company", "ABC", "")[0] and not comparer("total", "9.00", None)[0])
verifier("dates extraites d'un texte OCR", extraire_dates("Date 25/12/2018 8:13:39 PM") == ["2018-12-25"])
verifier("heure non prise pour une date", extraire_dates("04/06/2018 18:17:54") == ["2018-06-04"])
verifier("montants extraits d'un texte OCR",
         extraire_montants("Total : 9,00\nRound. :d Total (RM): 9.00\nRM21.85") == [9.0, 9.0, 21.85])

print("\n=== Verification sur les donnees reelles (images de developpement) ===")
ids = Path("data/dev_list.txt").read_text(encoding="utf-8").split()
refs = {i: charger_verite("train", i) for i in ids}
verifier(f"{len(ids)} fichiers entities lus", len(refs) == len(ids))
for c in CHAMPS:
    evaluables = [i for i in ids if refs[i][c].strip()]
    n_ok = sum(comparer(c, refs[i][c], refs[i][c])[0] for i in evaluables)
    verifier(f"reference contre elle-meme, champ {c} : {n_ok}/{len(evaluables)}", n_ok == len(evaluables))
vides = {c: [i for i in ids if not refs[i][c].strip()] for c in CHAMPS}
print("Champs vides dans la verite terrain (non evalues) :", {c: v for c, v in vides.items() if v})
non_reconnues = [(i, refs[i]["date"]) for i in ids if parse_date(refs[i]["date"]) is None]
print(f"Dates de reference non reconnues par l'analyseur : {len(non_reconnues)}")
for i, d in non_reconnues[:8]:
    print(f"   {i} : {d!r}")
print("\nTOUT EST OK" if echecs == 0 else f"\n{echecs} ECHEC(S) : a corriger avant de continuer")

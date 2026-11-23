"""Analyse des erreurs du LLM sur le jeu de REGLAGE (exploratoire, non commite).
Usage : python src/diag_reglage_llm.py reports/extraction_resultats_llm_v1_reglage.csv data/processed/reglage_ocr_reduire_2500 sortie.txt"""
import csv
import re
import sys
from pathlib import Path

CSV, OCR, SORTIE = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
rows = list(csv.DictReader(open(CSV, encoding="utf-8")))
LOG = []


def P(*a):
    LOG.append(" ".join(str(x) for x in a))


def texte(i):
    return (OCR / f"{i}.txt").read_text(encoding="utf-8", errors="replace")


def nombres(l):
    out = []
    for m in re.finditer(r"\d[\d.,]*[.,] ?\d{2}(?!\d)", l):
        try:
            out.append(float(re.sub(r"[ ,]", lambda x: "." if x.group(0) == "," else "", m.group(0))))
        except ValueError:
            pass
    return out


def lignes_avec(t, v):
    return [l.strip()[:70] for l in t.splitlines() if v is not None and any(abs(x - v) < 0.005 for x in nombres(l))][:3]


def flottant(s):
    try:
        return float(re.sub(r"[^\d.,]", "", s or "").replace(",", "."))
    except ValueError:
        return None


n = len(rows)
P(f"=== Jeu de reglage : {n} tickets ; echecs d'extraction : {sum(r['echec'] == 'True' for r in rows)} ===")
for c in ("company", "date", "address", "total"):
    ev = [r for r in rows if r[c + "_ok"] == "False"]
    pres = [r for r in ev if r[c + "_present"] == "True"]
    P(f"\n##### {c} : {len(ev)} erreurs dont {len(pres)} avec la valeur presente dans l'OCR (corrigeables)")
    for r in pres:
        P(f"{r['id']} : attendu {r[c + '_ref'][:70]!r}\n      predit  {(r[c + '_pred'] or '')[:70]!r}")
        if c == "total":
            t = texte(r["id"])
            P("      lignes du predit  :", lignes_avec(t, flottant(r["total_pred"])))
            P("      lignes de la ref  :", lignes_avec(t, flottant(r["total_ref"])))
SORTIE.write_text("\n".join(LOG), encoding="utf-8")
print(f"Ecrit dans {SORTIE} ({len(LOG)} lignes)")

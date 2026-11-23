"""Applique le post-traitement P1-P3 a un fichier de predictions du LLM, sans relancer le modele.
Usage : python src/appliquer_postproc.py predictions.json dossier_ocr sortie.json [--champs company,address,total]"""
import argparse
import json
from pathlib import Path

from postproc import post_traiter

ap = argparse.ArgumentParser()
ap.add_argument("entree")
ap.add_argument("ocr")
ap.add_argument("sortie")
ap.add_argument("--champs", default="company,address,total")
a = ap.parse_args()
champs = tuple(a.champs.split(","))
preds = json.loads(Path(a.entree).read_text(encoding="utf-8"))
res, modifies = {}, {c: 0 for c in champs}
for i, p in preds.items():
    t = (Path(a.ocr) / f"{i}.txt").read_text(encoding="utf-8", errors="replace")
    q = post_traiter(p, t, champs)
    res[i] = q
    for c in champs:
        if isinstance(p, dict) and "error" not in p and p.get(c) != q.get(c):
            modifies[c] += 1
Path(a.sortie).write_text(json.dumps(res, indent=4, ensure_ascii=False), encoding="utf-8")
print(f"{len(res)} tickets ; champs modifies par le post-traitement : {modifies} ; ecrit dans {a.sortie}")

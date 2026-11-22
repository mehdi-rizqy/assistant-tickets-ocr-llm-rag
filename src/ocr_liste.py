"""OCR d'une liste d'images avec le pipeline fige reduire_2500, calque sur src/experience_prepro.py
(memes fonctions charger / appliquer / en_pil, meme appel a Tesseract). Reprend apres interruption.
Usage : python src/ocr_liste.py --liste data/reglage_list.txt --split train --dossier data/processed/reglage_ocr_reduire_2500"""
import argparse
import time
from pathlib import Path

import cv2
import pytesseract
from PIL import Image

from evaluation import RACINE
from preprocessing import appliquer, charger

ETAPES = ["reduire"]   # pipeline reduire_2500 (plus grand cote ramene a 2500 px), fige en 2.4


def en_pil(res):
    """Convertit le resultat en image PIL (couleurs dans le bon ordre), comme experience_prepro.py."""
    if res.ndim == 3:
        res = cv2.cvtColor(res, cv2.COLOR_BGR2RGB)
    return Image.fromarray(res)


ap = argparse.ArgumentParser()
ap.add_argument("--liste", required=True)
ap.add_argument("--split", required=True, choices=["train", "test"])
ap.add_argument("--dossier", required=True)
a = ap.parse_args()

ids = Path(a.liste).read_text(encoding="utf-8").split()
dossier = Path(a.dossier)
dossier.mkdir(parents=True, exist_ok=True)
faits = erreurs = deja = 0
debut = time.time()
for k, i in enumerate(ids, 1):
    cible = dossier / f"{i}.txt"
    if cible.exists():
        deja += 1
        continue
    try:
        img = charger(RACINE / a.split / "img" / f"{i}.jpg")
        res = appliquer(img, ETAPES)
        texte = pytesseract.image_to_string(en_pil(res), lang="eng")
        cible.write_text(texte, encoding="utf-8")
        faits += 1
    except Exception as e:
        erreurs += 1
        print(f"   ERREUR {i} : {e}")
    if k % 20 == 0:
        print(f"   {k}/{len(ids)}")
print(f"{len(ids)} images ; {faits} traitees ; {deja} deja faites ; {erreurs} erreur(s) ; {(time.time() - debut) / 60:.1f} min")

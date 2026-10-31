r"""Confirmation 2.4 : lance les pipelines retenus sur les 100 images de TEST.

REGLE : on ne modifie ni les pipelines ni les parametres apres avoir vu ces resultats.

Usage :
    python src\confirmation_test.py
Un pipeline deja calcule est saute (reprise possible apres interruption).
"""
import csv
import time
from pathlib import Path

import cv2
import pytesseract
from PIL import Image

from evaluation import RACINE, cer_wer, charger_transcription
from preprocessing import appliquer, charger

# Si Tesseract n'est pas trouve, decommente la ligne suivante :
# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

SPLIT = "test"  # les images de test final viennent du dossier test
PIPELINES = {
    "original": [],
    "reduire_2500": ["reduire"],
    "reduire+contraste": ["reduire", "contraste"],
    "reduire+bords+marge": ["reduire", "recadrer_bords", "marger"],
}


def en_pil(res):
    if res.ndim == 3:
        res = cv2.cvtColor(res, cv2.COLOR_BGR2RGB)
    return Image.fromarray(res)


def lancer(nom, etapes, ids):
    dossier_txt = Path("data/processed") / f"test_ocr_{nom}"
    dossier_txt.mkdir(parents=True, exist_ok=True)
    lignes, erreurs = [], 0
    debut_total = time.time()
    for i, image_id in enumerate(ids, start=1):
        cer = wer = ""
        duree = 0.0
        cote = ""
        try:
            img = charger(RACINE / SPLIT / "img" / f"{image_id}.jpg")
            cote = max(img.shape[:2])
            t0 = time.time()
            res = appliquer(img, etapes)
            texte = pytesseract.image_to_string(en_pil(res), lang="eng")
            duree = time.time() - t0
            (dossier_txt / f"{image_id}.txt").write_text(texte, encoding="utf-8")
            c, w = cer_wer(charger_transcription(SPLIT, image_id), texte)
            if c is not None:
                cer, wer = c, w
        except Exception as e:  # une image en echec ne doit pas tuer toute l'experience
            erreurs += 1
            print(f"   ERREUR {image_id} : {e}")
        lignes.append({"id": image_id, "cer": cer, "wer": wer,
                       "secondes": round(duree, 2), "cote": cote})
        if i % 20 == 0:
            print(f"   {i}/{len(ids)} images")
    with open(Path("reports") / f"test_{nom}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "cer", "wer", "secondes", "cote"])
        w.writeheader()
        w.writerows(lignes)
    minutes = (time.time() - debut_total) / 60
    print(f"   termine en {minutes:.1f} min ({erreurs} erreur(s))")


if __name__ == "__main__":
    ids = Path("data/test_list.txt").read_text(encoding="utf-8").split()
    Path("reports").mkdir(exist_ok=True)
    print(f"{len(ids)} images de test\n")
    for nom, etapes in PIPELINES.items():
        if (Path("reports") / f"test_{nom}.csv").exists():
            print(f"[{nom}] deja calcule, saute")
            continue
        print(f"[{nom}] {etapes if etapes else 'aucun pretraitement'}")
        lancer(nom, etapes, ids)
    print("\nFini. Lance maintenant : python src\\resume_test.py")

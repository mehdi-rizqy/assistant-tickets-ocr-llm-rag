r"""Experience 2.3 : compare des pipelines de pretraitement sur les images de developpement.

Usage :
    python src\experience_prepro.py                 (lance tous les pipelines manquants)
    python src\experience_prepro.py reduire_2500    (lance seulement ceux nommes)
    python src\experience_prepro.py --force         (relance meme ceux deja calcules)

Chaque pipeline ecrit reports/exp_<nom>.csv. Un pipeline deja calcule est saute,
donc tu peux interrompre (Ctrl+C) et reprendre plus tard.
"""
import csv
import sys
import time
from pathlib import Path

import cv2
import pytesseract
from PIL import Image

from evaluation import RACINE, cer_wer, charger_transcription
from preprocessing import ETAPES, appliquer, charger, reduire

# Si Tesseract n'est pas trouve, decommente la ligne suivante :
# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

ETAPES["reduire_3600"] = lambda img: reduire(img, 3600)

SPLIT = "train"  # les images de developpement viennent de train
PIPELINES = {
    "original": [],
    "reduire_2500": ["reduire"],
    "reduire_3600": ["reduire_3600"],
    "reduire+contraste": ["reduire", "contraste"],
    "reduire+adaptatif": ["reduire", "adaptatif"],
    "reduire+otsu": ["reduire", "otsu"],
    "reduire+agrandir": ["reduire", "agrandir"],
    "reduire+bords+marge": ["reduire", "recadrer_bords", "marger"],
    "reduire+marge": ["reduire", "marger"],
}


def en_pil(res):
    """Convertit le resultat en image PIL (couleurs dans le bon ordre)."""
    if res.ndim == 3:
        res = cv2.cvtColor(res, cv2.COLOR_BGR2RGB)
    return Image.fromarray(res)


def lancer(nom, etapes, ids):
    dossier_txt = Path("data/processed") / f"ocr_{nom}"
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
    with open(Path("reports") / f"exp_{nom}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "cer", "wer", "secondes", "cote"])
        w.writeheader()
        w.writerows(lignes)
    minutes = (time.time() - debut_total) / 60
    print(f"   termine en {minutes:.1f} min ({erreurs} erreur(s))")


if __name__ == "__main__":
    args = sys.argv[1:]
    force = "--force" in args
    demandes = [a for a in args if not a.startswith("--")]
    inconnus = [a for a in demandes if a not in PIPELINES]
    if inconnus:
        sys.exit(f"Pipeline inconnu : {inconnus}. Disponibles : {list(PIPELINES)}")
    ids = Path("data/dev_list.txt").read_text(encoding="utf-8").split()
    Path("reports").mkdir(exist_ok=True)
    for nom, etapes in PIPELINES.items():
        if demandes and nom not in demandes:
            continue
        if (Path("reports") / f"exp_{nom}.csv").exists() and not force:
            print(f"[{nom}] deja calcule, saute")
            continue
        print(f"[{nom}] {etapes if etapes else 'aucun pretraitement'}")
        lancer(nom, etapes, ids)
    print("\nFini. Lance maintenant : python src\\resume_experience.py")

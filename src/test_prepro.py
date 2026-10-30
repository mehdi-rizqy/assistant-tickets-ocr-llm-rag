"""Mini-test : applique chaque technique aux 4 pires images et mesure le CER.

ATTENTION : 4 images ne constituent PAS une experience. Ce test sert a verifier
que les techniques fonctionnent et a voir leur effet. L'experience complete
(100 images) viendra a la partie 2.3.
"""
from pathlib import Path

import cv2
import pytesseract
from PIL import Image

from evaluation import RACINE, cer_wer, charger_transcription
from preprocessing import appliquer, charger

# Si Tesseract n'est pas trouve, decommente la ligne suivante :
# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

IDS = ["X51006619696", "X51006387812", "X51006392122", "X51007846270"]
TECHNIQUES = {
    "original": [],
    "reduire": ["reduire"],
    "contraste": ["contraste"],
    "adaptatif": ["adaptatif"],
    "bords+marge": ["recadrer_bords", "marger"],
    "texte+marge": ["recadrer_texte", "marger"],
    "reduire+adaptatif": ["reduire", "adaptatif"],
    "reduire+texte+marge": ["reduire", "recadrer_texte", "marger"],
    "reduire+contraste": ["reduire", "contraste"],
    "reduire+contr+adapt": ["reduire", "contraste", "adaptatif"],
}
SORTIE = Path("data/processed/apercu_prepro")
SORTIE.mkdir(parents=True, exist_ok=True)

print(f"{'technique':<16}" + "".join(f"{i[-6:]:>10}" for i in IDS))
for nom, etapes in TECHNIQUES.items():
    ligne = f"{nom:<16}"
    for image_id in IDS:
        img = charger(RACINE / "train" / "img" / f"{image_id}.jpg")
        res = appliquer(img, etapes)
        cv2.imwrite(str(SORTIE / f"{image_id}_{nom}.png"), res)
        texte = pytesseract.image_to_string(Image.fromarray(res), lang="eng")
        cer, _ = cer_wer(charger_transcription("train", image_id), texte)
        ligne += f"{cer:>10.3f}"
    print(ligne)
print("\nImages enregistrees dans", SORTIE)

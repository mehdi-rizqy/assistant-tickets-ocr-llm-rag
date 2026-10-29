import pytesseract
from PIL import Image
from pathlib import Path

RACINE = Path("data/raw/sroie/SROIE2019/train/img")
IDS = ["X51006619696", "X51006387812", "X51006392122", "X51007846270"]

for i in IDS:
    img = Image.open(RACINE / f"{i}.jpg")
    print("=====", i, "taille (largeur, hauteur) :", img.size)
    for psm in (3, 4, 6, 11):
        t = pytesseract.image_to_string(img, lang="eng", config=f"--psm {psm}")
        print(f"psm {psm:>2} : {len(t.split()):>4} mots | {t.strip()[:60]!r}")

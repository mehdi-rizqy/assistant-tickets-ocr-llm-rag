import csv
import statistics
import time
from pathlib import Path

import pytesseract
from PIL import Image

from evaluation import RACINE, cer_wer, charger_transcription

# Si Tesseract n'est pas trouve, decommente la ligne suivante :
# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

SPLIT = "train"  # les images de developpement viennent de train
NOM = "baseline"
SORTIE_TEXTE = Path("data/processed") / f"ocr_{NOM}"
SORTIE_TEXTE.mkdir(parents=True, exist_ok=True)
Path("reports").mkdir(exist_ok=True)

ids = Path("data/dev_list.txt").read_text(encoding="utf-8").split()
lignes_csv = []

for i, image_id in enumerate(ids, start=1):
    chemin_img = RACINE / SPLIT / "img" / f"{image_id}.jpg"
    debut = time.time()
    texte = pytesseract.image_to_string(Image.open(chemin_img), lang="eng")
    duree = time.time() - debut

    (SORTIE_TEXTE / f"{image_id}.txt").write_text(texte, encoding="utf-8")
    reference = charger_transcription(SPLIT, image_id)
    cer, wer = cer_wer(reference, texte)
    lignes_csv.append({"id": image_id, "cer": cer, "wer": wer, "secondes": round(duree, 2)})

    if i % 10 == 0:
        print(f"{i}/{len(ids)} images traitees")

with open(f"reports/resultats_{NOM}.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["id", "cer", "wer", "secondes"])
    w.writeheader()
    w.writerows(lignes_csv)

cers = [r["cer"] for r in lignes_csv if r["cer"] is not None]
wers = [r["wer"] for r in lignes_csv if r["wer"] is not None]
print("\n=== RESULTATS", NOM, "===")
print(f"Images mesurees : {len(cers)}")
print(f"CER moyen   : {statistics.mean(cers):.3f}   (mediane {statistics.median(cers):.3f})")
print(f"WER moyen   : {statistics.mean(wers):.3f}   (mediane {statistics.median(wers):.3f})")
print(f"Temps moyen : {statistics.mean(r['secondes'] for r in lignes_csv):.1f} s par image")

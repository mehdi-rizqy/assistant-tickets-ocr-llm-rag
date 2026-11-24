import os
import cv2
import pytesseract
from tqdm import tqdm
from preprocessing import reduire # Le vrai nom de ta fonction !

DOSSIER_IMAGES_TEST = "data/raw/sroie/SROIE2019/test/img"
DOSSIER_SORTIE_TXT = "data/processed/test_ocr_reduire_2500"

def lancer_ocr_test():
    os.makedirs(DOSSIER_SORTIE_TXT, exist_ok=True)
    images = [f for f in os.listdir(DOSSIER_IMAGES_TEST) if f.endswith(('.jpg', '.png', '.jpeg'))]
    print(f"Lancement de l'OCR sur les {len(images)} images de test...")

    for nom_image in tqdm(images):
        chemin_image = os.path.join(DOSSIER_IMAGES_TEST, nom_image)
        
        # On prépare le nom du fichier de sortie
        nom_txt = nom_image.rsplit('.', 1)[0] + '.txt'
        chemin_txt = os.path.join(DOSSIER_SORTIE_TXT, nom_txt)

        # On saute l'image si le fichier texte existe déjà
        if os.path.exists(chemin_txt):
            continue

        img = cv2.imread(chemin_image)
        if img is None: continue
        
        # On utilise ta fonction 'reduire'
        img_prep = reduire(img, max_cote=2500)
        
        texte = pytesseract.image_to_string(img_prep, lang='eng', config='--psm 3')
        
        with open(chemin_txt, 'w', encoding='utf-8') as f:
            f.write(texte)

    print("\nTerminé !")

if __name__ == "__main__":
    lancer_ocr_test()

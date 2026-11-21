import os
import cv2
import pytesseract
from tqdm import tqdm
from preprocessing import reduire_2500 # On importe votre pipeline

# ⚠️ ATTENTION : Vérifiez ces chemins ! 
# Est-ce que les 247 images de test sont dans le dossier 'train/img' ou 'test/img' ?
DOSSIER_IMAGES_TEST = "data/raw/sroie/SROIE2019/test/img" 
DOSSIER_SORTIE_TXT = "data/processed/ocr_baseline_test"

def lancer_ocr_test():
    os.makedirs(DOSSIER_SORTIE_TXT, exist_ok=True)
    
    if not os.path.exists(DOSSIER_IMAGES_TEST):
        print(f"ERREUR : Le dossier d'images {DOSSIER_IMAGES_TEST} est introuvable.")
        return

    images = [f for f in os.listdir(DOSSIER_IMAGES_TEST) if f.endswith(('.jpg', '.png', '.jpeg'))]
    print(f"Lancement de l'OCR sur {len(images)} images de test...")

    for nom_image in tqdm(images):
        chemin_image = os.path.join(DOSSIER_IMAGES_TEST, nom_image)
        
        # 1. Lire l'image
        img = cv2.imread(chemin_image)
        if img is None: continue
        
        # 2. Appliquer le prétraitement (reduire_2500)
        img_prep = reduire_2500(img)
        
        # 3. Lancer l'OCR (Tesseract)
        # psm 3 est le mode par défaut
        texte = pytesseract.image_to_string(img_prep, lang='eng', config='--psm 3')
        
        # 4. Sauvegarder le résultat en .txt
        nom_txt = nom_image.replace('.jpg', '.txt').replace('.png', '.txt').replace('.jpeg', '.txt')
        chemin_txt = os.path.join(DOSSIER_SORTIE_TXT, nom_txt)
        
        with open(chemin_txt, 'w', encoding='utf-8') as f:
            f.write(texte)

    print(f"\nTerminé ! Les fichiers texte sont dans {DOSSIER_SORTIE_TXT}")

if __name__ == "__main__":
    lancer_ocr_test()

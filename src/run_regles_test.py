import json
import os
from tqdm import tqdm
from extracteur_regles import extraire

LISTE_TEST = "data/test_list_complete.txt"
DOSSIER_OCR_TEST = "data/processed/test_ocr_reduire_2500"
FICHIER_SORTIE = "reports/resultats_regles_test.json"

def lancer():
    os.makedirs("reports", exist_ok=True)
    with open(LISTE_TEST, "r", encoding="utf-8") as f:
        ids = f.read().split()
        
    resultats = {}
    print(f"Extraction par Règles (v2b) sur {len(ids)} tickets de test...")
    
    for id_ticket in tqdm(ids):
        chemin_txt = os.path.join(DOSSIER_OCR_TEST, f"{id_ticket}.txt")
        if not os.path.exists(chemin_txt):
            continue
            
        with open(chemin_txt, "r", encoding="utf-8") as f:
            texte = f.read()
            
        resultats[id_ticket] = extraire(texte)
        
    with open(FICHIER_SORTIE, "w", encoding="utf-8") as f:
        json.dump(resultats, f, indent=4, ensure_ascii=False)
    print(f"✅ Terminé ! Sauvegardé dans {FICHIER_SORTIE}")

if __name__ == "__main__":
    lancer()

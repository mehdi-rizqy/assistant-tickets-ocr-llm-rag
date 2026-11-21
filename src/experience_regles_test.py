import json
import os
from tqdm import tqdm
# On importe la fonction exacte trouvée dans votre fichier
from extracteur_regles import extraire 

def lancer_experience_regles():
    # Vérifiez bien que ce chemin correspond à votre dossier de test
    DOSSIER_OCR_TEST = "data/processed/ocr_baseline_test"
    FICHIER_RESULTAT = "reports/resultats_regles_test.json"
    
    os.makedirs("reports", exist_ok=True)
    
    if not os.path.exists(DOSSIER_OCR_TEST):
        print(f"ERREUR : Le dossier {DOSSIER_OCR_TEST} est introuvable.")
        print("Vérifiez que vous avez bien lancé l'OCR sur les images de test et que le chemin est correct.")
        return

    fichiers = [f for f in os.listdir(DOSSIER_OCR_TEST) if f.endswith(".txt")]
    print(f"Extraction par Règles (v2b) sur {len(fichiers)} tickets de test...")
    
    resultats = {}
    
    with open(FICHIER_RESULTAT, "w", encoding="utf-8") as f_out:
        for nom_fichier in tqdm(fichiers):
            chemin_texte = os.path.join(DOSSIER_OCR_TEST, nom_fichier)
            with open(chemin_texte, "r", encoding="utf-8") as f_in:
                texte_ocr = f_in.read()
            
            try:
                # On appelle la fonction 'extraire'
                donnees = extraire(texte_ocr)
            except Exception as e:
                donnees = {"error": str(e)}
            
            id_ticket = nom_fichier.replace(".txt", "")
            resultats[id_ticket] = donnees
            
            # Sauvegarde incrémentielle
            f_out.seek(0)
            json.dump(resultats, f_out, indent=4, ensure_ascii=False)
            f_out.truncate()
            
    print(f"\nTermine ! Resultats sauvegardes dans {FICHIER_RESULTAT}")

if __name__ == "__main__":
    lancer_experience_regles()

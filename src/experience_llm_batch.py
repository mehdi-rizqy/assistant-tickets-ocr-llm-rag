import ollama
import json
import time
import os
from tqdm import tqdm

# Le modèle validé
MODELE_CHOISI = "qwen2.5:1.5b"

# Le prompt système
PROMPT_SYSTEME = """
Tu es un assistant expert en extraction de données. 
À partir du texte d'un ticket de caisse, tu dois extraire exactement ces 4 informations :
- "company" : Le nom du magasin ou de l'entreprise.
- "date" : La date du ticket (format JJ/MM/AAAA).
- "address" : L'adresse du magasin.
- "total" : Le montant total payé (juste le nombre, sans devise).

RÈGLES STRICTES :
1. Si une information est absente du texte, mets null.
2. Ne réponds JAMAIS avec du texte avant ou après le JSON.
3. Le résultat doit être un objet JSON valide.
"""

def extraire_donnees_llm(texte_ocr):
    prompt_utilisateur = f"Voici le texte du ticket :\n\n{texte_ocr}\n\nExtrait les données au format JSON."
    try:
        response = ollama.chat(
            model=MODELE_CHOISI,
            messages=[
                {'role': 'system', 'content': PROMPT_SYSTEME},
                {'role': 'user', 'content': prompt_utilisateur}
            ],
            format="json",
            options={
                "num_ctx": 2048, 
                "temperature": 0.0
            }
        )
        texte_json = response['message']['content']
        return json.loads(texte_json)
    except Exception as e:
        return None

def lancer_experience():
    DOSSIER_OCR = "data/processed/ocr_baseline"
    FICHIER_RESULTAT = "reports/resultats_llm_dev.json"
    
    # On s'assure que le dossier reports existe
    os.makedirs("reports", exist_ok=True)
    
    if not os.path.exists(DOSSIER_OCR):
        print(f"Erreur : Le dossier {DOSSIER_OCR} est introuvable.")
        return

    fichiers = [f for f in os.listdir(DOSSIER_OCR) if f.endswith(".txt")]
    print(f"Nombre de tickets a traiter : {len(fichiers)}")
    
    resultats = {}
    
    # On ouvre le fichier JSON en mode écriture
    with open(FICHIER_RESULTAT, "w", encoding="utf-8") as f_out:
        
        # Boucle sur les 100 tickets avec une barre de progression
        for nom_fichier in tqdm(fichiers, desc="Extraction LLM en cours"):
            chemin_texte = os.path.join(DOSSIER_OCR, nom_fichier)
            
            with open(chemin_texte, "r", encoding="utf-8") as f_in:
                texte_ocr = f_in.read()
            
            # Petite pause pour laisser respirer le PC et la RAM
            time.sleep(0.5) 
            
            donnees_json = extraire_donnees_llm(texte_ocr)
            
            id_ticket = nom_fichier.replace(".txt", "")
            if donnees_json is not None:
                resultats[id_ticket] = donnees_json
            else:
                resultats[id_ticket] = {"error": "Extraction echouee"}
            
            # Ecriture incrementielle : on sauvegarde a chaque ticket
            # Cela evite de perdre les donnees si la RAM sature
            f_out.seek(0)
            json.dump(resultats, f_out, indent=4, ensure_ascii=False)
            f_out.truncate()

    print(f"\nTermine ! Resultats sauvegardes dans {FICHIER_RESULTAT}")

if __name__ == "__main__":
    lancer_experience()

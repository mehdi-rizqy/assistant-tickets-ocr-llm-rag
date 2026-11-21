import ollama
import json
import time
import os
from tqdm import tqdm

MODELE_CHOISI = "qwen2.5:1.5b"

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
            options={"num_ctx": 2048, "temperature": 0.0}
        )
        return json.loads(response['message']['content'])
    except Exception:
        return None

def lancer_experience():
    # ATTENTION : Vérifiez que ce chemin correspond à vos fichiers OCR de test !
    DOSSIER_OCR_TEST = "data/processed/ocr_baseline_test" 
    FICHIER_RESULTAT = "reports/resultats_llm_test.json"
    
    os.makedirs("reports", exist_ok=True)
    
    if not os.path.exists(DOSSIER_OCR_TEST):
        print(f"ERREUR : Le dossier {DOSSIER_OCR_TEST} est introuvable. Avez-vous lancé l'OCR sur les images de test ?")
        return

    fichiers = [f for f in os.listdir(DOSSIER_OCR_TEST) if f.endswith(".txt")]
    print(f"Nombre de tickets de TEST a traiter : {len(fichiers)}")
    
    resultats = {}
    
    with open(FICHIER_RESULTAT, "w", encoding="utf-8") as f_out:
        for nom_fichier in tqdm(fichiers, desc="Extraction LLM (Test)"):
            chemin_texte = os.path.join(DOSSIER_OCR_TEST, nom_fichier)
            with open(chemin_texte, "r", encoding="utf-8") as f_in:
                texte_ocr = f_in.read()
            
            time.sleep(0.5)
            donnees_json = extraire_donnees_llm(texte_ocr)
            
            id_ticket = nom_fichier.replace(".txt", "")
            resultats[id_ticket] = donnees_json if donnees_json is not None else {"error": "Echec"}
            
            f_out.seek(0)
            json.dump(resultats, f_out, indent=4, ensure_ascii=False)
            f_out.truncate()

    print("\nTermine ! Resultats sauvegardes.")

if __name__ == "__main__":
    lancer_experience()

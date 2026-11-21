import ollama
import json
import time

# Le modèle validé à l'étape 3.3
MODELE_CHOISI = "qwen2.5:1.5b"

# Le prompt système : très strict pour un petit modèle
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
    """
    Prend le texte brut de l'OCR et retourne un dictionnaire Python (JSON).
    """
    prompt_utilisateur = f"Voici le texte du ticket :\n\n{texte_ocr}\n\nExtrait les données au format JSON."

    print("Appel au LLM en cours...")
    start_time = time.time()
    
    try:
        response = ollama.chat(
            model=MODELE_CHOISI,
            messages=[
                {'role': 'system', 'content': PROMPT_SYSTEME},
                {'role': 'user', 'content': prompt_utilisateur}
            ],
            format="json", # OBLIGE le modèle à générer du JSON valide
            options={
                "num_ctx": 2048, 
                "temperature": 0.0 # Précision maximale
            }
        )
        
        texte_json = response['message']['content']
        donnees = json.loads(texte_json)
        temps_calcul = time.time() - start_time
        
        cles_attendues = {"company", "date", "address", "total"}
        cles_obtenues = set(donnees.keys())
        
        if not cles_attendues.issubset(cles_obtenues):
            print(f"Attention : Il manque des cles. Obtenu : {cles_obtenues}")
            
        print(f"Extraction reussie en {temps_calcul:.2f} secondes.")
        return donnees

    except json.JSONDecodeError as e:
        print(f"Erreur : Le LLM n'a pas genere un JSON valide.\nErreur : {e}")
        return None
    except Exception as e:
        print(f"Erreur lors de l'appel a Ollama : {e}")
        return None

if __name__ == "__main__":
    texte_test = """
    SIME DARBY AUTO
    LOT 12, JALAN INDUSTRI
    TEL: 03-5544 1122
    DATE: 15/06/2019 14:32
    CASHIER: ALI
    TOTAL RM: 70.00
    """
    
    print("--- TEST D'EXTRACTION LLM (3.4) ---")
    resultat = extraire_donnees_llm(texte_test)
    
    if resultat:
        print("\n--- RESULTAT FINAL ---")
        print(json.dumps(resultat, indent=4, ensure_ascii=False))

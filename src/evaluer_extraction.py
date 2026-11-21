import json
import os
import re

FICHIER_LLM = "reports/resultats_llm_dev.json"
DOSSIER_VERITE = "data/raw/sroie/SROIE2019/train/entities"

def normaliser_texte(texte):
    if not texte: return ""
    texte = str(texte).lower()
    texte = re.sub(r'\s+', ' ', texte).strip()
    # On enlève les virgules et points pour faciliter la comparaison des adresses
    texte = texte.replace(',', '').replace('.', '')
    return texte

def extraire_verite_terrain(chemin_fichier):
    donnees = {"company": None, "date": None, "address": None, "total": None}
    try:
        with open(chemin_fichier, 'r', encoding='utf-8') as f:
            contenu = f.read()
            # Si c'est un format JSON
            if contenu.strip().startswith('{'):
                data = json.loads(contenu)
                for k, v in data.items():
                    if k.lower() in donnees: donnees[k.lower()] = v
            # Si c'est le format "company: xxx \n date: yyy"
            else:
                for ligne in contenu.split('\n'):
                    if ':' in ligne:
                        cle, valeur = ligne.split(':', 1)
                        cle = cle.strip().lower()
                        if cle in donnees:
                            donnees[cle] = valeur.strip()
    except Exception as e:
        pass
    return donnees

def evaluer():
    with open(FICHIER_LLM, 'r', encoding='utf-8') as f:
        resultats_llm = json.load(f)
        
    total_images = len(resultats_llm)
    scores_llm = {"company": 0, "date": 0, "address": 0, "total": 0}

    print(f"Évaluation sur {total_images} images...\n")
    
    # On affiche un exemple pour le debug
    exemple_affiche = False

    for id_ticket, extraction_llm in resultats_llm.items():
        chemin_verite = os.path.join(DOSSIER_VERITE, id_ticket + ".txt")
        
        if not os.path.exists(chemin_verite):
            continue # On ignore si le fichier n'existe pas

        verite = extraire_verite_terrain(chemin_verite)

        if extraction_llm is None or "error" in extraction_llm:
            continue

        # Comparaison
        for champ in ["company", "date", "address", "total"]:
            val_llm = normaliser_texte(extraction_llm.get(champ))
            val_vraie = normaliser_texte(verite.get(champ))
            
            if val_llm and val_vraie and val_llm == val_vraie:
                scores_llm[champ] += 1
            elif not exemple_affiche and champ == "total":
                print(f"--- EXEMPLE D'ECHEC (Ticket {id_ticket}) ---")
                print(f"Valeur LLM    : '{val_llm}'")
                print(f"Valeur Vérité : '{val_vraie}'")
                print("-------------------------------------------\n")
                exemple_affiche = True

    # --- AFFICHAGE DES RESULTATS ---
    print("=== RESULTATS DE L'EXTRACTION LLM ===")
    for champ in ["company", "date", "address", "total"]:
        precision = (scores_llm[champ] / total_images) * 100
        print(f"{champ.capitalize():<10} : {scores_llm[champ]:>3}/{total_images} corrects ({precision:.2f}%)")

if __name__ == "__main__":
    evaluer()

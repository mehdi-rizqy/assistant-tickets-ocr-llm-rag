import json
import os
import re
from difflib import SequenceMatcher

FICHIER_LLM = "reports/resultats_llm_dev.json"
DOSSIER_VERITE = "data/raw/sroie/SROIE2019/train/entities"

def similarite_texte(a, b):
    if not a or not b: return 0
    return SequenceMatcher(None, str(a), str(b)).ratio()

def normaliser_texte(texte):
    if not texte: return ""
    texte = str(texte).lower()
    texte = re.sub(r'[^\w\s]', '', texte)
    texte = re.sub(r'\s+', ' ', texte).strip()
    return texte

def extraire_nombre(texte):
    if not texte: return None
    match = re.search(r'(\d+[\.,]?\d*)', str(texte).replace(',', '.'))
    if match:
        try:
            return float(match.group(1))
        except ValueError:
            return None
    return None

def normaliser_date(texte):
    if not texte: return ""
    match = re.search(r'(\d{1,4})[-/](\d{1,2})[-/](\d{1,4})', str(texte))
    if match:
        p1, p2, p3 = match.groups()
        if len(p1) == 4:
            return f"{p3.zfill(2)}/{p2.zfill(2)}/{p1}"
        else:
            return f"{p1.zfill(2)}/{p2.zfill(2)}/{p3}"
    return normaliser_texte(texte)

def extraire_verite_terrain(chemin_fichier):
    donnees = {"company": None, "date": None, "address": None, "total": None}
    try:
        with open(chemin_fichier, 'r', encoding='utf-8') as f:
            contenu = f.read().strip()
            
            # CORRECTION ICI : On gère le format JSON
            if contenu.startswith('{'):
                data = json.loads(contenu)
                for k, v in data.items():
                    if k.lower() in donnees:
                        donnees[k.lower()] = str(v)
            # On gère aussi le format texte classique
            else:
                for ligne in contenu.split('\n'):
                    if ':' in ligne:
                        cle, valeur = ligne.split(':', 1)
                        cle = cle.strip().lower().replace('"', '')
                        if cle in donnees:
                            donnees[cle] = valeur.strip()
    except Exception as e:
        pass # On ignore silencieusement si le fichier est introuvable
    return donnees

def evaluer():
    with open(FICHIER_LLM, 'r', encoding='utf-8') as f:
        resultats_llm = json.load(f)
        
    total_images = len(resultats_llm)
    scores = {"company": 0, "date": 0, "address": 0, "total": 0}

    print(f"Évaluation robuste sur {total_images} images...\n")

    for id_ticket, extraction_llm in resultats_llm.items():
        chemin_verite = os.path.join(DOSSIER_VERITE, id_ticket + ".txt")
        if not os.path.exists(chemin_verite): continue

        verite = extraire_verite_terrain(chemin_verite)
        if extraction_llm is None or "error" in extraction_llm: continue

        # 1. Total (Numérique)
        num_llm = extraire_nombre(extraction_llm.get("total"))
        num_vraie = extraire_nombre(verite.get("total"))
        if num_llm is not None and num_vraie is not None:
            if abs(num_llm - num_vraie) < 0.01:
                scores["total"] += 1

        # 2. Date (Format standardisé)
        date_llm = normaliser_date(extraction_llm.get("date"))
        date_vraie = normaliser_date(verite.get("date"))
        if date_llm and date_llm == date_vraie:
            scores["date"] += 1

        # 3 & 4. Company et Address (Similarité > 80%)
        for champ in ["company", "address"]:
            txt_llm = normaliser_texte(extraction_llm.get(champ))
            txt_vraie = normaliser_texte(verite.get(champ))
            if txt_llm and txt_vraie:
                if similarite_texte(txt_llm, txt_vraie) > 0.8:
                    scores[champ] += 1

    # --- AFFICHAGE ---
    print("=== RESULTATS DE L'EXTRACTION LLM (Match Robuste) ===")
    for champ in ["company", "date", "address", "total"]:
        precision = (scores[champ] / total_images) * 100
        print(f"{champ.capitalize():<10} : {scores[champ]:>3}/{total_images} corrects ({precision:.2f}%)")

if __name__ == "__main__":
    evaluer()

import json
import os
import re
from difflib import SequenceMatcher

DOSSIER_VERITE_TEST = "data/raw/sroie/SROIE2019/test/entities" # Vérifiez le chemin !
FICHIER_LLM = "reports/resultats_llm_test.json"
FICHIER_REGLES = "reports/resultats_regles_test.json"

# (Fonctions de normalisation identiques à la partie 3.5)
def similarite_texte(a, b):
    if not a or not b: return 0
    return SequenceMatcher(None, str(a), str(b)).ratio()

def normaliser_texte(texte):
    if not texte: return ""
    return re.sub(r'\s+', ' ', re.sub(r'[^\w\s]', '', str(texte).lower())).strip()

def extraire_nombre(texte):
    if not texte: return None
    match = re.search(r'(\d+[\.,]?\d*)', str(texte).replace(',', '.'))
    return float(match.group(1)) if match else None

def normaliser_date(texte):
    if not texte: return ""
    match = re.search(r'(\d{1,4})[-/](\d{1,2})[-/](\d{1,4})', str(texte))
    if match:
        p1, p2, p3 = match.groups()
        return f"{p3.zfill(2)}/{p2.zfill(2)}/{p1}" if len(p1) == 4 else f"{p1.zfill(2)}/{p2.zfill(2)}/{p3}"
    return normaliser_texte(texte)

def extraire_verite_terrain(chemin):
    donnees = {"company": None, "date": None, "address": None, "total": None}
    try:
        with open(chemin, 'r', encoding='utf-8') as f:
            contenu = f.read().strip()
            if contenu.startswith('{'):
                for k, v in json.loads(contenu).items():
                    if k.lower() in donnees: donnees[k.lower()] = str(v)
    except: pass
    return donnees

def evaluer_methodes():
    if not os.path.exists(FICHIER_LLM) or not os.path.exists(FICHIER_REGLES):
        print("Erreur : Un des fichiers de résultats est manquant.")
        return

    with open(FICHIER_LLM, 'r') as f: res_llm = json.load(f)
    with open(FICHIER_REGLES, 'r') as f: res_regles = json.load(f)
    
    scores = {
        "LLM": {"company": 0, "date": 0, "address": 0, "total": 0},
        "Regles": {"company": 0, "date": 0, "address": 0, "total": 0}
    }
    total = 0

    for id_ticket, ext_llm in res_llm.items():
        chemin_v = os.path.join(DOSSIER_VERITE_TEST, id_ticket + ".txt")
        if not os.path.exists(chemin_v): continue
        total += 1
        verite = extraire_verite_terrain(chemin_v)
        
        ext_regles = res_regles.get(id_ticket, {})

        for methode, ext in [("LLM", ext_llm), ("Regles", ext_regles)]:
            if ext is None or "error" in ext: continue
            
            # Total
            if abs((extraire_nombre(ext.get("total")) or -1) - (extraire_nombre(verite.get("total")) or -2)) < 0.01:
                scores[methode]["total"] += 1
            # Date
            if normaliser_date(ext.get("date")) == normaliser_date(verite.get("date")):
                scores[methode]["date"] += 1
            # Company & Address
            for champ in ["company", "address"]:
                if similarite_texte(normaliser_texte(ext.get(champ)), normaliser_texte(verite.get(champ))) > 0.8:
                    scores[methode][champ] += 1

    print(f"\n=== RESULTATS FINAUX SUR LE JEU DE TEST ({total} images) ===")
    print(f"{'Champ':<12} | {'Regles (v2b)':<15} | {'LLM (Qwen 1.5B)':<15}")
    print("-" * 50)
    for champ in ["company", "date", "address", "total"]:
        p_regles = (scores["Regles"][champ] / total) * 100
        p_llm = (scores["LLM"][champ] / total) * 100
        print(f"{champ.capitalize():<12} | {p_regles:>6.2f}%         | {p_llm:>6.2f}%")

if __name__ == "__main__":
    evaluer_methodes()

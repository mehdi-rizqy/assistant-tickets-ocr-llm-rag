import json
import os
import re
from difflib import SequenceMatcher

LISTE_TEST = "data/test_list_complete.txt"
DOSSIER_VERITE = "data/raw/sroie/SROIE2019/test/entities"
FICHIER_REGLES = "reports/resultats_regles_test.json"
FICHIER_LLM = "reports/resultats_llm_test_v2_P.json"

def similarite(a, b):
    if not a or not b: return 0
    return SequenceMatcher(None, str(a), str(b)).ratio()

def norm_txt(t):
    if not t: return ""
    return re.sub(r'\s+', ' ', re.sub(r'[^\w\s]', '', str(t).lower())).strip()

def norm_num(t):
    if not t: return None
    m = re.search(r'(\d+[\.,]?\d*)', str(t).replace(',', '.'))
    return float(m.group(1)) if m else None

def norm_date(t):
    if not t: return ""
    m = re.search(r'(\d{1,4})[-/](\d{1,2})[-/](\d{1,4})', str(t))
    if m:
        p1, p2, p3 = m.groups()
        return f"{p3.zfill(2)}/{p2.zfill(2)}/{p1}" if len(p1) == 4 else f"{p1.zfill(2)}/{p2.zfill(2)}/{p3}"
    return norm_txt(t)

def lire_verite(id_ticket):
    data = {"company": None, "date": None, "address": None, "total": None}
    chemin = os.path.join(DOSSIER_VERITE, f"{id_ticket}.txt")
    if not os.path.exists(chemin): return data
    try:
        # ⚠️ CORRECTION ICI : encoding="utf-8"
        with open(chemin, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            if content.startswith('{'):
                for k, v in json.loads(content).items():
                    if k.lower() in data: data[k.lower()] = str(v)
            else:
                for line in content.split('\n'):
                    if ':' in line:
                        k, v = line.split(':', 1)
                        if k.strip().lower() in data: data[k.strip().lower()] = v.strip()
    except: pass
    return data

def evaluer():
    # ⚠️ CORRECTION ICI : ajout de encoding="utf-8" pour tous les open()
    with open(LISTE_TEST, "r", encoding="utf-8") as f: ids = f.read().split()
    with open(FICHIER_REGLES, "r", encoding="utf-8") as f: res_regles = json.load(f)
    with open(FICHIER_LLM, "r", encoding="utf-8") as f: res_llm = json.load(f)
    
    scores = {"Regles": {"company":0, "date":0, "address":0, "total":0, "4champs":0}, 
              "LLM": {"company":0, "date":0, "address":0, "total":0, "4champs":0}}
    total = 0

    for id_ticket in ids:
        verite = lire_verite(id_ticket)
        if not any(verite.values()): continue 
        total += 1
        
        ext_regles = res_regles.get(id_ticket, {})
        ext_llm = res_llm.get(id_ticket, {})
        
        for methode, ext in [("Regles", ext_regles), ("LLM", ext_llm)]:
            if ext is None or "error" in ext: continue
            corrects = 0
            
            if abs((norm_num(ext.get("total")) or -1) - (norm_num(verite.get("total")) or -2)) < 0.01:
                scores[methode]["total"] += 1; corrects += 1
            if norm_date(ext.get("date")) == norm_date(verite.get("date")):
                scores[methode]["date"] += 1; corrects += 1
            if similarite(norm_txt(ext.get("company")), norm_txt(verite.get("company"))) > 0.90:
                scores[methode]["company"] += 1; corrects += 1
            if similarite(norm_txt(ext.get("address")), norm_txt(verite.get("address"))) > 0.90:
                scores[methode]["address"] += 1; corrects += 1
                
            if corrects == 4:
                scores[methode]["4champs"] += 1

    print(f"\n=== RESULTATS FINAUX 3.6 (TEST SUR {total} IMAGES) ===")
    print(f"{'Champ':<12} | {'Regles v2b':<15} | {'LLM v2 + P':<15}")
    print("-" * 50)
    for c in ["company", "date", "address", "total", "4champs"]:
        pr = (scores["Regles"][c]/total)*100
        pl = (scores["LLM"][c]/total)*100
        print(f"{c.capitalize():<12} | {pr:>6.2f}%         | {pl:>6.2f}%")

if __name__ == "__main__":
    evaluer()

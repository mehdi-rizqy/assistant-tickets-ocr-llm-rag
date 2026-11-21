import json
import os

FICHIER_LLM = "reports/resultats_llm_dev.json"
DOSSIER_VERITE = "data/raw/sroie/SROIE2019/train/entities"

with open(FICHIER_LLM, 'r', encoding='utf-8') as f:
    resultats_llm = json.load(f)

# On prend le premier ticket au hasard
premier_ticket = list(resultats_llm.keys())[0]
print(f"--- TEST SUR LE TICKET : {premier_ticket} ---")

# 1. Ce que le LLM a trouvé
print("\n1. Ce que le LLM a extrait :")
print(resultats_llm[premier_ticket])

# 2. Ce que le fichier de vérité terrain contient
chemin_verite = os.path.join(DOSSIER_VERITE, premier_ticket + ".txt")
print(f"\n2. Recherche du fichier vérité ici : {chemin_verite}")
if os.path.exists(chemin_verite):
    print("Le fichier existe ! Voici son contenu brut :")
    with open(chemin_verite, 'r', encoding='utf-8') as f:
        print(f.read())
else:
    print("ERREUR : Le fichier n'existe pas à cet emplacement.")

import json
import pandas as pd
import os

FICHIER_JSON = "reports/resultats_llm_dev.json"
FICHIER_CSV = "data/processed/donnees_powerbi.csv"

def preparer_donnees():
    with open(FICHIER_JSON, 'r', encoding='utf-8') as f:
        donnees = json.load(f)
        
    lignes = []
    for id_ticket, data in donnees.items():
        if data is None or "error" in data:
            continue
            
        lignes.append({
            "ID_Ticket": id_ticket,
            "Entreprise": data.get("company", "Inconnu"),
            "Date": data.get("date", "Inconnue"),
            "Adresse": data.get("address", "Inconnue"),
            "Total": data.get("total", 0)
        })
        
    df = pd.DataFrame(lignes)
    
    # Nettoyage rapide : on convertit Total en float
    df['Total'] = pd.to_numeric(df['Total'], errors='coerce').fillna(0)
    
    # On sauvegarde en CSV
    df.to_csv(FICHIER_CSV, index=False, encoding='utf-8-sig') # utf-8-sig est parfait pour Excel/PowerBI
    print(f"✅ Fichier CSV prêt pour Power BI : {FICHIER_CSV}")
    print(df.head())

if __name__ == "__main__":
    preparer_donnees()

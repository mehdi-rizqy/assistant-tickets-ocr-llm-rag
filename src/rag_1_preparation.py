import json
import os
import sys

FICHIER_LLM = sys.argv[1] if len(sys.argv) > 1 else "reports/resultats_llm_dev.json"
DOSSIER_SORTIE = "data/processed/rag_chunks"
FICHIER_CHUNKS = os.path.join(DOSSIER_SORTIE, "chunks.json")

def preparer_chunks():
    os.makedirs(DOSSIER_SORTIE, exist_ok=True)
    
    with open(FICHIER_LLM, "r", encoding="utf-8") as f:
        donnees = json.load(f)
        
    chunks = []
    print(f"Préparation des chunks pour {len(donnees)} tickets...")
    
    for id_ticket, data in donnees.items():
        if not data or "error" in data:
            continue
            
        # On construit une phrase naturelle
        company = data.get("company") or "Inconnu"
        date = data.get("date") or "Date inconnue"
        total = data.get("total") or "Montant inconnu"
        address = data.get("address") or "Adresse inconnue"
        
        texte_chunk = (
            f"Le ticket numéro {id_ticket} provient de l'entreprise {company}. "
            f"Il a été émis le {date}. "
            f"Le montant total est de {total}. "
            f"L'adresse est : {address}."
        )
        
        # On stocke le texte ET les métadonnées (très important pour le RAG)
        chunks.append({
            "id": id_ticket,
            "texte": texte_chunk,
            "metadata": {
                "company": company,
                "date": date,
                "total": total
            }
        })
        
    with open(FICHIER_CHUNKS, "w", encoding="utf-8") as f:
        json.dump(chunks, f, indent=4, ensure_ascii=False)
        
    print(f"✅ Terminé ! {len(chunks)} chunks sauvegardés dans {FICHIER_CHUNKS}")

if __name__ == "__main__":
    preparer_chunks()

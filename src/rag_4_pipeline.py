import chromadb
from sentence_transformers import SentenceTransformer
import ollama
import os
import re

DOSSIER_CHROMA = "data/processed/chroma_db"
MODELE_LLM = "qwen2.5:1.5b"
os.environ.setdefault("NO_PROXY", "localhost,127.0.0.1,::1")

# On charge le modèle une seule fois
model = SentenceTransformer('all-MiniLM-L6-v2')

def poser_question(question):
    print(f"\n--- Question : {question} ---")
    
    client = chromadb.PersistentClient(path=DOSSIER_CHROMA)
    collection = client.get_collection(name="tickets_sroie")
    
    # --- NOUVEAU : RECHERCHE HYBRIDE ---
    # 1. On cherche si la question contient un ID de ticket (ex: X51006619696)
    match_id = re.search(r'X\d+', question)
    
    if match_id:
        ticket_id = match_id.group(0)
        print(f"Recherche ciblée sur l'ID : {ticket_id}")
        # On filtre par mot-clé exact
        resultats = collection.query(
            query_embeddings=model.encode([question]).tolist(),
            n_results=3,
            where_document={"$contains": ticket_id}
        )
    else:
        # Sinon, on fait la recherche sémantique classique
        resultats = collection.query(
            query_embeddings=model.encode([question]).tolist(),
            n_results=3
        )
    
    contextes = resultats['documents'][0]
    ids_tickets = resultats['ids'][0]
    
    if not contextes:
        print("Aucun document trouvé.")
        return
        
    print(f"Tickets trouvés : {ids_tickets}")
    
    # --- AUGMENTATION ---
    contexte_texte = "\n".join([f"- {txt}" for txt in contextes])
    
    # J'ai amélioré le prompt pour qu'il soit plus direct
    prompt_systeme = """Tu es un assistant spécialisé dans l'analyse de tickets.
Réponds à la question en utilisant UNIQUEMENT le contexte ci-dessous.
Si l'information n'est pas dans le contexte, réponds exactement : "Je ne trouve pas cette information dans les tickets."
Ne sois pas poli, donne juste la réponse."""

    prompt_utilisateur = f"""Contexte:
{contexte_texte}

Question: {question}"""

    # --- GENERATION ---
    try:
        response = ollama.chat(
            model=MODELE_LLM,
            messages=[
                {'role': 'system', 'content': prompt_systeme},
                {'role': 'user', 'content': prompt_utilisateur}
            ],
            options={"num_ctx": 2048, "temperature": 0.0}
        )
        print("\n--- Réponse du RAG ---")
        print(response['message']['content'].strip())
        
    except Exception as e:
        print(f"Erreur : {e}")

if __name__ == "__main__":
    poser_question("Quel est le montant total du ticket X51006619696 ?")
    poser_question("Est-ce que l'entreprise SIME DARBY AUTO apparaît dans les tickets ?")
    poser_question("Quelle est la capitale de la France ?")

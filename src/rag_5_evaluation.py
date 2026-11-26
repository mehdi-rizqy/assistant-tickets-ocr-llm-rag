import chromadb
from sentence_transformers import SentenceTransformer
import ollama
import os
import re

DOSSIER_CHROMA = "data/processed/chroma_db"
MODELE_LLM = "qwen2.5:1.5b"
os.environ.setdefault("NO_PROXY", "localhost,127.0.0.1,::1")

model = SentenceTransformer('all-MiniLM-L6-v2')

# Fonction RAG qui renvoie la réponse (au lieu de l'afficher)
def obtenir_reponse_rag(question):
    client = chromadb.PersistentClient(path=DOSSIER_CHROMA)
    collection = client.get_collection(name="tickets_sroie")
    
    match_id = re.search(r'X\d+', question)
    if match_id:
        resultats = collection.query(
            query_embeddings=model.encode([question]).tolist(),
            n_results=3,
            where_document={"$contains": match_id.group(0)}
        )
    else:
        resultats = collection.query(
            query_embeddings=model.encode([question]).tolist(),
            n_results=3
        )
    
    contextes = resultats['documents'][0]
    if not contextes: return "Aucun contexte"
    
    contexte_texte = "\n".join([f"- {txt}" for txt in contextes])
    prompt_systeme = "Tu es un assistant. Réponds en utilisant UNIQUEMENT le contexte. Si l'info n'y est pas, dis 'Je ne trouve pas cette information dans les tickets'."
    prompt_utilisateur = f"Contexte:\n{contexte_texte}\n\nQuestion: {question}"

    try:
        response = ollama.chat(
            model=MODELE_LLM,
            messages=[{'role': 'system', 'content': prompt_systeme}, {'role': 'user', 'content': prompt_utilisateur}],
            options={"num_ctx": 2048, "temperature": 0.0}
        )
        return response['message']['content'].strip()
    except:
        return "Erreur LLM"

def evaluer_rag():
    # Jeu de test (Golden Dataset) : Question + Mot-clé attendu dans la réponse
    jeu_de_test = [
        {"question": "Quel est le montant total du ticket X51006619696 ?", "attendu": "123"},
        {"question": "Quel est le montant total du ticket X51006008197 ?", "attendu": "56"}, # Vérifie le bon montant dans ton JSON
        {"question": "Quelle est la capitale de la France ?", "attendu": "Je ne trouve pas"},
        {"question": "Est-ce que tu peux me donner la date du ticket X51005577192 ?", "attendu": "2017"} # Vérifie la date
    ]
    
    succes = 0
    total = len(jeu_de_test)
    
    print("=== EVALUATION DU RAG (Q3) ===")
    for test in jeu_de_test:
        print(f"\nQuestion : {test['question']}")
        reponse = obtenir_reponse_rag(test["question"])
        print(f"Réponse RAG : {reponse}")
        
        # On vérifie si le mot-clé attendu est dans la réponse générée
        if test["attendu"].lower() in reponse.lower():
            print("✅ SUCCÈS : Le mot-clé attendu est présent.")
            succes += 1
        else:
            print(f"❌ ÉCHEC : Le mot-clé '{test['attendu']}' est absent.")
            
    taux = (succes / total) * 100
    print(f"\n--- TAUX DE RÉUSSITE GLOBAL : {succes}/{total} ({taux:.2f}%) ---")

if __name__ == "__main__":
    evaluer_rag()


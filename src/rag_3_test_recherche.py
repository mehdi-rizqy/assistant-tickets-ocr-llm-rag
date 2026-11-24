import chromadb
from sentence_transformers import SentenceTransformer

DOSSIER_CHROMA = "data/processed/chroma_db"

def tester_recherche():
    # 1. On charge le modèle d'embedding et la base
    model = SentenceTransformer('all-MiniLM-L6-v2')
    client = chromadb.PersistentClient(path=DOSSIER_CHROMA)
    collection = client.get_collection(name="tickets_sroie")
    
    # 2. On pose une question (tu peux la modifier)
    question = "Quel est le montant total pour l'entreprise SIME DARBY AUTO ?"
    print(f"Question : {question}\n")
    
    # 3. On vectorise la question
    question_vector = model.encode([question]).tolist()
    
    # 4. On cherche les 3 documents les plus similaires
    resultats = collection.query(
        query_embeddings=question_vector,
        n_results=3
    )
    
    # 5. On affiche les résultats
    print("--- TOP 3 DES TICKETS TROUVÉS ---")
    for i in range(len(resultats['ids'][0])):
        print(f"\nRésultat {i+1} (Distance: {resultats['distances'][0][i]:.4f})")
        print(f"ID: {resultats['ids'][0][i]}")
        print(f"Texte: {resultats['documents'][0][i]}")

if __name__ == "__main__":
    tester_recherche()

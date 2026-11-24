import json
import os
import numpy as np
import chromadb

FICHIER_CHUNKS = "data/processed/rag_chunks/chunks.json"
FICHIER_VECTEURS = "data/processed/rag_chunks/embeddings.npy"
DOSSIER_CHROMA = "data/processed/chroma_db" # Le dossier où sera sauvegardée la base

def creer_base_vectorielle():
    print("Initialisation de ChromaDB...")
    # On crée un client persistant pour sauvegarder la base sur le disque
    client = chromadb.PersistentClient(path=DOSSIER_CHROMA)
    
    # On crée (ou récupère) une collection
    collection = client.get_or_create_collection(name="tickets_sroie")
    
    # On vérifie si on n'a pas déjà rempli la base (pour ne pas le faire 2 fois)
    if collection.count() > 0:
        print(f"La base contient déjà {collection.count()} documents. On passe.")
        return

    # Chargement des données
    with open(FICHIER_CHUNKS, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    embeddings = np.load(FICHIER_VECTEURS)
    
    print(f"Ajout de {len(chunks)} documents à la base vectorielle...")
    
    # Préparation des listes pour ChromaDB
    ids = [chunk["id"] for chunk in chunks]
    documents = [chunk["texte"] for chunk in chunks]
    metadatas = [chunk["metadata"] for chunk in chunks]
    
    # Ajout dans la base
    collection.add(
        embeddings=embeddings.tolist(),
        documents=documents,
        metadatas=metadatas,
        ids=ids
    )
    
    print(f"✅ Terminé ! Base vectorielle créée avec {collection.count()} documents.")

if __name__ == "__main__":
    creer_base_vectorielle()

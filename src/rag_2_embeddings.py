import json
import os
from sentence_transformers import SentenceTransformer
import numpy as np

FICHIER_CHUNKS = "data/processed/rag_chunks/chunks.json"
FICHIER_VECTEURS = "data/processed/rag_chunks/embeddings.npy"

def creer_embeddings():
    print("Chargement du modèle d'embedding (all-MiniLM-L6-v2)...")
    # Ce modèle est très léger et rapide
    model = SentenceTransformer('all-MiniLM-L6-v2')
    
    with open(FICHIER_CHUNKS, "r", encoding="utf-8") as f:
        chunks = json.load(f)
        
    textes = [chunk["texte"] for chunk in chunks]
    print(f"Calcul des vecteurs pour {len(textes)} textes...")
    
    # On calcule les vecteurs (c'est rapide sur CPU)
    embeddings = model.encode(textes, show_progress_bar=True)
    
    # On sauvegarde les vecteurs dans un fichier Numpy
    np.save(FICHIER_VECTEURS, embeddings)
    print(f"✅ Terminé ! Vecteurs sauvegardés dans {FICHIER_VECTEURS}")
    print(f"Forme de la matrice : {embeddings.shape} (Nombre de textes, Taille du vecteur)")

if __name__ == "__main__":
    creer_embeddings()

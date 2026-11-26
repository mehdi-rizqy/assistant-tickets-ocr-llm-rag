"""Test de recherche (4.3) : le bon ticket est-il retrouve quand on interroge sur son entreprise ? (recall@k)
Le test ne touche pas a ChromaDB : il encode les chunks en memoire avec le modele donne.
Usage : python src/rag_3_eval_recherche.py [modele_embedding] [nb_questions]"""
import json
import random
import sys
from collections import Counter

import numpy as np
from sentence_transformers import SentenceTransformer

MODELE = sys.argv[1] if len(sys.argv) > 1 else "all-MiniLM-L6-v2"
N = int(sys.argv[2]) if len(sys.argv) > 2 else 30
GABARITS = {
    "precise": "Quel est le montant total du ticket de l'entreprise {c} ?",
    "recherche": "Quels tickets proviennent de l'entreprise {c} ?",
}

with open("data/processed/rag_chunks/chunks.json", encoding="utf-8") as f:
    chunks = json.load(f)
noms = Counter((c["metadata"].get("company") or "").strip().upper() for c in chunks)
uniques = [c for c in chunks
           if (c["metadata"].get("company") or "").strip() not in ("", "Inconnu")
           and noms[c["metadata"]["company"].strip().upper()] == 1]
random.Random(42).shuffle(uniques)
cibles = uniques[:N]
print(f"Modele : {MODELE} | {len(chunks)} chunks | {len(uniques)} entreprises uniques | {len(cibles)} questions par gabarit\n")

modele = SentenceTransformer(MODELE)
E = modele.encode([c["texte"] for c in chunks], normalize_embeddings=True)
ids = [c["id"] for c in chunks]
for nom, gabarit in GABARITS.items():
    rangs, echecs = [], []
    for c in cibles:
        q = modele.encode([gabarit.format(c=c["metadata"]["company"])], normalize_embeddings=True)[0]
        ordre = [ids[k] for k in np.argsort(-(E @ q))]
        r = ordre.index(c["id"]) + 1
        rangs.append(r)
        if r > 3:
            echecs.append((c["metadata"]["company"], r))
    n = len(rangs)
    print(f"[{nom}] recall@1 {sum(r <= 1 for r in rangs)}/{n} | recall@3 {sum(r <= 3 for r in rangs)}/{n} | recall@5 {sum(r <= 5 for r in rangs)}/{n}")
    for c, r in echecs[:5]:
        print(f"      hors du top 3 : {c!r} (rang {r})")

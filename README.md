# Assistant intelligent d'analyse de tickets de caisse et factures (OCR + LLM + RAG)

Projet de Master Systèmes d'Information Décisionnels et Imagerie (FST Errachidia).

## Objectif
Transformer des images de tickets et de factures en données structurées, puis les interroger en langage naturel.

## Questions de recherche
- Q1 : le prétraitement d'image réduit-il le taux d'erreur de l'OCR ?
- Q2 : quelle approche extrait le mieux les champs (règles/regex ou LLM) ?
- Q3 : le RAG améliore-t-il les réponses par rapport à un LLM seul ?

## Installation
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt

Tesseract OCR doit être installé séparément (langues eng et fra).

## État d'avancement
- [x] Environnement et test OCR
- [ ] Dataset SROIE
- [ ] Prétraitement


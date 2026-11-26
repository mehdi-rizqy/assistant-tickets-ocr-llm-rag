import json
import re
import pandas as pd
from pathlib import Path

TOTAL_MAX = 10000 # Pour éviter les valeurs aberrantes

def charger_tableau(chemin):
    """Charge le fichier JSON et le convertit en DataFrame Pandas."""
    echecs = 0
    lignes = []
    try:
        with open(chemin, 'r', encoding='utf-8') as f:
            data = json.load(f)
        for tid, d in data.items():
            if not d or "error" in d:
                echecs += 1
                continue
            lignes.append({
                "id": tid,
                "entreprise": d.get("company"),
                "date_brute": d.get("date"),
                "date": pd.to_datetime(d.get("date"), errors='coerce', dayfirst=True),
                "total_brut": d.get("total"),
                "total": pd.to_numeric(d.get("total"), errors='coerce'),
                "adresse": d.get("address")
            })
    except Exception:
        pass
    
    df = pd.DataFrame(lignes)
    if not df.empty:
        df = df[df["total"] <= TOTAL_MAX]
    return df, echecs

def ajouter_ticket(df, tid, entreprise, adresse, date, total):
    """Ajoute un ticket au DataFrame."""
    new_row = {
        "id": tid, "entreprise": entreprise, "adresse": adresse,
        "date_brute": date, "date": pd.to_datetime(date, errors='coerce', dayfirst=True),
        "total_brut": total, "total": pd.to_numeric(total, errors='coerce')
    }
    return pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)

def fmt_rm(valeur):
    """Formate un montant en RM."""
    if pd.isna(valeur): return "—"
    return f"{valeur:.2f} RM"

def questions_exemples(df):
    """Génère des exemples de questions basés sur les données."""
    exemples = ["Quel est le montant total du ticket X51006619696 ?", "Quels tickets datent de 2018 ?"]
    if not df.empty and df["entreprise"].notna().any():
        top_entreprise = df["entreprise"].dropna().iloc[0]
        exemples.insert(0, f"Quel est le total dépensé chez {top_entreprise} ?")
    return exemples[:3]

def texte_chunk(row):
    """Transforme une ligne du DataFrame en phrase pour le RAG."""
    return f"Le ticket {row['id']} de l'entreprise {row['entreprise']} date du {row['date_brute']} pour un total de {row['total_brut']}."

def rep_structuree(route, titre, faits, tableau=None, ids=None, note="", vide=False):
    """Structure la réponse pour l'interface."""
    return {"route": route, "titre": titre, "faits": faits, "tableau": tableau, "ids": ids or [], "note": note, "vide": vide, "contexte": ""}

def rerank(question, cands):
    """Reclasse les résultats sémantiques (simplifié ici)."""
    return cands

def repondre(question, df):
    """Routeur intelligent : cherche par ID ou par entreprise."""
    # 1. Recherche par ID
    match_id = re.search(r'X\d+', question, re.IGNORECASE)
    if match_id:
        tid = match_id.group(0).upper()
        row = df[df["id"] == tid]
        if not row.empty:
            r = row.iloc[0]
            faits = [("Entreprise", r["entreprise"]), ("Date", r["date_brute"]), ("Total", fmt_rm(r["total"]))]
            return rep_structuree("ticket", f"Ticket {tid}", faits, ids=[tid], note="Recherche exacte par ID.")
            
    # 2. Recherche par entreprise
    for ent in df["entreprise"].dropna().unique():
        if str(ent).lower() in question.lower() and len(str(ent)) > 3:
            row = df[df["entreprise"] == ent]
            total = row["total"].sum()
            return rep_structuree("entreprise", f"Entreprise : {ent}", [("Tickets trouvés", len(row)), ("Total cumulé", fmt_rm(total))], ids=row["id"].tolist())
            
    return None # Si rien ne matche, on laisse le RAG sémantique prendre le relais

import re
from pathlib import Path

import jiwer

RACINE = Path("data/raw/sroie/SROIE2019")


def charger_transcription(split, image_id):
    """Lit le fichier box et renvoie le texte de référence (sans coordonnées)."""
    chemin = RACINE / split / "box" / f"{image_id}.txt"
    lignes = []
    contenu = chemin.read_text(encoding="utf-8", errors="replace")
    for ligne in contenu.splitlines():
        morceaux = ligne.split(",", 8)  # 8 coordonnées, puis le texte
        if len(morceaux) == 9:
            lignes.append(morceaux[8])
    return "\n".join(lignes)


def normaliser(texte):
    """Règles de comparaison : majuscules, espaces réduits."""
    texte = texte.upper()
    texte = re.sub(r"\s+", " ", texte)
    return texte.strip()


def cer_wer(reference, hypothese):
    """Renvoie (CER, WER). None si la référence est vide."""
    ref = normaliser(reference)
    hyp = normaliser(hypothese)
    if not ref:
        return None, None
    if not hyp:
        return 1.0, 1.0
    return jiwer.cer(ref, hyp), jiwer.wer(ref, hyp)

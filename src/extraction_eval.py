"""Outils de mesure pour l'extraction des champs : company, date, address, total."""
import json
import re
import unicodedata
from pathlib import Path

from rapidfuzz import fuzz

RACINE = Path("data/raw/sroie/SROIE2019")
CHAMPS = ["company", "date", "address", "total"]

MOIS = {"JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
        "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12}

_RE_JMA = re.compile(r"(?<!\d)(\d{1,2}) ?[/\-.] ?(\d{1,2}) ?[/\-.] ?(\d{4}|\d{2})(?!\d)")
_RE_AMJ = re.compile(r"(?<!\d)(\d{4}) ?[/\-.] ?(\d{1,2}) ?[/\-.] ?(\d{1,2})(?!\d)")
_RE_JMOIS = re.compile(r"(?<!\d)(\d{1,2})[ /\-.]*([A-Za-z]{3,9})[ /\-.,]*(\d{4}|\d{2})(?!\d)")
_RE_MONTANT = re.compile(r"(?<![\d.,])\d[\d.,]*[.,] ?\d{2}(?!\d)")


def charger_verite(split, image_id):
    """Lit le fichier entities (JSON) d'une image."""
    chemin = RACINE / split / "entities" / f"{image_id}.txt"
    try:
        d = json.loads(chemin.read_text(encoding="utf-8", errors="replace"))
    except json.JSONDecodeError as e:
        raise ValueError(f"{chemin} : JSON invalide ({e})")
    return {c: str(d.get(c, "")) for c in CHAMPS}


def normaliser_texte(s):
    """Majuscules, sans accents, sans ponctuation, espaces reduits."""
    s = unicodedata.normalize("NFKD", str(s or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).upper()
    return re.sub(r"[^A-Z0-9]+", " ", s).strip()


def parse_montant(s):
    """Convertit '193.00', 'RM 193,00' ou '1,234.50' en nombre (None si impossible)."""
    s = re.sub(r"[^\d.,]", "", str(s))
    if not s:
        return None
    m = re.search(r"[.,](\d+)$", s)
    if m and len(m.group(1)) <= 2:  # separateur decimal
        entier = re.sub(r"[.,]", "", s[:m.start()])
        txt = f"{entier or '0'}.{m.group(1)}"
    else:  # separateurs de milliers, ou aucun
        txt = re.sub(r"[.,]", "", s)
    try:
        return round(float(txt), 2)
    except ValueError:
        return None


def _date_iso(j, m, a):
    j, m, a = int(j), int(m), int(a)
    if a < 100:
        a += 2000
    if 1 <= j <= 31 and 1 <= m <= 12 and 1990 <= a <= 2100:
        return f"{a:04d}-{m:02d}-{j:02d}"
    return None


def extraire_dates(texte):
    """Toutes les dates reconnues dans un texte, au format AAAA-MM-JJ (jour en premier)."""
    trouvees = []
    for m in _RE_JMA.finditer(texte):
        trouvees.append(_date_iso(*m.groups()))
    for m in _RE_AMJ.finditer(texte):
        a, mo, j = m.groups()
        trouvees.append(_date_iso(j, mo, a))
    for m in _RE_JMOIS.finditer(texte):
        j, nom, a = m.groups()
        mois = MOIS.get(nom[:3].upper())
        if mois:
            trouvees.append(_date_iso(j, mois, a))
    return [d for d in trouvees if d]


def parse_date(s):
    """Premiere date reconnue dans s (AAAA-MM-JJ), ou None."""
    d = extraire_dates(str(s))
    return d[0] if d else None


def extraire_montants(texte):
    """Tous les montants a deux decimales trouves dans un texte."""
    valeurs = [parse_montant(m.group(0)) for m in _RE_MONTANT.finditer(texte)]
    return [v for v in valeurs if v is not None]


def comparer(champ, ref, pred):
    """Compare une valeur extraite a la reference. Renvoie (exact, similarite)."""
    if pred is None or str(pred).strip() == "":
        return False, 0.0
    if champ == "total":
        a, b = parse_montant(ref), parse_montant(pred)
        ok = a is not None and b is not None and abs(a - b) < 0.005
        return ok, 1.0 if ok else 0.0
    if champ == "date":
        a, b = parse_date(ref), parse_date(pred)
        if a is not None and b is not None:
            ok = a == b
        else:
            ok = normaliser_texte(ref) == normaliser_texte(pred)
        return ok, 1.0 if ok else 0.0
    a, b = normaliser_texte(ref), normaliser_texte(pred)
    return (a == b and a != ""), fuzz.ratio(a, b) / 100


def present_dans_ocr(champ, ref, texte, seuil=0.90):
    """La valeur de reference figure-t-elle dans le texte OCR ? Renvoie (exact, approx)."""
    if champ == "total":
        v = parse_montant(ref)
        ok = v is not None and any(abs(v - x) < 0.005 for x in extraire_montants(texte))
        return ok, ok
    if champ == "date":
        d = parse_date(ref)
        ok = d is not None and d in extraire_dates(texte)
        return ok, ok
    a, t = normaliser_texte(ref), normaliser_texte(texte)
    if not a:
        return False, False
    exact = a in t
    approx = exact or fuzz.partial_ratio(a, t) >= seuil * 100
    return exact, approx


def evaluer(predictions, split, ids):
    """predictions : {id: {champ: valeur}}. Renvoie une ligne de resultats par document."""
    lignes = []
    for i in ids:
        ref = charger_verite(split, i)
        pred = predictions.get(i, {})
        ligne = {"id": i}
        for c in CHAMPS:
            if not ref[c].strip():  # pas de reference : champ non evaluable
                ligne[c], ligne[c + "_sim"] = None, None
                continue
            ok, sim = comparer(c, ref[c], pred.get(c))
            ligne[c] = ok
            ligne[c + "_sim"] = round(sim, 3)
        ligne["tout"] = all(ligne[c] for c in CHAMPS if ligne[c] is not None)
        lignes.append(ligne)
    return lignes

"""Extracteur par regles (v1) : texte OCR -> 4 champs. Voir reports/protocole_3-2.md."""
import re

from extraction_eval import parse_date, parse_montant

SUFFIXES = re.compile(
    r"SDN\.? ?BHD|BHD|ENTERPRISE|TRADING|RESTAURANT|STORE|MART|\bCO\.|COMPANY|CAFE|BAKERY|HOLDINGS|PLT|\bLTD",
    re.I)
REG_NUM = re.compile(r"\(\s*\d{4,}\s*-?\s*[A-Z]?\s*\)")
ADRESSE_STOP = re.compile(
    r"\bTEL\b|PHONE|\bFAX\b|GST|\bREG\b|REG\.|INVOICE|RECEIPT|\bCASH\b|\bBILL\b|\bDATE\b"
    r"|\d{1,2} ?[/\-.] ?\d{1,2} ?[/\-.] ?\d{2,4}", re.I)
SEUL_NUM = re.compile(r"^\(?\s*\d{4,}\s*-?\s*[A-Z]?\s*\)?$")

RE_JMA = re.compile(r"(?<!\d)(\d{1,2}) ?[/\-.] ?(\d{1,2}) ?[/\-.] ?(\d{4}|\d{2})(?!\d)")
RE_AMJ = re.compile(r"(?<!\d)(\d{4}) ?[/\-.] ?(\d{1,2}) ?[/\-.] ?(\d{1,2})(?!\d)")
RE_JMOIS = re.compile(r"(?<!\d)(\d{1,2})[ /\-.]*([A-Za-z]{3,9})[ /\-.,]*(\d{4}|\d{2})(?!\d)")
RE_MONTANT = re.compile(r"(?<![\d.,])\d[\d.,]*[.,] ?\d{2}(?!\d)")

NIVEAUX = (
    re.compile(r"GRAND TOTAL|TOTAL PAYABLE|PAYABLE AMOUNT|AMOUNT PAYABLE|AMOUNT DUE|NETT? TOTAL|ROUNDED TOTAL", re.I),
    re.compile(r"TOTAL.*(INCL|SALES|AMT|AMOUNT)", re.I),
    re.compile(r"TOTAL", re.I),
)
EXCLUS = re.compile(r"SUB[\s-]*TOTAL|QTY|QUANTITY|ITEM|EXCL|BEFORE|CASH|CHANGE|TENDER|DISCOUNT|SAVING", re.I)


def lignes_de(texte):
    return [l.strip() for l in texte.splitlines() if l.strip()]


def tous_montants(texte):
    """Tous les montants du texte, en float."""
    out = []
    for m in RE_MONTANT.finditer(texte):
        v = parse_montant(m.group(0))
        if v is not None:
            out.append(v)
    return out


def extraire_company(lignes):
    for l in lignes[:6]:
        if SUFFIXES.search(l):
            return REG_NUM.sub("", l).strip()
    for l in lignes:
        if sum(c.isalpha() for c in l) >= 3:
            return REG_NUM.sub("", l).strip()
    return None


def extraire_address(lignes, company):
    debut = 0
    for k, l in enumerate(lignes[:8]):
        if company and REG_NUM.sub("", l).strip() == company:
            debut = k + 1
            break
    morceaux = []
    for l in lignes[debut:debut + 8]:
        if ADRESSE_STOP.search(l):
            break
        if SEUL_NUM.match(l):
            continue
        morceaux.append(l)
        if len(morceaux) == 4:
            break
    return " ".join(morceaux) if morceaux else None


def candidats_dates(ligne):
    trouves = []
    for motif in (RE_JMA, RE_AMJ, RE_JMOIS):
        for m in motif.finditer(ligne):
            iso = parse_date(m.group(0))
            if iso and 2000 <= int(iso[:4]) <= 2030:
                trouves.append((m.start(), iso, m.group(0)))
    return [(iso, brut) for _, iso, brut in sorted(trouves)]


def extraire_date(lignes):
    tous = []
    for l in lignes:
        c = candidats_dates(l)
        if c and re.search(r"\bDATE\b", l, re.I):
            return c[0][1]
        tous.extend(c)
    return tous[0][1] if tous else None


def extraire_total(lignes, texte):
    for niveau in NIVEAUX:
        for k, l in enumerate(lignes):
            if niveau.search(l) and not EXCLUS.search(l):
                m = RE_MONTANT.search(l)
                if not m and k + 1 < len(lignes):
                    m = RE_MONTANT.search(lignes[k + 1])
                if m:
                    v = parse_montant(m.group(0))
                    if v is not None:
                        return f"{v:.2f}"
    mt = tous_montants(texte)
    return f"{max(mt):.2f}" if mt else None


def extraire(texte):
    lignes = lignes_de(texte)
    company = extraire_company(lignes)
    return {
        "company": company,
        "date": extraire_date(lignes),
        "address": extraire_address(lignes, company),
        "total": extraire_total(lignes, texte),
    }

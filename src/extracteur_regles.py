"""Extracteur par regles (v2) : texte OCR -> 4 champs. v1 = tag git v1-regles. Voir reports/protocole_3-2.md."""
import re

from extraction_eval import fuzz, parse_date, parse_montant

SUFFIXES = re.compile(
    r"SDN\.? ?BH[DO]|\bBH[DO]\b|\bSB\b|(?<!\w)S/B(?!\w)|ENTERPRISE|TRADING|RESTAURANT|\bSTORE\b|\bMART\b|\bCO\.|COMPANY|CAFE|BAKERY"
    r"|HOLDINGS|\bPLT\b|\bLTD\b|SYARIKAT|PERNIAGAAN", re.I)
# lignes d'enregistrement / de titre : jamais un nom, a sauter dans une adresse
ENREG = re.compile(
    r"COMPANY\s*(NO|REG)|\bCO\.?\s*(NO|REG)|\bROC\b|GST|\bREG\b|REG\.|^\(.*\d{5,}.*\)?$", re.I)
TITRE = re.compile(r"INVOICE|RECEIPT|TAX ?INV", re.I)
REG_NUM = re.compile(r"\(\s*[A-Z]{0,3}\d{4,}[\w\s-]*\)")
DEBUT_FORME = re.compile(r"^(CO\.?|SDN|BHD|RESTAURANT|ENTERPRISE|TRADING)(\s|\.|\(|$)", re.I)
ARRET = re.compile(
    r"\bTEL\b|PHONE|\bFAX\b|\bCASH\b|\bBILL\b|\bDATE\b|\bTOTAL\b|\bQTY\b|CASHIER|\d{1,2}:\d{2}"
    r"|\d{1,2} ?[/\-.] ?\d{1,2} ?[/\-.] ?\d{2,4}|\d{1,2} [A-Za-z]{3,9} \d{4}", re.I)
DEBUT_ADR = re.compile(r"^(NO\b|LOT\b|UNIT\b|LEVEL\b|BLOCK\b|GROUND\b|\d)|JALAN|JLN|LORONG|TAMAN", re.I)
SEUL_NUM = re.compile(r"^\(?\s*\d{4,}\s*-?\s*[A-Z]?\s*\)?$")

RE_JMA = re.compile(r"(?<!\d)(\d{1,2}) ?[/\-.] ?(\d{1,2}) ?[/\-.] ?(\d{4}|\d{2})(?!\d)")
RE_AMJ = re.compile(r"(?<!\d)(\d{4}) ?[/\-.] ?(\d{1,2}) ?[/\-.] ?(\d{1,2})(?!\d)")
RE_JMOIS = re.compile(r"(?<!\d)(\d{1,2})[ /\-.]*([A-Za-z]{3,9})[ /\-.,]*(\d{4}|\d{2})(?!\d)")
RE_MONTANT = re.compile(r"(?<![\d.,])\d[\d.,]*[.,] ?\d{2}(?!\d)")

NIVEAUX = (
    re.compile(r"AFTER ADJ|ROUND|FINAL TOTAL|GRAND TOTAL|TOTAL PAYABLE|PAYABLE AMOUNT|AMOUNT PAYABLE"
               r"|AMOUNT DUE|NETT? TOTAL", re.I),
    re.compile(r"TOTAL.*(INC[LI1]|SALES|AMT|AMOUNT)", re.I),
    re.compile(r"TOTAL", re.I),
)
EXCLUS = re.compile(r"SUB[\s-]*TOTAL|QTY|QUANTITY|ITEM|EX[CE]L|BEFORE|CASH|CHANGE|TENDER|DISCOUNT|SAVING", re.I)
ARRONDI = re.compile(r"ROUND", re.I)
SOUSTOTAL = re.compile(r"SUB[\s-]*TOTAL", re.I)
PAIEMENT = re.compile(r"CASH|CHANGE|TENDER|CREDIT|VISA|CARD|PAID", re.I)


def lignes_de(texte):
    return [l.strip() for l in texte.splitlines() if l.strip()]


def tous_montants(texte):
    out = []
    for m in RE_MONTANT.finditer(texte):
        v = parse_montant(m.group(0))
        if v is not None:
            out.append(v)
    return out


def nettoyer_nom(l):
    l = REG_NUM.sub("", l)
    l = re.sub(r"(?<=BHD)\s*\([^()]*\)?\s*$", "", l, flags=re.I)
    return l.strip()


def eligible(l):
    return sum(c.isalpha() for c in l) >= 3 and not ENREG.search(l) and not TITRE.search(l)


def extraire_company(lignes):
    """Renvoie (nom, indice de la derniere ligne utilisee)."""
    for k, l in enumerate(lignes[:6]):
        if eligible(l) and SUFFIXES.search(l):
            nom = nettoyer_nom(l)
            if k > 0 and DEBUT_FORME.match(nom):
                prev = lignes[k - 1]
                if eligible(prev) and not re.search(r"\d", prev):
                    nom = nettoyer_nom(prev) + " " + nom
            return nom, k
    for k, l in enumerate(lignes):
        nom = nettoyer_nom(l)
        if eligible(l) and nom and sum(c.isalpha() for c in nom) >= 0.6 * len(nom):
            return nom, k
    return None, -1


def extraire_address(lignes, fin, company=None):
    utiles = []
    for l in lignes[fin + 1:fin + 11]:
        if ARRET.search(l):
            break
        if SEUL_NUM.match(l):
            continue
        if ENREG.search(l) or TITRE.search(l):
            if utiles:
                break
            continue
        utiles.append(REG_NUM.sub("", l).strip())
    nom = (company or "").upper()
    while utiles and nom and fuzz.partial_ratio(nom, utiles[0].upper()) >= 85:
        utiles.pop(0)
    morceaux = [l for l in utiles[:4] if l]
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


def valeur(l):
    """Premier montant strictement positif de la ligne (>= 1 sur une ligne d'arrondi : un ajustement est < 1)."""
    minimum = 1.0 if ARRONDI.search(l) else 0.0
    for m in RE_MONTANT.finditer(l):
        v = parse_montant(m.group(0))
        if v is not None and v > 0 and v >= minimum:
            return v
    return None


def extraire_total(lignes, texte):
    for niveau in NIVEAUX:                       # passe 1 : montant sur la ligne du mot-cle
        for l in lignes:
            if niveau.search(l) and not EXCLUS.search(l):
                v = valeur(l)
                if v is not None:
                    return f"{v:.2f}"
    for niveau in NIVEAUX:                       # passe 2 : montant sur la ligne suivante
        for k, l in enumerate(lignes[:-1]):
            if niveau.search(l) and not EXCLUS.search(l) and not RE_MONTANT.search(l):
                nxt = lignes[k + 1]
                if not EXCLUS.search(nxt) and not ARRONDI.search(nxt):
                    v = valeur(nxt)
                    if v is not None:
                        return f"{v:.2f}"
    for l in lignes:                             # passe 3 : sous-total, faute de mieux
        if SOUSTOTAL.search(l):
            v = valeur(l)
            if v is not None:
                return f"{v:.2f}"
    mt = tous_montants("\n".join(l for l in lignes if not PAIEMENT.search(l)))
    return f"{max(mt):.2f}" if mt else None     # passe 4 : plus grand montant hors paiement


def extraire(texte):
    lignes = lignes_de(texte)
    company, fin = extraire_company(lignes)
    return {
        "company": company,
        "date": extraire_date(lignes),
        "address": extraire_address(lignes, fin, company),
        "total": extraire_total(lignes, texte),
    }

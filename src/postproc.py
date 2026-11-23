"""Post-traitement deterministe des sorties du LLM (v2). Voir reports/protocole_3-5b.md : P1, P2, P3.
Il ne fait appel ni au LLM ni a l'extracteur par regles : il ne nettoie que d'apres le texte OCR du ticket."""
import re

REG_PAREN = re.compile(r"\(\s*[A-Za-z]{0,3}\d{4,}[\w\s-]*\)")      # (139386 X), (308282-A)
REG_TIRET = re.compile(r"\b\d{5,}-[A-Za-z]\b")                        # 989625-A, 1000131-K
LONG_NUM = re.compile(r"\b\d{9,}\b")                                   # numeros de TVA ou de telephone colles
COMPANY_NO = re.compile(r"^\s*COMPANY\s*NO\s*:?[^\n,]*[\n,]?", re.I)  # "COMPANY NO: 499702-V" en tete
COUPE = re.compile(r"\b(TEL|FAX|WAX|GST)\b.*$", re.I | re.S)          # tout ce qui suit Tel, Fax, GST
FORME = re.compile(r"^(CO\b|SDN\b|BHD\b|S/B|SB\b|\(M\))", re.I)       # debut d'une ligne de forme juridique
MAISON = re.compile(r"^(NO\b|NO\d|LOT\b|UNIT\b|LEVEL\b|BLOCK\b|\d)", re.I)  # debut d'un numero de maison
MONTANT = re.compile(r"(?<![\d.,])\d[\d.,]*[.,] ?\d{2}(?!\d)")


def _norm(s):
    return re.sub(r"[^A-Z0-9]+", " ", s.upper()).strip()


def _fin(s):
    return re.sub(r"\s+", " ", s).strip(" ,;:-")


def nettoyer_company(s):
    """P1 : retire numeros d'enregistrement et de TVA."""
    return _fin(LONG_NUM.sub("", REG_TIRET.sub("", REG_PAREN.sub("", s))))


def nettoyer_address(s):
    """P1 : retire 'COMPANY NO', telephone, fax, TVA, numeros d'enregistrement."""
    s = COUPE.sub("", COMPANY_NO.sub("", s))
    return _fin(LONG_NUM.sub("", REG_TIRET.sub("", REG_PAREN.sub("", s))))


def completer_company(pred, texte):
    """P2 : si la prediction est une ligne OCR (ou une partie courte d'une ligne), reprend la ligne entiere ;
    si la ligne suivante est une forme juridique (CO. (M) SDN BHD...), l'ajoute."""
    np_ = _norm(pred)
    if len(np_) < 4:
        return pred
    lignes = [l.strip() for l in texte.splitlines() if l.strip()][:12]
    for k, l in enumerate(lignes):
        propre = nettoyer_company(l)
        nl = _norm(propre)
        if nl == np_:
            if k + 1 < len(lignes) and FORME.match(nettoyer_company(lignes[k + 1])):
                return _fin(propre + " " + nettoyer_company(lignes[k + 1]))
            return pred
        if np_ in nl and len(nl) - len(np_) <= 30:
            return propre
    return pred


def completer_address(pred, texte):
    """P2 : si la ligne OCR qui contient le debut de l'adresse commence par un numero (NO 53, LOT 3...), le reprend."""
    jetons = re.findall(r"[A-Za-z0-9]+", re.split(r"[,\n]", pred, maxsplit=1)[0])
    if len(" ".join(jetons)) < 6:
        return pred
    motif = re.compile(r"\b" + r"[^A-Za-z0-9]+".join(map(re.escape, jetons)), re.I)
    for l in texte.splitlines():
        m = motif.search(l)
        if m and m.start() > 0:
            avant = _fin(l[:m.start()])
            if 2 <= len(avant) <= 20 and MAISON.match(avant):
                return avant + ", " + pred
    return pred


def retablir_decimales(pred, texte):
    """P3 : '870' devient '8.70' si une ligne contenant TOTAL porte un montant a decimales dont les chiffres sont 870
    (et si le texte ne contient pas deja un montant egal a 870)."""
    if pred is None or re.search(r"[.,]", pred):
        return pred
    chiffres = re.sub(r"\D", "", pred)
    if len(chiffres) < 3:
        return pred
    for m in MONTANT.finditer(texte):                       # un montant egal a la prediction existe deja : on ne touche pas
        try:
            if abs(float(re.sub(r"\s", "", m.group(0)).replace(",", ".")) - float(chiffres)) < 0.005:
                return pred
        except ValueError:
            pass
    for ligne in texte.splitlines():
        if not re.search(r"TOTAL", ligne, re.I):
            continue
        for m in MONTANT.finditer(ligne):
            if re.sub(r"\D", "", m.group(0)) == chiffres:
                return re.sub(r"\s", "", m.group(0)).replace(",", ".")
    return pred


def post_traiter(p, texte, champs=("company", "address", "total")):
    """Applique P1, P2, P3 a un dictionnaire de predictions du LLM."""
    if not isinstance(p, dict) or "error" in p:
        return p
    q = dict(p)
    if "company" in champs and isinstance(q.get("company"), str):
        c = nettoyer_company(q["company"])
        q["company"] = completer_company(c, texte) if c else None
    if "address" in champs and isinstance(q.get("address"), str):
        a = nettoyer_address(q["address"])
        q["address"] = completer_address(a, texte) if a else None
    if "total" in champs and q.get("total") is not None:
        q["total"] = retablir_decimales(str(q["total"]), texte)
    return q

"""Techniques de pretraitement d'images pour l'OCR.

Chaque fonction prend une image (tableau NumPy) et renvoie une image.
Les images en niveaux de gris ont 2 dimensions, les images couleur en ont 3.
"""
import cv2
import numpy as np


def charger(chemin):
    """Lit une image (compatible avec les chemins Windows)."""
    data = np.fromfile(str(chemin), dtype=np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR)


def gris(img):
    """Niveaux de gris."""
    if img.ndim == 2:
        return img
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def reduire(img, max_cote=2500):
    """Reduit les images trop grandes (plus grand cote > max_cote pixels)."""
    h, w = img.shape[:2]
    m = max(h, w)
    if m <= max_cote:
        return img
    f = max_cote / m
    return cv2.resize(img, (int(w * f), int(h * f)), interpolation=cv2.INTER_AREA)


def agrandir(img, facteur=2.0, seuil=2000):
    """Agrandit les petites images. Ne touche pas aux images deja grandes."""
    h, w = img.shape[:2]
    if max(h, w) >= seuil:
        return img
    return cv2.resize(img, None, fx=facteur, fy=facteur, interpolation=cv2.INTER_CUBIC)


def contraste(img):
    """Ameliore le contraste localement (CLAHE)."""
    g = gris(img)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(g)


def debruiter(img):
    """Supprime les petits points parasites (filtre median)."""
    return cv2.medianBlur(gris(img), 3)


def binariser_otsu(img):
    """Noir et blanc avec un seuil global choisi automatiquement (Otsu)."""
    g = cv2.GaussianBlur(gris(img), (5, 5), 0)
    _, b = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return b


def binariser_adaptatif(img, bloc=31, c=15):
    """Noir et blanc avec un seuil calcule localement (utile si l'eclairage varie)."""
    g = cv2.GaussianBlur(gris(img), (3, 3), 0)
    return cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                 cv2.THRESH_BINARY, bloc, c)


def recadrer_bords(img, marge=5):
    """Retire les bords noirs : garde la plus grande zone claire (le papier)."""
    g = gris(img)
    h, w = g.shape
    flou = cv2.GaussianBlur(g, (9, 9), 0)
    _, masque = cv2.threshold(flou, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))
    masque = cv2.morphologyEx(masque, cv2.MORPH_CLOSE, k)
    contours, _ = cv2.findContours(masque, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return img
    x, y, cw, ch = cv2.boundingRect(max(contours, key=cv2.contourArea))
    if cw * ch < 0.2 * w * h:  # securite : zone trop petite, on ne touche a rien
        return img
    x0, y0 = max(x + marge, 0), max(y + marge, 0)
    x1, y1 = min(x + cw - marge, w), min(y + ch - marge, h)
    return img[y0:y1, x0:x1]


def recadrer_texte(img, marge=0.02):
    """Recadre sur la zone de texte (ticket petit dans une grande image bruitee).

    On compte les pixels sombres par ligne et par colonne : le texte en contient
    beaucoup, les points parasites tres peu. On garde la zone ou la densite est forte.
    """
    g = gris(img)
    h, w = g.shape
    _, inv = cv2.threshold(cv2.GaussianBlur(g, (3, 3), 0), 0, 255,
                           cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    colonnes = (inv > 0).sum(axis=0)
    seuil_c = max(3, 0.10 * np.percentile(colonnes, 99))
    xs = np.where(colonnes > seuil_c)[0]
    if len(xs) == 0:
        return img
    # 2e passage : on compte les lignes seulement dans la bande de colonnes trouvee
    bande = inv[:, xs[0]:xs[-1] + 1]
    lignes = (bande > 0).sum(axis=1)
    seuil_l = max(3, 0.10 * np.percentile(lignes, 99))
    ys = np.where(lignes > seuil_l)[0]
    if len(ys) == 0:
        return img
    mx, my = int(marge * w), int(marge * h)
    x0, x1 = max(xs[0] - mx, 0), min(xs[-1] + mx, w)
    y0, y1 = max(ys[0] - my, 0), min(ys[-1] + my, h)
    if (x1 - x0) * (y1 - y0) < 0.02 * w * h:  # securite : zone trop petite
        return img
    return img[y0:y1, x0:x1]


def marger(img, px=30):
    """Ajoute une bordure blanche (Tesseract lit mieux le texte qui ne touche pas les bords)."""
    return cv2.copyMakeBorder(img, px, px, px, px, cv2.BORDER_CONSTANT,
                              value=(255, 255, 255))


ETAPES = {
    "gris": gris,
    "reduire": reduire,
    "agrandir": agrandir,
    "contraste": contraste,
    "debruiter": debruiter,
    "otsu": binariser_otsu,
    "adaptatif": binariser_adaptatif,
    "recadrer_bords": recadrer_bords,
    "recadrer_texte": recadrer_texte,
    "marger": marger,
}


def appliquer(img, etapes):
    """Applique une liste d'etapes dans l'ordre, par exemple ['gris', 'otsu']."""
    for nom in etapes:
        img = ETAPES[nom](img)
    return img

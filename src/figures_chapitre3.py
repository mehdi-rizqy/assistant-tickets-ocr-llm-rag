# -*- coding: utf-8 -*-
"""Figures du chapitre 3 : lancer depuis la racine du projet : python src\figures_chapitre3.py"""
import glob, re, sys, textwrap
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import cv2
from PIL import Image

RACINE = Path(".").resolve()
sys.path.insert(0, str(RACINE / "src"))
OUT = RACINE / "reports" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
IMG = RACINE / "data" / "raw" / "sroie" / "SROIE2019"
SEUIL_GRANDE = 2500

import pytesseract
_t = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
if _t.exists():
    pytesseract.pytesseract.tesseract_cmd = str(_t)
from preprocessing import appliquer


def chemin_image(i):
    for s in ("train", "test"):
        p = IMG / s / "img" / f"{i}.jpg"
        if p.exists():
            return p
    return None


def charger(prefix, nom):
    fichiers = sorted(glob.glob(str(RACINE / "reports" / f"{prefix}_*.csv")))
    cible = [f for f in fichiers if Path(f).stem == f"{prefix}_{nom}"] or [f for f in fichiers if nom in Path(f).stem]
    if not cible:
        print(f"[!] introuvable : {prefix}_{nom} ; fichiers vus : {[Path(f).name for f in fichiers]}")
        return None
    df = pd.read_csv(cible[0])
    print("lu :", Path(cible[0]).name, "| colonnes :", list(df.columns))
    idc = next((c for c in df.columns if c.lower() in ("id", "image", "ticket_id", "fichier", "file", "name", "nom")), df.columns[0])
    cc = next((c for c in df.columns if c.lower() == "cer"), None) or next(c for c in df.columns if "cer" in c.lower())
    tc = next((c for c in df.columns if any(k in c.lower() for k in ("taille", "size", "cote", "max"))), None)
    out = pd.DataFrame({"id": df[idc].astype(str).str.replace(r"\.(jpg|jpeg|png|txt)$", "", regex=True),
                        "cer": pd.to_numeric(df[cc], errors="coerce")})
    if tc is not None:
        out["taille"] = df[tc].map(lambda v: max([int(x) for x in re.findall(r"\d+", str(v))] or [np.nan]))
    return out


def taille_image(i):
    p = chemin_image(i)
    return max(Image.open(p).size) if p else np.nan


# ---------------------------------------------------------------- Figure 1 : histogramme du CER de départ
b = pd.read_csv(RACINE / "reports" / "resultats_baseline.csv")
cc = next(c for c in b.columns if c.lower() == "cer") if any(c.lower() == "cer" for c in b.columns) else next(c for c in b.columns if "cer" in c.lower())
cer = pd.to_numeric(b[cc], errors="coerce").dropna()
bins = [-0.001, 0.10, 0.30, 0.60, 10]
etiq = ["< 0,10", "0,10 à 0,30", "0,30 à 0,60", "≥ 0,60"]
cnt = pd.cut(cer, bins, labels=etiq).value_counts().reindex(etiq)
print("\nRépartition baseline :", cnt.to_dict(), "| total", int(cnt.sum()), "| CER moyen", round(cer.mean(), 3), "médian", round(cer.median(), 3))
fig, ax = plt.subplots(figsize=(7, 4.2))
bars = ax.bar(etiq, cnt.values, color=["#22c55e", "#3b82f6", "#f59e0b", "#ef4444"])
for r, v in zip(bars, cnt.values):
    ax.text(r.get_x() + r.get_width() / 2, v + 0.8, str(int(v)), ha="center", fontweight="bold")
ax.set_xlabel("Tranche de CER (baseline, sans prétraitement)")
ax.set_ylabel("Nombre d'images")
ax.set_title(f"Répartition du CER de départ ({int(cnt.sum())} images ; moyenne {cer.mean():.3f}, médiane {cer.median():.3f})")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(); fig.savefig(OUT / "fig3_1_histogramme_cer_depart.png", dpi=200); plt.close(fig)

# ---------------------------------------------------------------- Figure 2 : grandes images / autres, avant / après réduction
lignes = []
fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
for ax, (prefix, titre) in zip(axes, (("exp", "Développement"), ("test", "Test"))):
    o, r = charger(prefix, "original"), charger(prefix, "reduire_2500")
    if o is None or r is None:
        ax.set_title(f"{titre} : fichiers introuvables"); continue
    m = o.merge(r[["id", "cer"]], on="id", suffixes=("_orig", "_red"))
    if "taille" not in m.columns or m["taille"].isna().all():
        m["taille"] = m["id"].map(taille_image)
    grande = m["taille"] > SEUIL_GRANDE
    vals = {"Grandes images": (m[grande]["cer_orig"].mean(), m[grande]["cer_red"].mean(), int(grande.sum())),
            "Autres images": (m[~grande]["cer_orig"].mean(), m[~grande]["cer_red"].mean(), int((~grande).sum()))}
    x = np.arange(2); w = 0.36
    a1 = ax.bar(x - w / 2, [v[0] for v in vals.values()], w, label="Original", color="#94a3b8")
    a2 = ax.bar(x + w / 2, [v[1] for v in vals.values()], w, label="Après réduction (2 500 px)", color="#7c3aed")
    for bars in (a1, a2):
        for rr in bars:
            ax.text(rr.get_x() + rr.get_width() / 2, rr.get_height() + 0.005, f"{rr.get_height():.3f}", ha="center", fontsize=9)
    ax.set_xticks(x); ax.set_xticklabels([f"{k}\n(n = {v[2]})" for k, v in vals.items()])
    ax.set_title(f"{titre} ({len(m)} images)")
    ax.spines[["top", "right"]].set_visible(False)
    for k, v in vals.items():
        lignes.append({"jeu": titre, "groupe": k, "n": v[2], "cer_original": round(v[0], 3), "cer_reduire_2500": round(v[1], 3)})
axes[0].set_ylabel("CER moyen (plus bas = mieux)")
axes[0].legend(frameon=False)
fig.suptitle("Effet de la réduction sur le CER, selon la taille de l'image")
fig.tight_layout(); fig.savefig(OUT / "fig3_2_reduction_grandes_vs_autres.png", dpi=200); plt.close(fig)
tab = pd.DataFrame(lignes)
tab.to_csv(OUT / "fig3_2_valeurs.csv", index=False, encoding="utf-8-sig")
print("\n", tab.to_string(index=False))


# ---------------------------------------------------------------- Figures 3 et 4 : exemples avant / après
def lire(p, etapes):
    img = cv2.imread(str(p), cv2.IMREAD_COLOR)
    out = appliquer(img, etapes) if etapes else img
    return out


def ocr(img):
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB) if img.ndim == 3 else img
    return pytesseract.image_to_string(Image.fromarray(rgb), lang="eng")


def extrait(t, n=22, w=46):
    ls = [l for l in t.splitlines() if l.strip()][:n]
    return "\n".join(textwrap.shorten(l, w, placeholder="…") for l in ls) or "(texte vide)"


def cer_csv(i, prefix, nom):
    d = charger(prefix, nom)
    if d is None:
        return None
    v = d.loc[d["id"] == i, "cer"]
    return float(v.iloc[0]) if len(v) else None


def exemple(i, etapes, titre_apres, fichier, nom_pipeline):
    p = chemin_image(i)
    if p is None:
        print(f"[!] image {i} introuvable dans {IMG}"); return
    av = lire(p, None); ap = lire(p, etapes)
    t_av, t_ap = ocr(av), ocr(ap)
    (OUT / f"{fichier}_texte_avant.txt").write_text(t_av, encoding="utf-8")
    (OUT / f"{fichier}_texte_apres.txt").write_text(t_ap, encoding="utf-8")
    cv2.imwrite(str(OUT / f"{fichier}_apres.jpg"), ap)
    c1, c2 = cer_csv(i, "exp", "original"), cer_csv(i, "exp", nom_pipeline)
    s = lambda c: "n/d" if c is None else f"CER {c:.3f}"
    fig, axs = plt.subplots(2, 2, figsize=(11, 9), gridspec_kw={"height_ratios": [3, 2]})
    for a, im, t in ((axs[0, 0], av, f"Avant : {av.shape[1]} × {av.shape[0]} px\n({s(c1)})"),
                     (axs[0, 1], ap, f"{titre_apres} : {ap.shape[1]} × {ap.shape[0]} px\n({s(c2)})")):
        a.imshow(cv2.cvtColor(im, cv2.COLOR_BGR2RGB) if im.ndim == 3 else im, cmap="gray"); a.set_title(t, fontsize=10); a.axis("off")
    for a, t in ((axs[1, 0], t_av), (axs[1, 1], t_ap)):
        a.text(0, 1, extrait(t), va="top", ha="left", family="monospace", fontsize=7.5); a.axis("off")
    fig.suptitle(f"Ticket {i} : texte lu par Tesseract (extrait des premières lignes)")
    fig.tight_layout(); fig.savefig(OUT / f"{fichier}.png", dpi=200); plt.close(fig)
    print(f"\n{i} : OCR refait ici ; CER du CSV : avant {s(c1)} | après {s(c2)}")


exemple("X51007846270", ["reduire"], "Après réduction (2 500 px)", "fig3_3_exemple_A4_reduction", "reduire_2500")
exemple("X51006619696", ["reduire", "contraste"], "Après réduction + contraste", "fig3_4_exemple_contraste", "reduire+contraste")
print("\nFigures écrites dans", OUT)

# -*- coding: utf-8 -*-
"""Figures du chapitre 4. Lancer depuis la racine : python src\figures_chapitre4.py [ID_TICKET]"""
import json, sys, textwrap
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RACINE = Path(".").resolve()
sys.path.insert(0, str(RACINE / "src"))
OUT = RACINE / "reports" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
IMG = RACINE / "data" / "raw" / "sroie" / "SROIE2019"
BASE_JSON = RACINE / "reports" / "resultats_llm_test_v2_P.json"

# ------------------------------------------------------------------ Figure 4.1 : tickets corrects par champ (tableau 4.15, 247 images)
champs = ["Entreprise", "Date", "Adresse", "Total", "4 champs"]
data = {"Règles v2b": [181, 171, 127, 150, 54],
        "LLM brut": [129, 164, 127, 162, 43],
        "LLM + post-traitement": [169, 164, 143, 162, 58],
        "Plafond de l'OCR": [206, 174, 214, 193, 120]}
couleurs = ["#3b82f6", "#f59e0b", "#7c3aed", "#9ca3af"]
fig, ax = plt.subplots(figsize=(10.5, 5))
x = np.arange(len(champs)); w = 0.2
for k, ((nom, v), c) in enumerate(zip(data.items(), couleurs)):
    b = ax.bar(x + (k - 1.5) * w, v, w, label=nom, color=c)
    for r, val in zip(b, v):
        ax.text(r.get_x() + r.get_width() / 2, val + 2, str(val), ha="center", fontsize=8)
ax.set_xticks(x); ax.set_xticklabels(champs)
ax.set_ylabel("Tickets corrects (sur 247)")
ax.set_title("Extraction sur 247 images de test : tickets corrects par champ")
ax.legend(frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.1))
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(); fig.savefig(OUT / "fig4_1_tickets_corrects_par_champ.png", dpi=200); plt.close(fig)

# ------------------------------------------------------------------ Figure 4.2 : écarts LLM - règles avec IC 95 % (tableau 4.16)
ecart = {"Entreprise": (-4.9, -9.7, -0.4), "Date": (-2.8, -6.5, 0.8), "Adresse": (6.5, -0.8, 13.4),
         "Total": (4.9, 0.0, 9.7), "4 champs": (1.6, -3.6, 6.9)}
fig, ax = plt.subplots(figsize=(8.5, 4.6))
for i, (nom, (e, lo, hi)) in enumerate(ecart.items()):
    y = len(ecart) - 1 - i
    exclut0 = lo > 0 or hi < 0
    ax.errorbar(e, y, xerr=[[e - lo], [hi - e]], fmt="o", color="#dc2626" if exclut0 else "#334155",
                capsize=5, markersize=7, lw=2)
    ax.text(hi + 0.6, y, f"{e:+.1f}  [{lo:+.1f} ; {hi:+.1f}]", va="center", fontsize=9)
ax.axvline(0, color="black", lw=1)
ax.set_yticks(range(len(ecart))); ax.set_yticklabels(list(ecart)[::-1])
ax.set_xlim(-14, 22)
ax.set_xlabel("Écart LLM + post-traitement − règles (points de pourcentage, 247 images)")
ax.set_title("Écarts appariés avec intervalle de confiance à 95 %")
ax.text(-13.5, -0.75, "← règles meilleures", fontsize=9, color="#475569")
ax.text(21.5, -0.75, "LLM meilleur →", fontsize=9, color="#475569", ha="right")
ax.set_ylim(-1, len(ecart) - 0.4)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(); fig.savefig(OUT / "fig4_2_ecarts_intervalles.png", dpi=200); plt.close(fig)
print("Figures 4.1 et 4.2 écrites dans", OUT)


# ------------------------------------------------------------------ Figure 4.3 : exemple de ticket (pipeline relancé)
def chemin_image(tid):
    for s in ("test", "train"):
        p = IMG / s / "img" / f"{tid}.jpg"
        if p.exists():
            return s, p
    return None, None


def court(t, n=16, w=58):
    ls = [l for l in str(t).splitlines() if l.strip()][:n]
    return "\n".join(textwrap.shorten(l, w, placeholder="…") for l in ls) or "(vide)"


def exemple(tid):
    import cv2, ollama, pytesseract
    from PIL import Image
    t = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
    if t.exists():
        pytesseract.pytesseract.tesseract_cmd = str(t)
    from preprocessing import appliquer
    from extracteur_llm import PROMPT_SYSTEME
    from prompt_v2 import construire
    from postproc import post_traiter
    from extracteur_regles import extraire as extraire_regles

    split, p = chemin_image(tid)
    if p is None:
        print(f"[!] image {tid} introuvable sous {IMG}"); return
    img = cv2.imread(str(p), cv2.IMREAD_COLOR)
    prep = appliquer(img, ["reduire"])
    rgb = cv2.cvtColor(prep, cv2.COLOR_BGR2RGB) if prep.ndim == 3 else prep
    texte = pytesseract.image_to_string(Image.fromarray(rgb), lang="eng")
    gabarit = "Voici le texte du ticket :\n\n{texte}\n\nExtrait les données au format JSON."
    r = ollama.Client(timeout=180).chat(model="qwen2.5:1.5b", format="json", options={"num_ctx": 2048, "temperature": 0.0, "num_predict": 512},
                                        messages=[{"role": "system", "content": construire(PROMPT_SYSTEME)},
                                                  {"role": "user", "content": gabarit.format(texte=texte)}])
    brut = json.loads(r["message"]["content"])
    final = post_traiter(brut, texte)
    regles = extraire_regles(texte)
    verite = None
    try:
        from extraction_eval import charger_verite, comparer
        verite = charger_verite(split, tid)
    except Exception as e:
        print("(vérité terrain indisponible :", e, ")")

    def juge(champ, ref, pred):
        try:
            from extraction_eval import comparer
            if not (ref or "").strip():
                return " "
            ok, sim = comparer(champ, ref, None if pred is None else str(pred))
            return "OK" if (ok if champ in ("date", "total") else sim >= 0.90) else "X"
        except Exception:
            return " "

    lignes = []
    for c in ("company", "date", "address", "total"):
        ref = (verite or {}).get(c, "")
        lignes.append(f"{c:8s} | vérité : {textwrap.shorten(str(ref), 34, placeholder='…')}\n"
                      f"         | règles : {textwrap.shorten(str(regles.get(c)), 34, placeholder='…')}  [{juge(c, ref, regles.get(c))}]\n"
                      f"         | LLM+P  : {textwrap.shorten(str(final.get(c)), 34, placeholder='…')}  [{juge(c, ref, final.get(c))}]")
    (OUT / f"fig4_3_{tid}_ocr.txt").write_text(texte, encoding="utf-8")
    (OUT / f"fig4_3_{tid}_resultats.json").write_text(json.dumps({"llm_brut": brut, "llm_post_traitement": final, "regles": regles, "verite": verite},
                                                              ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    fig = plt.figure(figsize=(14, 9))
    a = fig.add_axes([0.02, 0.03, 0.30, 0.90]); a.imshow(rgb, cmap="gray"); a.axis("off")
    a.set_title(f"Ticket {tid}", fontsize=11)
    fig.text(0.35, 0.95, "Texte lu par Tesseract (extrait)", fontweight="bold", va="top")
    fig.text(0.35, 0.92, court(texte), family="monospace", fontsize=7, va="top")
    fig.text(0.35, 0.60, "Sortie JSON du LLM (avant post-traitement)", fontweight="bold", va="top")
    fig.text(0.35, 0.575, json.dumps(brut, ensure_ascii=False, indent=1)[:600], family="monospace", fontsize=7, va="top")
    fig.text(0.35, 0.33, "Comparaison par champ  [OK = correct selon le critère du chapitre 2]", fontweight="bold", va="top")
    fig.text(0.35, 0.305, "\n".join(lignes), family="monospace", fontsize=7.5, va="top")
    fig.savefig(OUT / f"fig4_3_exemple_ticket_{tid}.png", dpi=200); plt.close(fig)
    print("Figure 4.3 écrite pour", tid)


if __name__ == "__main__":
    tid = sys.argv[1] if len(sys.argv) > 1 else None
    if tid is None and BASE_JSON.exists():
        ids = [k for k, v in json.loads(BASE_JSON.read_text(encoding="utf-8-sig")).items() if isinstance(v, dict) and "error" not in v]
        tid = next((i for i in ids if chemin_image(i)[1] is not None), None)
    if tid is None:
        print("[!] Aucun ticket choisi : relancez avec un identifiant, ex. python src\\figures_chapitre4.py X51005200931")
    else:
        try:
            exemple(tid)
        except Exception as e:
            print(f"[!] Figure 4.3 non produite : {type(e).__name__}: {e}")

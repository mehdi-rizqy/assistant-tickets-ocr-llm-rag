# -*- coding: utf-8 -*-
"""Mesure des temps par étape et de la mémoire du pipeline complet (chapitre 6).
Lancer depuis la racine du projet, Ollama démarré :  python src/mesure_pipeline.py [--n 10] [--seed 42]"""
import argparse, os, random, statistics, sys, time
from pathlib import Path

# Ollama est local : ne pas passer par un proxy système
_loc = "localhost,127.0.0.1,::1"
os.environ["NO_PROXY"] = _loc + ("," + os.environ["NO_PROXY"] if os.environ.get("NO_PROXY") else "")
os.environ["no_proxy"] = os.environ["NO_PROXY"]

import json
import numpy as np
import pandas as pd

RACINE = Path(".").resolve()
sys.path.insert(0, str(RACINE / "src"))
REPORTS = RACINE / "reports"
IMG = RACINE / "data" / "raw" / "sroie" / "SROIE2019" / "test" / "img"
MODELE_LLM, MODELE_EMB = "qwen2.5:1.5b", "all-MiniLM-L6-v2"

try:
    import psutil
except ImportError:
    psutil = None


def mo(octets):
    return round(octets / 1e6)


def ram_python():
    return mo(psutil.Process(os.getpid()).memory_info().rss) if psutil else None


def ram_ollama():
    if not psutil:
        return None
    tot = 0
    for p in psutil.process_iter(["name", "memory_info"]):
        try:
            if "ollama" in (p.info["name"] or "").lower():
                tot += p.info["memory_info"].rss
        except Exception:
            pass
    return mo(tot)


def ram_systeme():
    return (mo(psutil.virtual_memory().used), mo(psutil.virtual_memory().total)) if psutil else (None, None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    if not IMG.exists():
        sys.exit(f"[!] dossier d'images introuvable : {IMG}")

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

    client = ollama.Client(timeout=180)
    try:
        client.list()
    except Exception as e:
        sys.exit(f"[!] Ollama injoignable ({type(e).__name__}). Lancez l'application Ollama.")
    if psutil is None:
        print("[i] psutil absent : les mesures de mémoire seront omises (pip install psutil).")

    imgs = sorted(IMG.glob("*.jpg"))
    rnd = random.Random(args.seed)
    choix = rnd.sample(imgs, min(args.n, len(imgs)))
    print(f"{len(choix)} images de test tirées au hasard (graine {args.seed})")
    used0, total = ram_systeme()
    print(f"Mémoire système avant tout chargement : {used0} Mo utilisés sur {total} Mo ; Python {ram_python()} Mo ; Ollama {ram_ollama()} Mo")

    # --- chargement du modèle d'embedding et requête ChromaDB (étapes RAG)
    rag = {}
    try:
        from sentence_transformers import SentenceTransformer
        t0 = time.perf_counter()
        emb = SentenceTransformer(MODELE_EMB)
        rag["chargement_embedder_s"] = round(time.perf_counter() - t0, 2)
        try:
            import chromadb
            col = chromadb.PersistentClient(path=str(RACINE / "data" / "processed" / "chroma_db")).get_collection("tickets_sroie")
            tq = []
            for q in ("Quel est le total chez GARDENIA ?", "ticket de librairie", "boulangerie mars 2018", "quittance de parking", "restaurant"):
                t0 = time.perf_counter()
                v = emb.encode([q], normalize_embeddings=True)
                col.query(query_embeddings=v.tolist(), n_results=3)
                tq.append(time.perf_counter() - t0)
            rag["requete_embedding_chroma_mediane_s"] = round(statistics.median(tq), 3)
        except Exception as e:
            print("[i] requête ChromaDB non mesurée :", type(e).__name__, e)
    except Exception as e:
        print("[i] embedder non mesuré :", type(e).__name__, e)

    # --- chargement du LLM (démarrage à froid)
    t0 = time.perf_counter()
    client.chat(model=MODELE_LLM, options={"num_ctx": 2048, "temperature": 0.0, "num_predict": 5},
                messages=[{"role": "user", "content": "Réponds oui."}])
    rag["chargement_llm_s"] = round(time.perf_counter() - t0, 1)
    ram_apres_chargement = (ram_python(), ram_ollama())

    gabarit = "Voici le texte du ticket :\n\n{texte}\n\nExtrait les données au format JSON."
    lignes, pic_py, pic_ol = [], 0, 0
    for k, p in enumerate(choix, 1):
        tm = {}
        try:
            t0 = time.perf_counter()
            img = cv2.imread(str(p), cv2.IMREAD_COLOR)
            h, w = img.shape[:2]
            prep = appliquer(img, ["reduire"])
            rgb = cv2.cvtColor(prep, cv2.COLOR_BGR2RGB) if prep.ndim == 3 else prep
            tm["pretraitement"] = time.perf_counter() - t0
            t0 = time.perf_counter()
            texte = pytesseract.image_to_string(Image.fromarray(rgb), lang="eng")
            tm["ocr"] = time.perf_counter() - t0
            t0 = time.perf_counter()
            r = client.chat(model=MODELE_LLM, format="json", options={"num_ctx": 2048, "temperature": 0.0, "num_predict": 512},
                            messages=[{"role": "system", "content": construire(PROMPT_SYSTEME)},
                                      {"role": "user", "content": gabarit.format(texte=texte)}])
            brut = json.loads(r["message"]["content"])
            tm["llm"] = time.perf_counter() - t0
            t0 = time.perf_counter()
            post_traiter(brut, texte)
            tm["post_traitement"] = time.perf_counter() - t0
            t0 = time.perf_counter()
            extraire_regles(texte)
            tm["regles"] = time.perf_counter() - t0
            ok = True
        except Exception as e:
            ok = False
            print(f"[{k}/{len(choix)}] {p.stem} : échec ({type(e).__name__}: {e})")
        pp, po = ram_python(), ram_ollama()
        pic_py, pic_ol = max(pic_py, pp or 0), max(pic_ol, po or 0)
        if ok:
            tm["total_pipeline"] = tm["pretraitement"] + tm["ocr"] + tm["llm"] + tm["post_traitement"]
            lignes.append({"image": p.stem, "largeur": w, "hauteur": h, **{k_: round(v, 3) for k_, v in tm.items()}, "ram_python_mo": pp, "ram_ollama_mo": po})
            print(f"[{k}/{len(choix)}] {p.stem} ({max(w, h)} px) : total {tm['total_pipeline']:.1f} s (ocr {tm['ocr']:.1f}, llm {tm['llm']:.1f})")

    if not lignes:
        sys.exit("[!] aucune image traitée avec succès")
    df = pd.DataFrame(lignes)
    df.to_csv(REPORTS / "mesure_pipeline.csv", index=False, encoding="utf-8-sig")
    print("\n=== TEMPS PAR ÉTAPE (secondes, sur %d images ; modèle déjà chargé) ===" % len(df))
    cols = ["pretraitement", "ocr", "llm", "post_traitement", "regles", "total_pipeline"]
    print(df[cols].agg(["median", "mean", "max"]).round(3).T.to_string())
    print("\n=== ÉTAPES RAG / CHARGEMENTS ===")
    for k_, v in rag.items():
        print(f"{k_} : {v}")
    print("\n=== MÉMOIRE (Mo) ===")
    print(f"Avant chargement : système {used0}/{total} ; après chargement du LLM : Python {ram_apres_chargement[0]}, Ollama {ram_apres_chargement[1]}")
    print(f"Pics observés pendant le traitement : Python {pic_py}, Ollama {pic_ol}")
    u1, _ = ram_systeme()
    print(f"Mémoire système utilisée à la fin : {u1}/{total}")
    print("\nÉcrit : reports\\mesure_pipeline.csv")


if __name__ == "__main__":
    main()

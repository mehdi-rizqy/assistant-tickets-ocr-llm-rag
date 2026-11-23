"""Passe le LLM (prompt et parametres de src/extracteur_llm.py, version v1) sur une liste de tickets.
Reprend apres interruption, reutilise des predictions deja faites si le texte OCR est strictement identique.
Usage : python src/llm_runner.py --liste data/dev_list.txt --ocr data/processed/ocr_reduire_2500 --sortie reports/xxx.json
        [--reuse-pred reports/resultats_llm_dev.json --reuse-ocr data/processed/ocr_baseline] [--retry-errors]"""
import argparse
import ast
import csv
import json
import os
import time
from pathlib import Path

os.environ.setdefault("NO_PROXY", "localhost,127.0.0.1,::1")   # le client ne doit pas passer par un proxy pour localhost
os.environ.setdefault("no_proxy", os.environ["NO_PROXY"])
import ollama

CLIENT = ollama.Client(timeout=180)   # une requete bloquee leve une erreur au bout de 180 s au lieu d'attendre sans fin


def lire_constante(nom, chemin="src/extracteur_llm.py"):
    """Lit une constante du fichier de la v1 SANS l'executer (le prompt reste identique a celui du depot)."""
    arbre = ast.parse(Path(chemin).read_text(encoding="utf-8-sig"))
    for n in arbre.body:
        if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == nom for t in n.targets):
            return ast.literal_eval(n.value)
    raise SystemExit(f"{nom} introuvable dans {chemin}")


MODELE = lire_constante("MODELE_CHOISI")
PROMPT_SYSTEME = lire_constante("PROMPT_SYSTEME")
GABARIT = "Voici le texte du ticket :\n\n{texte}\n\nExtrait les donn\u00e9es au format JSON."
OPTIONS = {"num_ctx": 2048, "temperature": 0.0, "num_predict": 512}   # num_predict : garde-fou contre une generation sans fin (n'affecte pas les sorties normales)

ap = argparse.ArgumentParser()
ap.add_argument("--liste", required=True)
ap.add_argument("--ocr", required=True)
ap.add_argument("--sortie", required=True)
ap.add_argument("--reuse-pred")
ap.add_argument("--reuse-ocr")
ap.add_argument("--retry-errors", action="store_true")
ap.add_argument("--prompt", choices=["v1", "v2"], default="v1")
a = ap.parse_args()
if a.prompt == "v2":
    from prompt_v2 import construire
    PROMPT_SYSTEME = construire(PROMPT_SYSTEME)

ids = Path(a.liste).read_text(encoding="utf-8").split()
sortie = Path(a.sortie)
res = json.loads(sortie.read_text(encoding="utf-8")) if sortie.exists() else {}
ancien = json.loads(Path(a.reuse_pred).read_text(encoding="utf-8")) if a.reuse_pred else {}
temps_csv = sortie.with_name(sortie.stem + "_temps.csv")


def lire(dossier, i):
    p = Path(dossier) / f"{i}.txt"
    return p.read_text(encoding="utf-8", errors="replace") if p.exists() else None


def sauver():
    tmp = sortie.with_suffix(".tmp")
    tmp.write_text(json.dumps(res, indent=4, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, sortie)


reutilises, a_faire = 0, []
for i in ids:
    if i in res and not ("error" in res[i] and a.retry_errors):
        continue
    texte = lire(a.ocr, i)
    if texte is None:
        raise SystemExit(f"texte OCR introuvable pour {i} dans {a.ocr}")
    if a.reuse_ocr and i in ancien and "error" not in ancien[i] and lire(a.reuse_ocr, i) == texte:
        res[i] = ancien[i]
        reutilises += 1
    else:
        a_faire.append(i)
sauver()
print(f"{len(ids)} tickets ; {len(res) - reutilises} deja faits (reprise) ; {reutilises} reutilises (texte identique) ; {len(a_faire)} a passer au LLM")
print(f"modele {MODELE} ; options {OPTIONS} ; prompt {a.prompt} (v1 lu dans src/extracteur_llm.py)\n")

nouveau = not temps_csv.exists()
with open(temps_csv, "a", newline="", encoding="utf-8") as ft:
    w = csv.writer(ft)
    if nouveau:
        w.writerow(["id", "secondes", "tokens_prompt", "tokens_generes", "statut"])
    consecutives = []
    for k, i in enumerate(a_faire, 1):
        texte = lire(a.ocr, i)
        t0 = time.perf_counter()
        print(f"[{k}/{len(a_faire)}] {i} ...", end="", flush=True)
        statut, tp, tg = "ok", None, None
        try:
            r = CLIENT.chat(model=MODELE, messages=[{"role": "system", "content": PROMPT_SYSTEME},
                                                    {"role": "user", "content": GABARIT.format(texte=texte)}],
                            format="json", options=OPTIONS, keep_alive="30m")
            brut = r["message"]["content"]
            try:
                tp, tg = r["prompt_eval_count"], r["eval_count"]
            except Exception:
                pass
            try:
                res[i] = json.loads(brut)
                if not isinstance(res[i], dict):
                    raise ValueError("pas un objet JSON")
            except Exception as e:
                res[i] = {"error": "Extraction echouee", "cause": f"json invalide : {e}", "brut": brut[:300]}
                statut = "json_invalide"
        except Exception as e:
            res[i] = {"error": "Extraction echouee", "cause": f"{type(e).__name__}: {str(e)[:200]}"}
            statut = "exception"
        dt = round(time.perf_counter() - t0, 1)
        w.writerow([i, dt, tp, tg, statut])
        ft.flush()
        sauver()
        print(f" {dt} s | {statut}", flush=True)
        consecutives = consecutives + [i] if statut == "exception" else []
        if len(consecutives) >= 3:
            cause = res[consecutives[-1]].get("cause")
            for j in consecutives:
                res.pop(j, None)
            sauver()
            print(f"\nARRET : 3 exceptions de suite, rien n'a ete enregistre pour ces tickets. Cause : {cause}")
            raise SystemExit(1)
print(f"\nTermine : {sortie}")

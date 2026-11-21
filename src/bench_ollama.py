"""Benchmark 3.3 : vitesse, memoire et fiabilite du format JSON de modeles Ollama (voir reports/protocole_3-3.md).
Usage : python src\bench_ollama.py modele1 modele2 ...
Le prompt ci-dessous sert a mesurer la vitesse : ce n'est PAS le prompt final de 3.4."""
import csv
import json
import statistics as st
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

URL = "http://localhost:11434"
DOSSIER_OCR = Path("data/processed/ocr_reduire_2500")
CHAMPS = ("company", "date", "address", "total")
SCHEMA = {"type": "object",
          "properties": {c: {"type": ["string", "null"]} for c in CHAMPS},
          "required": list(CHAMPS)}
PROMPT = ("Extract the following fields from this receipt OCR text: company (store name), date, "
          "address, total (final amount to pay). Use null if a field is absent. "
          "Answer with JSON only.\n\nOCR TEXT:\n")
CSV_SORTIE = Path("reports/bench_ollama_3-3.csv")


def appel(chemin, charge=None, timeout=600):
    req = urllib.request.Request(
        URL + chemin, data=None if charge is None else json.dumps(charge).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def generer(modele, texte):
    charge = {"model": modele, "stream": False, "format": SCHEMA, "think": False, "keep_alive": "10m",
              "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 256},
              "messages": [{"role": "user", "content": PROMPT + texte[:4000]}]}
    try:
        return appel("/api/chat", charge)
    except urllib.error.HTTPError as e:
        if e.code == 400:                      # version sans parametre "think" : on reessaie sans
            charge.pop("think")
            return appel("/api/chat", charge)
        raise


def memoire(modele):
    try:
        for m in appel("/api/ps", timeout=30).get("models", []):
            if m.get("name", "").startswith(modele.split(":")[0]):
                return round(m.get("size", 0) / 1e9, 2), round(m.get("size_vram", 0) / 1e9, 2)
    except Exception:
        pass
    return None, None


def mediane(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 1) if xs else None


ids = Path("data/dev_list.txt").read_text(encoding="utf-8").split()[::10]
print(f"{len(ids)} tickets de developpement (1 sur 10) : {ids}\n")
lignes = []
for modele in sys.argv[1:]:
    print(f"=== {modele} ===")
    mem = (None, None)
    for k, i in enumerate(ids):
        texte = (DOSSIER_OCR / f"{i}.txt").read_text(encoding="utf-8", errors="replace")
        l = {"modele": modele, "id": i, "premier_appel": k == 0, "erreur": "", "json_valide": False}
        t0 = time.perf_counter()
        try:
            r = generer(modele, texte)
            l["secondes"] = round(time.perf_counter() - t0, 1)
            l["chargement_s"] = round(r.get("load_duration", 0) / 1e9, 1)
            ev, ed = r.get("eval_count", 0), r.get("eval_duration", 0)
            pc, pd = r.get("prompt_eval_count", 0), r.get("prompt_eval_duration", 0)
            l["tokens_generes"] = ev
            l["tok_s_generation"] = round(ev / (ed / 1e9), 1) if ed else None
            l["tok_s_prompt"] = round(pc / (pd / 1e9), 1) if pd else None
            msg = r.get("message", {})
            l["pensee_car"] = len(msg.get("thinking") or "")
            try:
                d = json.loads(msg.get("content", ""))
                l["json_valide"] = isinstance(d, dict) and all(c in d for c in CHAMPS)
            except json.JSONDecodeError:
                pass
            if k == 2:
                mem = memoire(modele)
        except Exception as e:                 # chargement impossible, memoire, delai depasse...
            l["secondes"] = round(time.perf_counter() - t0, 1)
            l["erreur"] = f"{type(e).__name__}: {str(e)[:150]}"
        print(f"  {i} : {l['secondes']:>6} s | json {'OK' if l['json_valide'] else 'NON'} {l['erreur']}")
        lignes.append(l)
    try:                                       # libere la memoire avant le modele suivant
        appel("/api/generate", {"model": modele, "keep_alive": 0}, timeout=60)
    except Exception:
        pass
    mm = [x for x in lignes if x["modele"] == modele]
    suite = [x for x in mm if not x["premier_appel"] and not x["erreur"]]
    print(f"  -> memoire (Go, dont GPU) : {mem} | 1er appel : {mm[0]['secondes']} s "
          f"(chargement {mm[0].get('chargement_s')} s)")
    print(f"  -> hors 1er appel : mediane {mediane([x['secondes'] for x in suite])} s, "
          f"max {max([x['secondes'] for x in suite], default=None)} s, "
          f"generation {mediane([x['tok_s_generation'] for x in suite])} tok/s, "
          f"lecture du prompt {mediane([x['tok_s_prompt'] for x in suite])} tok/s")
    print(f"  -> JSON valide : {sum(x['json_valide'] for x in mm)} / {len(mm)} ; erreurs : {sum(bool(x['erreur']) for x in mm)}\n")
    for x in mm:
        x["memoire_go"], x["memoire_gpu_go"] = mem

if lignes:
    champs = sorted({c for l in lignes for c in l})
    nouveau = not CSV_SORTIE.exists()
    with open(CSV_SORTIE, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=champs)
        if nouveau:
            w.writeheader()
        w.writerows(lignes)
    print(f"Detail ajoute a {CSV_SORTIE}")

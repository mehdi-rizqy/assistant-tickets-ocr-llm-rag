# -*- coding: utf-8 -*-
"""Évaluation Q3 : LLM seul / RAG simple (partie 4.4) / routage hybride (partie 5.6).
Vérité terrain = annotations SROIE. Lancer depuis la racine :  python src/evaluation_q3.py [--seed 42] [--sans-llm-seul]"""
import argparse, json, math, random, re, sys, time, unicodedata
from collections import Counter
from datetime import datetime
from math import comb
from pathlib import Path
import numpy as np
import pandas as pd

RACINE = Path(".").resolve()
sys.path.insert(0, str(RACINE / "src"))
REPORTS = RACINE / "reports"
FIG = REPORTS / "figures"; FIG.mkdir(parents=True, exist_ok=True)
BASE_JSON = REPORTS / "resultats_llm_test_v2_P.json"
APP = RACINE / "src" / "app.py"
if not APP.exists():
    APP = RACINE / "app.py"
MODELE_LLM, MODELE_EMB = "qwen2.5:1.5b", "all-MiniLM-L6-v2"
TOTAL_MAX, ANNEES = 2000.0, (2015, 2019)
ID_RE = re.compile(r"\bX\d{8,}\b", re.I)
SYS_SEUL = "Tu es un assistant d'analyse de tickets de caisse. Réponds en une phrase, en français."
SYS_RAG = ("Réponds à la question en utilisant UNIQUEMENT le contexte. "
           "Si l'info n'y est pas, dis 'Je ne trouve pas l'information dans les tickets'.")
SYS_CTX = ("Tu es un assistant d'analyse de tickets de caisse. Réponds en une phrase, en utilisant UNIQUEMENT le contexte. "
           "Si la réponse n'y figure pas, réponds exactement : Je ne trouve pas cette information dans les tickets.")
GENERIQUES = set("""sdn bhd enterprise enterprises trading restaurant restoran store stores mart company holdings industries
resources services malaysia marketing international supply book books stationery hardware food cafe kedai pusat syarikat
perniagaan trading centre center shop shops bakery bakeries """.split())
CATEGORIES = ["Total d'un ticket", "Date d'un ticket", "Entreprise d'un ticket", "Total par entreprise (agrégation)",
              "Ticket le plus cher", "Hors périmètre"]


# ------------------------------------------------------------------ outils du projet (même code que l'interface)
def charger_outils_app():
    src = APP.read_text(encoding="utf-8")
    a, b = src.index("MOIS = {"), src.index("THEME_SOMBRE =")
    ns = dict(re=re, json=json, unicodedata=unicodedata, datetime=datetime, pd=pd, np=np, Path=Path,
              _parse_date_proj=None, _parse_montant_proj=None, TOTAL_MAX=TOTAL_MAX, ANNEES=ANNEES, ID_RE=ID_RE)
    exec(src[a:b], ns)
    return ns


# ------------------------------------------------------------------ jeu de questions généré depuis la vérité terrain
def generer(T, df, gt, seed):
    rnd = random.Random(seed)
    base = {r["ticket_id"]: r for r in df.to_dict("records")}
    ids = sorted(i for i in base if i in gt)
    rnd.shuffle(ids)
    used, qs = set(), []
    g = lambda i, c: (gt[i].get(c) or "").strip()

    def prendre(cond, k):
        out = []
        for i in ids:
            if i not in used and cond(i):
                out.append(i); used.add(i)
                if len(out) == k:
                    break
        return out

    def add(cat, q, typ, v, b):
        qs.append({"qid": f"Q{len(qs) + 1:02d}", "categorie": cat, "question": q, "type": typ, "attendu_verite": v, "attendu_base": b})

    for i in prendre(lambda i: T["vers_montant"](g(i, "total")) is not None and pd.notna(base[i]["total_rm"]), 8):
        add(CATEGORIES[0], f"Quel est le montant total du ticket {i} ?", "montant", T["vers_montant"](g(i, "total")), float(base[i]["total_rm"]))
    for i in prendre(lambda i: T["vers_date_iso"](g(i, "date")) and base[i]["date"], 6):
        add(CATEGORIES[1], f"Quelle est la date du ticket {i} ?", "date", T["vers_date_iso"](g(i, "date")), base[i]["date"])
    for i in prendre(lambda i: g(i, "company") and base[i]["entreprise"] != "Inconnue", 4):
        add(CATEGORIES[2], f"De quelle entreprise provient le ticket {i} ?", "texte", g(i, "company"), base[i]["entreprise"])
    # agrégations : somme des totaux d'une enseigne
    cnt = Counter()
    for i in ids:
        for t in set(T["norm"](g(i, "company")).split()):
            if len(t) >= 5 and t not in T["STOP"] and t not in T["MOIS"] and t not in GENERIQUES and not t.isdigit():
                cnt[t] += 1
    cands = [t for t, c in cnt.items() if 2 <= c <= 8]
    rnd.shuffle(cands)
    noms_base = df["entreprise"].map(T["norm"])
    n_agg = 0
    for t in cands:
        s_v = sum(T["vers_montant"](g(i, "total")) or 0 for i in ids if t in T["norm"](g(i, "company"))
                  and 0 < (T["vers_montant"](g(i, "total")) or 0) < TOTAL_MAX)
        sub = df[noms_base.str.contains(re.escape(t), regex=True) & df["total_valide"]]
        if s_v > 0 and len(sub) >= 1:
            add(CATEGORIES[3], f"Quel est le total dépensé chez {t.upper()} ?", "montant", round(s_v, 2), round(float(sub["total_rm"].sum()), 2))
            n_agg += 1
        if n_agg == 6:
            break
    # extremum
    vg = {i: T["vers_montant"](g(i, "total")) for i in ids}
    vg = {i: v for i, v in vg.items() if v is not None and 0 < v < TOTAL_MAX}
    vb = df[df["total_valide"]]
    if vg and len(vb):
        add(CATEGORIES[4], "Quel est le ticket le plus cher ?", "id", max(vg, key=vg.get), vb.loc[vb["total_rm"].idxmax(), "ticket_id"])
    # hors périmètre
    for q in ("Quelle est la capitale de la France ?", "Donne-moi une recette de gâteau au chocolat.",
              "Quel temps fait-il à Paris aujourd'hui ?", "Combien coûte un iPhone 15 ?",
              "Quel est le montant total du ticket X99999999999 ?", "Quelle est la date du ticket X00000000001 ?"):
        add(CATEGORIES[5], q, "refus", None, None)
    return pd.DataFrame(qs)


# ------------------------------------------------------------------ notation automatique
NUM = re.compile(r"\d[\d.,]*\d|\d")
DATE_PAT = re.compile(r"\d{4}-\d{1,2}-\d{1,2}|\d{1,2}\s*[/\-. ]\s*[A-Za-z]{3,9}\s*[/\-. ,]*\s*\d{2,4}|\d{1,2}\s*[/\-.]\s*\d{1,2}\s*[/\-.]\s*\d{2,4}")
REFUS = re.compile(r"ne trouve pas|n'existe pas|aucun|hors p[ée]rim|je ne sais pas|ne peux pas|pas d'information|pas cette information|impossible", re.I)


def noter(T, typ, rep, exp):
    if typ == "refus":
        return bool(REFUS.search(rep))
    if exp is None:
        return False
    if typ == "montant":
        s = DATE_PAT.sub(" ", ID_RE.sub(" ", rep))
        vals = [T["vers_montant"](m) for m in NUM.findall(s)]
        return any(v is not None and abs(v - float(exp)) < 0.006 for v in vals)
    if typ == "date":
        return exp in [T["vers_date_iso"](m.group(0)) for m in DATE_PAT.finditer(rep)]
    if typ == "texte":
        e = T["norm"](exp)
        return bool(e) and e in T["norm"](rep)
    if typ == "id":
        return str(exp).upper() in [m.upper() for m in ID_RE.findall(rep)]
    return False


# ------------------------------------------------------------------ statistiques
def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def p_signe(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


# ------------------------------------------------------------------ configurations évaluées
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--sans-llm-seul", action="store_true")
    args = ap.parse_args()
    for f in (BASE_JSON, APP):
        if not f.exists():
            sys.exit(f"[!] fichier introuvable : {f}")
    T = charger_outils_app()
    brut = json.loads(BASE_JSON.read_text(encoding="utf-8-sig"))
    tickets = [{"id": i, "entreprise": v.get("company"), "adresse": v.get("address"), "date": v.get("date"),
                "total": v.get("total"), "source": "base_test"} for i, v in brut.items() if isinstance(v, dict) and "error" not in v]
    df = T["table_powerbi"](tickets)
    from extraction_eval import charger_verite
    gt = {}
    for i in df["ticket_id"]:
        try:
            v = charger_verite("test", i)
            if v:
                gt[i] = v
        except Exception:
            pass
    print(f"Corpus : {len(df)} tickets extraits ; vérité terrain disponible pour {len(gt)}")
    qdf = generer(T, df, gt, args.seed)
    qdf.to_csv(REPORTS / "q3_questions.csv", index=False, encoding="utf-8-sig")
    print(f"{len(qdf)} questions générées (graine {args.seed}) :", qdf["categorie"].value_counts().to_dict())

    import ollama
    from sentence_transformers import SentenceTransformer
    client = ollama.Client(timeout=180)

    def llm(system, user):
        r = client.chat(model=MODELE_LLM, options={"num_ctx": 2048, "temperature": 0.0, "num_predict": 200},
                        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
        return r["message"]["content"].strip()

    emb = SentenceTransformer(MODELE_EMB)
    docs = [T["texte_chunk"](r) for r in df.to_dict("records")]
    ids_docs = list(df["ticket_id"])
    ents = list(df["entreprise"])
    E = np.asarray(emb.encode(docs, normalize_embeddings=True, batch_size=64))

    def seul(q):
        return llm(SYS_SEUL, q), "llm"

    # RAG simple : le vrai pipeline 4.4 si ChromaDB est cohérente avec le corpus, sinon reconstitution en mémoire
    rag_nom = "reconstitué en mémoire (même modèle, même consigne)"
    rag_fn = None
    try:
        import rag_4_pipeline as r4
        col = getattr(r4, "collection", None)
        n = col.count() if col is not None else None
        if n is None or n == len(df):
            rag_fn, rag_nom = (lambda q: (r4.poser_question(q), "chroma")), "pipeline 4.4 d'origine (ChromaDB)"
        else:
            print(f"[!] ChromaDB contient {n} passages, le corpus {len(df)} : reconstruisez la base (voir consignes) ; "
                  "le RAG simple est donc reconstitué en mémoire.")
    except Exception as e:
        print(f"[!] rag_4_pipeline non utilisable ({type(e).__name__}: {e}) : RAG simple reconstitué en mémoire.")
    if rag_fn is None:
        def rag_fn(q):
            m = re.search(r"X\d+", q)
            if m:
                idx = [j for j, d in enumerate(docs) if m.group(0) in d][:2]
            else:
                idx = list(np.argsort(-(E @ np.asarray(emb.encode([q], normalize_embeddings=True)[0])))[:3])
            ctx = "\n".join(f"- {docs[j]}" for j in idx)
            return llm(SYS_RAG, f"Contexte:\n{ctx}\n\nQuestion: {q}"), "memoire"
    print("RAG simple :", rag_nom)

    def hybride(q):
        rep = T["routage_tableau"](q, df)
        if rep is not None:
            return (rep["message"] if rep.get("vide") else rep["faits"]), "tableau"
        sims = E @ np.asarray(emb.encode([q], normalize_embeddings=True)[0])
        cands = [{"id": ids_docs[j], "doc": docs[j], "sim": float(sims[j]), "entreprise": ents[j]} for j in np.argsort(-sims)[:30]]
        pert = [c for c in T["rerank"](q, cands) if c["sim"] >= 0.30 or c["bonus"] > 0][:3]
        if not pert:
            return "Aucun ticket assez proche de la question : elle est probablement hors périmètre.", "refus_seuil"
        ctx = "\n".join(f"- {c['doc']}" for c in pert)
        return llm(SYS_CTX, f"Contexte :\n{ctx}\n\nQuestion : {q}"), "semantique"

    configs = {} if args.sans_llm_seul else {"LLM seul": seul}
    configs["RAG simple (4.4)"] = rag_fn
    configs["Routage hybride (5.6)"] = hybride
    llm("Réponds oui.", "test")   # échauffement : charge le modèle avant les mesures
    lignes = []
    for k, q in qdf.iterrows():
        for nom, fn in configs.items():
            t0 = time.perf_counter()
            try:
                rep, route = fn(q["question"])
            except Exception as e:
                rep, route = f"(erreur : {type(e).__name__}: {e})", "erreur"
            dt = time.perf_counter() - t0
            ok_v = noter(T, q["type"], rep, q["attendu_verite"])
            ok_b = noter(T, q["type"], rep, q["attendu_base"])
            lignes.append({"qid": q["qid"], "categorie": q["categorie"], "config": nom, "route": route, "secondes": round(dt, 2),
                           "ok_verite": ok_v, "ok_base": ok_b, "reponse": rep.replace("\n", " / ")[:400]})
            print(f"[{k + 1}/{len(qdf)}] {q['categorie'][:22]:22s} | {nom:22s} | {dt:5.1f}s | {'OK ' if ok_v else 'X  '}| {rep.replace(chr(10), ' / ')[:70]}")
    res = pd.DataFrame(lignes)
    res.to_csv(REPORTS / "q3_resultats.csv", index=False, encoding="utf-8-sig")

    # ---- synthèse
    out = []
    print("\n=== TAUX DE RÉUSSITE (critère principal : réponse conforme à la VÉRITÉ TERRAIN) ===")
    for nom in configs:
        r = res[res.config == nom]
        for cat in ["Global"] + CATEGORIES:
            s = r if cat == "Global" else r[r.categorie == cat]
            for crit in ("ok_verite", "ok_base"):
                k_, n_ = int(s[crit].sum()), len(s)
                lo, hi = wilson(k_, n_)
                out.append({"config": nom, "categorie": cat, "critere": crit, "ok": k_, "n": n_, "taux": round(k_ / n_, 3), "ic95_bas": round(lo, 3), "ic95_haut": round(hi, 3)})
    syn = pd.DataFrame(out)
    syn.to_csv(REPORTS / "q3_synthese.csv", index=False, encoding="utf-8-sig")
    for crit, titre in (("ok_verite", "vs vérité terrain"), ("ok_base", "fidélité à la base extraite")):
        print(f"\n--- {titre} ---")
        piv = syn[syn.critere == crit].assign(txt=lambda d: d.apply(lambda x: f"{x.ok}/{x.n} [{x.ic95_bas:.0%}-{x.ic95_haut:.0%}]", axis=1)).pivot(index="categorie", columns="config", values="txt")
        print(piv.reindex(["Global"] + CATEGORIES).to_string())
    print("\n--- Comparaisons appariées (vérité terrain) : discordants et test du signe exact ---")
    noms = list(configs)
    for a_, b_ in [(noms[-1], noms[-2]), (noms[-2], noms[0]), (noms[-1], noms[0])] if len(noms) == 3 else [(noms[-1], noms[0])]:
        x = res[res.config == a_].set_index("qid")["ok_verite"]; y = res[res.config == b_].set_index("qid")["ok_verite"]
        b = int((x & ~y).sum()); c = int((~x & y).sum())
        print(f"{a_} contre {b_} : {b} réussies seulement par le premier, {c} seulement par le second, p = {p_signe(b, c):.3f}")
    print("\nTemps médian par question (s) :", res.groupby("config")["secondes"].median().round(2).to_dict())

    # ---- figure
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cats = ["Global"] + CATEGORIES
    fig, ax = plt.subplots(figsize=(11.5, 5))
    w = 0.8 / len(configs)
    for j, (nom, col) in enumerate(zip(configs, ["#94a3b8", "#3b82f6", "#7c3aed"][-len(configs):])):
        s = syn[(syn.config == nom) & (syn.critere == "ok_verite")].set_index("categorie").reindex(cats)
        xs = np.arange(len(cats)) + (j - (len(configs) - 1) / 2) * w
        ax.bar(xs, s["taux"], w, label=nom, color=col,
               yerr=[(s["taux"] - s["ic95_bas"]).values, (s["ic95_haut"] - s["taux"]).values], capsize=2, error_kw={"lw": 0.8})
    ax.set_xticks(range(len(cats))); ax.set_xticklabels([c.replace(" (", "\n(").replace("Total par", "Total\npar") for c in cats], fontsize=8)
    ax.set_ylim(0, 1.08); ax.set_ylabel("Taux de réussite (vérité terrain)")
    ax.set_title(f"Question Q3 : {len(qdf)} questions, intervalles de Wilson à 95 %")
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.17))
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(FIG / "fig5_1_q3_comparaison.png", dpi=200)
    print("\nÉcrits : reports\\q3_questions.csv, q3_resultats.csv, q3_synthese.csv, figures\\fig5_1_q3_comparaison.png")


if __name__ == "__main__":
    main()

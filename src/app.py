# -*- coding: utf-8 -*-
"""AI Ticket Analyzer : interface Streamlit (parties 5.1 à 5.5), fichier unique.

Placer ce fichier dans src\\ (ou à la racine du projet), puis lancer depuis la racine, venv activé :
    streamlit run src\\app.py

5.1  Interface : 5 pages (Analyse, Assistant, Tableau de bord, Power BI, Démo & état)
5.2  Pipeline complet intégré : image -> prétraitement -> OCR -> LLM -> post-traitement -> RAG
     (optimisation RAM : chargements paresseux + cache, num_ctx 2048, déchargement d'Ollama à la demande)
5.3  Export propre pour Power BI (CSV typé, dates ISO, totaux numériques, indicateurs de validité)
5.4  Guide Power BI (mesures DAX, visuels) + intégration du rapport publié
5.5  Test de bout en bout, état des services, scénario de démonstration, synthèse des métriques
"""
import streamlit as st

st.set_page_config(page_title="AI Ticket Analyzer", page_icon="⚡", layout="wide")

import json
import os
import re
import sys
import time
import base64
import unicodedata
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RACINE = HERE if (HERE / "src").exists() else HERE.parent
for _p in (HERE, RACINE, RACINE / "src"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
os.environ.setdefault("NO_PROXY", "localhost,127.0.0.1,::1")
os.environ.setdefault("no_proxy", os.environ["NO_PROXY"])

# ============================================================ constantes
MODELE_LLM = "qwen2.5:1.5b"
MODELE_EMBEDDING = "all-MiniLM-L6-v2"          # modèle de la collection ChromaDB (partie 4.2)
EMBEDDINGS = ["all-MiniLM-L6-v2", "paraphrase-multilingual-MiniLM-L12-v2"]
DOSSIER_CHROMA = RACINE / "data" / "processed" / "chroma_db"
FICHIER_BASE = RACINE / "reports" / "resultats_llm_test_v2_P.json"
DOSSIER_EXPORT = RACINE / "exports"
DOSSIER_IMG = RACINE / "data" / "raw" / "sroie" / "SROIE2019"
TOTAL_MAX = 2000.0                              # au-delà : erreur probable d'OCR/extraction
ANNEES = (2015, 2019)
ID_RE = re.compile(r"\bX\d{8,}\b", re.I)

SYS_FAITS = ("Tu es un assistant d'analyse de tickets de caisse. Réponds en une ou deux phrases courtes, en français, "
             "en utilisant UNIQUEMENT les faits fournis. Recopie les chiffres tels quels, ne calcule rien, n'invente rien.")
SYS_CONTEXTE = ("Tu es un assistant d'analyse de tickets de caisse. Réponds en une phrase, en utilisant UNIQUEMENT le contexte. "
                "Si la réponse n'y figure pas, réponds exactement : Je ne trouve pas cette information dans les tickets.")

# ============================================================ services du projet (chaque import est isolé)
ERREURS = []
try:
    import cv2
    import pytesseract
    from PIL import Image
    _tess = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
    if _tess.exists():
        pytesseract.pytesseract.tesseract_cmd = str(_tess)
except Exception as e:
    cv2 = pytesseract = Image = None
    ERREURS.append(f"OCR : {e}")
try:
    import ollama
    CLIENT = ollama.Client(timeout=120)
except Exception as e:
    ollama, CLIENT = None, None
    ERREURS.append(f"Ollama : {e}")
try:
    from preprocessing import appliquer
    from extracteur_llm import PROMPT_SYSTEME
    from prompt_v2 import construire
    from postproc import post_traiter
    PIPELINE_OK = True
except Exception as e:
    PIPELINE_OK = False
    ERREURS.append(f"Pipeline (preprocessing / extracteur_llm / prompt_v2 / postproc) : {e}")
try:
    from extracteur_regles import extraire as extraire_regles
except Exception as e:
    extraire_regles = None
    ERREURS.append(f"Règles : {e}")
try:
    from extraction_eval import parse_date as _parse_date_proj, parse_montant as _parse_montant_proj
except Exception:
    _parse_date_proj = _parse_montant_proj = None

# ============================================================ utilitaires purs (testables sans Streamlit)
MOIS = {"jan": 1, "janvier": 1, "january": 1, "feb": 2, "fev": 2, "fevrier": 2, "february": 2, "mar": 3, "mars": 3,
        "march": 3, "apr": 4, "avr": 4, "avril": 4, "april": 4, "may": 5, "mai": 5, "jun": 6, "juin": 6, "june": 6,
        "jul": 7, "juil": 7, "juillet": 7, "july": 7, "aug": 8, "aou": 8, "aout": 8, "august": 8, "sep": 9, "sept": 9,
        "septembre": 9, "september": 9, "oct": 10, "octobre": 10, "october": 10, "nov": 11, "novembre": 11,
        "november": 11, "dec": 12, "decembre": 12, "december": 12}
NOMS_MOIS = ["", "janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
             "novembre", "décembre"]
STOP = set("""quel quelle quels quelles est sont le la les de des du un une ticket tickets total totaux montant depense
depenses depense chez en au aux et ou pour dans sur combien liste lister donne moi affiche afficher plus moins cher chers
moyen moyenne somme tous toutes mon ma mes ce cette cet dernier avec par que qui facture factures achat achats achete
nombre maximum minimum entreprise magasin societe date datent datant emis emise cumule cumulee""".split())


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def vers_montant(x):
    """Montant en nombre (None si impossible)."""
    if x is None:
        return None
    if _parse_montant_proj is not None:
        try:
            v = _parse_montant_proj(x)
            if v is not None:
                return float(v)
        except Exception:
            pass
    s = re.sub(r"[^\d.,]", "", str(x))
    if "," in s and "." in s:
        s = s.replace(",", "")
    else:
        s = s.replace(",", ".")
    try:
        return round(float(s), 2) if s else None
    except ValueError:
        return None


def _iso(j, mo, a):
    a += 2000 if a < 100 else 0
    try:
        return datetime(a, mo, j).strftime("%Y-%m-%d")
    except ValueError:
        return None


def vers_date_iso(x):
    """Date AAAA-MM-JJ (jour en premier) ; gère 25-01-16, 14 Mar 2018, 14/JUN/2017, 2018-03-14."""
    if not x:
        return None
    s = str(x).strip()
    m = re.search(r"\b(\d{4})[/\-.](\d{1,2})[/\-.](\d{1,2})\b", s)
    if m:
        return _iso(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    m = re.search(r"(\d{1,2})\s*[/\-. ]\s*([A-Za-z]{3,9})\s*[/\-. ,]*\s*(\d{2,4})", s)
    if m and norm(m.group(2)) in MOIS:
        return _iso(int(m.group(1)), MOIS[norm(m.group(2))], int(m.group(3)))
    m = re.search(r"(\d{1,2})\s*[/\-.]\s*(\d{1,2})\s*[/\-.]\s*(\d{4}|\d{2})\b", s)
    if m:
        return _iso(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    if _parse_date_proj is not None:
        try:
            r = _parse_date_proj(s)
            if r and re.match(r"\d{4}-\d{2}-\d{2}$", str(r)):
                return str(r)
        except Exception:
            pass
    return None


def charger_base(chemin):
    """JSON de résultats (id -> champs) ; ignore les tickets en échec."""
    try:
        brut = json.loads(Path(chemin).read_text(encoding="utf-8-sig"))
    except Exception:
        return []
    return [{"id": i, "entreprise": v.get("company"), "adresse": v.get("address"), "date": v.get("date"),
             "total": v.get("total"), "source": "base_test"}
            for i, v in brut.items() if isinstance(v, dict) and "error" not in v]


def table_powerbi(tickets):
    """Liste de dicts {id, entreprise, adresse, date, total, source} -> DataFrame propre (5.3)."""
    lignes = []
    for t in tickets:
        iso = vers_date_iso(t.get("date"))
        d = pd.to_datetime(iso, errors="coerce") if iso else pd.NaT
        tot = vers_montant(t.get("total"))
        ok_date = bool(pd.notna(d)) and ANNEES[0] <= d.year <= ANNEES[1]
        lignes.append({
            "ticket_id": t.get("id"),
            "entreprise": (t.get("entreprise") or "").strip() or "Inconnue",
            "adresse": (t.get("adresse") or "").strip(),
            "date": d.strftime("%Y-%m-%d") if ok_date else "",
            "annee": int(d.year) if ok_date else None,
            "mois": int(d.month) if ok_date else None,
            "mois_annee": d.strftime("%Y-%m") if ok_date else "",
            "total_rm": tot,
            "date_valide": ok_date,
            "total_valide": bool(tot is not None and 0 < tot < TOTAL_MAX),
            "source": t.get("source", ""),
        })
    df = pd.DataFrame(lignes)
    for c in ("annee", "mois"):
        if c in df:
            df[c] = df[c].astype("Int64")
    return df


def texte_chunk(r):
    return (f"Le ticket numéro {r['ticket_id']} provient de l'entreprise {r['entreprise']}. "
            f"Il a été émis le {r['date'] or 'Inconnu'}. Le montant total est de "
            f"{'Inconnu' if pd.isna(r['total_rm']) else r['total_rm']}. L'adresse est : {r['adresse'] or 'Inconnue'}.")


# ---------------------------------------------------------------- routage hybride : calculs sur le tableau
def extraire_periode(qn):
    """(mois, annee) détectés dans la question normalisée."""
    mois = annee = None
    for t in qn.split():
        if t in MOIS and len(t) >= 3 and mois is None:
            mois = MOIS[t]
        if re.fullmatch(r"20\d{2}", t):
            annee = int(t)
    return mois, annee


def filtrer(df, qn):
    """Applique entreprise + période déduites de la question. Renvoie (df filtré, libellé du filtre)."""
    noms = df["entreprise"].map(norm)
    toks = [t for t in qn.split() if len(t) >= 4 and t not in STOP and t not in MOIS and not t.isdigit()
            and not ID_RE.match(t)]
    toks = [t for t in toks if noms.str.contains(re.escape(t), regex=True).any()]
    out, lib = df, []
    if toks:
        m = pd.Series(True, index=df.index)
        for t in toks:
            m &= noms.str.contains(re.escape(t), regex=True)
        if not m.any():
            m = pd.Series(False, index=df.index)
            for t in toks:
                m |= noms.str.contains(re.escape(t), regex=True)
        out = out[m.values]
        lib.append("entreprise ~ " + ", ".join(toks))
    mois, annee = extraire_periode(qn)
    if mois:
        out = out[out["mois"] == mois]
        lib.append(NOMS_MOIS[mois])
    if annee:
        out = out[out["annee"] == annee]
        lib.append(str(annee))
    return out, " · ".join(lib)


def vue_table(d):
    return d[["ticket_id", "entreprise", "date", "total_rm"]].rename(columns={"ticket_id": "id", "total_rm": "total (RM)"})


def routage_tableau(question, df):
    """Renvoie un dict de réponse calculée, {'vide': True,...} si le filtre ne donne rien, ou None si la question
    n'est pas une question de calcul/liste (elle passera alors à la recherche sémantique)."""
    qn = norm(question)
    m = ID_RE.search(question)
    if m:
        d = df[df["ticket_id"].str.upper() == m.group(0).upper()]
        if d.empty:
            return {"vide": True, "message": f"Le ticket {m.group(0)} n'existe pas dans la base."}
        r = d.iloc[0]
        faits = (f"- Entreprise : {r['entreprise']}\n- Date : {r['date'] or 'illisible'}\n"
                 f"- Total : {r['total_rm'] if pd.notna(r['total_rm']) else 'illisible'} RM\n- Adresse : {r['adresse'] or 'inconnue'}")
        return {"vide": False, "route": "Fiche ticket", "titre": f"Ticket {r['ticket_id']}", "faits": faits,
                "contexte": faits, "tableau": None, "ids": [r["ticket_id"]]}
    mots = set(qn.split())
    veut_max = "plus cher" in qn or "plus eleve" in qn or "maximum" in mots or "plus grand" in qn
    veut_min = "moins cher" in qn or "moins eleve" in qn or "minimum" in mots
    veut_nb = bool(re.search(r"(combien de|nombre de) (ticket|facture)", qn))
    veut_moy = "moyen" in qn or "moyenne" in qn
    veut_somme = bool(mots & {"total", "somme", "depense", "depenses", "depense", "cumule"}) or "combien" in mots
    veut_liste = bool(mots & {"tickets", "ticket", "liste", "lister", "factures"}) and ("quels" in mots or "liste" in mots
                                                                                        or "lister" in mots or "quelles" in mots)
    if not (veut_max or veut_min or veut_nb or veut_moy or veut_somme or veut_liste):
        return None
    sub, lib = filtrer(df, qn)
    if sub.empty:
        return {"vide": True, "message": "Aucun ticket ne correspond à ces critères" + (f" ({lib})." if lib else ".")}
    v = sub[sub["total_valide"]]
    titre = "Calcul sur le tableau extrait" + (f" · {lib}" if lib else "")
    note = f"Totaux > {TOTAL_MAX:.0f} RM ou illisibles exclus des calculs ({len(sub) - len(v)} ticket(s) écarté(s))."
    if (veut_max or veut_min) and not v.empty:
        r = v.loc[v["total_rm"].idxmax() if veut_max else v["total_rm"].idxmin()]
        faits = (f"- Ticket : {r['ticket_id']}\n- Entreprise : {r['entreprise']}\n- Date : {r['date'] or 'illisible'}\n"
                 f"- Total : {r['total_rm']:.2f} RM")
        return {"vide": False, "route": "Maximum" if veut_max else "Minimum", "titre": titre, "faits": faits,
                "contexte": faits, "tableau": None, "note": note, "ids": [r["ticket_id"]]}
    if veut_nb:
        faits = f"- Nombre de tickets : {len(sub)}"
        return {"vide": False, "route": "Comptage", "titre": titre, "faits": faits, "contexte": faits,
                "tableau": vue_table(sub).head(30), "note": note, "ids": list(sub["ticket_id"].head(3))}
    if veut_liste and not veut_somme and not veut_moy:
        faits = f"- {len(sub)} ticket(s) trouvé(s)"
        return {"vide": False, "route": "Liste", "titre": titre, "faits": faits, "contexte": faits,
                "tableau": vue_table(sub).head(30), "note": note, "ids": list(sub["ticket_id"].head(3))}
    if v.empty:
        return {"vide": True, "message": "Aucun total fiable pour ces tickets."}
    if veut_moy and not veut_somme:
        faits = f"- Tickets : {len(v)}\n- Ticket moyen : {v['total_rm'].mean():.2f} RM"
        route = "Moyenne"
    else:
        faits = f"- Tickets : {len(v)}\n- Total cumulé : {v['total_rm'].sum():.2f} RM\n- Ticket moyen : {v['total_rm'].mean():.2f} RM"
        route = "Somme"
    return {"vide": False, "route": route, "titre": titre, "faits": faits, "contexte": faits,
            "tableau": vue_table(sub).head(30), "note": note, "ids": list(sub["ticket_id"].head(3))}


def rerank(question, cands):
    """Bonus lexical : mots de la question présents dans le nom de l'entreprise."""
    toks = [t for t in norm(question).split() if len(t) >= 4 and t not in STOP and t not in MOIS]
    for c in cands:
        nom = norm(c.get("entreprise", ""))
        c["bonus"] = (sum(t in nom for t in toks) / len(toks)) if toks else 0.0
    return sorted(cands, key=lambda c: c["sim"] + 0.5 * c["bonus"], reverse=True)


# ============================================================ thème et style
THEME_SOMBRE = st.get_option("theme.base") == "dark"
try:   # thème sombre au prochain lancement
    _cfg = RACINE / ".streamlit" / "config.toml"
    if not _cfg.exists():
        _cfg.parent.mkdir(exist_ok=True)
        _cfg.write_text('[theme]\nbase = "dark"\nprimaryColor = "#8b5cf6"\n', encoding="utf-8")
except Exception:
    pass
st.markdown("""<style>
@keyframes glow { 0%{background-position:0% 50%} 50%{background-position:100% 50%} 100%{background-position:0% 50%} }
.hero { background: linear-gradient(120deg,#4f46e5,#7c3aed,#06b6d4,#4f46e5); background-size:300% 300%; animation: glow 12s ease infinite;
        padding: 1.4rem 2rem; border-radius: 18px; margin-bottom: 1rem; box-shadow: 0 10px 30px rgba(79,70,229,.35); }
.hero h1 { margin: 0; color: #fff !important; font-weight: 800; font-size: 2rem; }
.hero p { margin: .3rem 0 0; color: #e0e7ff !important; }
.pipe { display:flex; gap:.4rem; flex-wrap:wrap; margin:.3rem 0 1rem; }
.pipe span { background:#eef2ff; border:1px solid #c7d2fe; border-radius:10px; padding:.3rem .7rem; font-weight:600; font-size:.85rem; color:#3730a3; }
.chip { display:inline-block; padding:.15rem .7rem; border-radius:999px; background:#7c3aed; color:#fff; font-size:.8rem; font-weight:600; }
.stButton>button { background: linear-gradient(135deg,#6366f1,#a855f7); color:#fff !important; border:0; border-radius:12px; font-weight:600; transition:.2s; }
.stButton>button:hover { transform: scale(1.02); box-shadow: 0 0 20px rgba(168,85,247,.55); }
[data-testid="stMetric"] { border:1px solid rgba(148,163,184,.4); border-radius:14px; padding:.8rem 1rem; }
</style>""", unsafe_allow_html=True)
if THEME_SOMBRE:
    st.markdown("<style>.stApp{background:radial-gradient(circle at 15% 20%,#1b2340 0%,#0b0f19 55%)}"
                ".pipe span{background:#1e293b;border-color:#334155;color:#c7d2fe}</style>", unsafe_allow_html=True)

# ============================================================ mémoire de session
for cle, defaut in (("tickets", []), ("messages", []), ("analyse", None), ("fichier", None), ("url_powerbi", ""),
                    ("pending", None), ("embedding", MODELE_EMBEDDING), ("k", 3), ("seuil", 0.30)):
    if cle not in st.session_state:
        st.session_state[cle] = defaut


# ============================================================ services (5.2 : chargements paresseux + cache = RAM maîtrisée)
@st.cache_resource(show_spinner="Chargement du modèle d'embedding…")
def charger_embedder(nom):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(nom)


@st.cache_resource(show_spinner=False)
def client_chroma():
    import chromadb
    return chromadb.PersistentClient(path=str(DOSSIER_CHROMA))


def collection_chroma():
    try:
        return client_chroma().get_collection(name="tickets_sroie")
    except Exception:
        return None


@st.cache_data(ttl=15, show_spinner=False)
def ollama_pret():
    try:
        return CLIENT is not None and MODELE_LLM.split(":")[0] in str(CLIENT.list())
    except Exception:
        return False


def decharger_llm():
    """Libère la RAM utilisée par Ollama (keep_alive=0)."""
    try:
        CLIENT.generate(model=MODELE_LLM, prompt="", keep_alive=0)
        return True
    except Exception:
        return False


def ram_processus():
    try:
        import psutil
        return psutil.Process(os.getpid()).memory_info().rss / 1e6
    except Exception:
        return None


def trouver_image(tid):
    for split in ("test", "train"):
        p = DOSSIER_IMG / split / "img" / f"{tid}.jpg"
        if p.exists():
            return p
    return None


def verite_terrain(tid):
    try:
        from extraction_eval import charger_verite
        for split in ("test", "train"):
            if (DOSSIER_IMG / split / "img" / f"{tid}.jpg").exists():
                return charger_verite(split, tid)
    except Exception:
        pass
    return None


def juger(champ, ref, pred):
    """Critère 3.1 : total et date exacts ; similarité >= 0,90 pour entreprise et adresse."""
    try:
        from extraction_eval import comparer
        if not (ref or "").strip():
            return None
        ok, sim = comparer(champ, ref, None if pred is None else str(pred))
        return bool(ok) if champ in ("date", "total") else bool(sim >= 0.90)
    except Exception:
        return None


def executer_pipeline(octets):
    """Image -> prétraitement -> OCR -> LLM -> post-traitement (+ règles pour comparer). Renvoie aussi les temps."""
    temps = {}
    t = time.perf_counter()
    img = cv2.imdecode(np.frombuffer(octets, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("image illisible")
    prep = appliquer(img, ["reduire"])
    if prep.ndim == 3:
        prep = cv2.cvtColor(prep, cv2.COLOR_BGR2RGB)
    temps["Prétraitement"] = time.perf_counter() - t
    t = time.perf_counter()
    texte = pytesseract.image_to_string(Image.fromarray(prep), lang="eng")
    temps["OCR"] = time.perf_counter() - t
    t = time.perf_counter()
    gabarit = "Voici le texte du ticket :\n\n{texte}\n\nExtrait les données au format JSON."
    r = CLIENT.chat(model=MODELE_LLM, format="json", keep_alive="5m",
                    options={"num_ctx": 2048, "temperature": 0.0, "num_predict": 512},
                    messages=[{"role": "system", "content": construire(PROMPT_SYSTEME)},
                              {"role": "user", "content": gabarit.format(texte=texte)}])
    brut = json.loads(r["message"]["content"])
    temps["LLM"] = time.perf_counter() - t
    t = time.perf_counter()
    final = post_traiter(brut, texte)
    temps["Post-traitement"] = time.perf_counter() - t
    regles = extraire_regles(texte) if extraire_regles else {}
    return {"texte": texte, "brut": brut, "final": final, "regles": regles, "temps": temps}


def ajouter_session(tid, final):
    st.session_state.tickets = [t for t in st.session_state.tickets if t["id"] != tid]
    st.session_state.tickets.append({"id": tid, "entreprise": final.get("company"), "adresse": final.get("address"),
                                     "date": final.get("date"), "total": final.get("total"), "source": "session"})


def tous_les_tickets(avec_base=True):
    base = charger_base(FICHIER_BASE) if avec_base else []
    session = {t["id"]: t for t in st.session_state.tickets}
    base = [t for t in base if t["id"] not in session]   # la session remplace la base
    return base + list(session.values())


def tableau():
    df = table_powerbi(tous_les_tickets())
    return None if df.empty else df


# ---------------------------------------------------------------- recherche sémantique (ChromaDB ou index mémoire)
@st.cache_resource(show_spinner="Indexation des tickets…")
def index_memoire(nom, items):
    return np.asarray(charger_embedder(nom).encode([i[1] for i in items], normalize_embeddings=True, batch_size=64))


def recherche_semantique(question, df, k=3, seuil=0.30):
    nom = st.session_state.get("embedding", MODELE_EMBEDDING)
    items = tuple((r["ticket_id"], texte_chunk(r), r["entreprise"]) for r in df.to_dict("records"))
    if not items:
        return None
    q = np.asarray(charger_embedder(nom).encode([question], normalize_embeddings=True)[0])
    col = collection_chroma()
    cands, source = [], "index en mémoire"
    if col is not None and nom == MODELE_EMBEDDING and col.count() == len(items):
        try:
            res = col.query(query_embeddings=[q.tolist()], n_results=min(30, col.count()))
            noms = dict(zip(df["ticket_id"], df["entreprise"]))
            for i, d, dist in zip(res["ids"][0], res["documents"][0], res["distances"][0]):
                cands.append({"id": i, "doc": d, "sim": 1 - dist / 2, "entreprise": noms.get(i, "")})
            source = "ChromaDB"
        except Exception:
            cands = []
    if not cands:
        sims = index_memoire(nom, items) @ q
        for j in np.argsort(-sims)[:30]:
            cands.append({"id": items[j][0], "doc": items[j][1], "sim": float(sims[j]), "entreprise": items[j][2]})
    pert = [c for c in rerank(question, cands) if c["sim"] >= seuil or c["bonus"] > 0][:k]
    return (pert, source) if pert else None


def rediger(contexte, question, strict=False):
    if CLIENT is None:
        return ""
    try:
        r = CLIENT.chat(model=MODELE_LLM, keep_alive="5m", options={"num_ctx": 2048, "temperature": 0.0, "num_predict": 300},
                        messages=[{"role": "system", "content": SYS_CONTEXTE if strict else SYS_FAITS},
                                  {"role": "user", "content": f"{'Contexte' if strict else 'Faits'} :\n{contexte}\n\nQuestion : {question}"}])
        return r["message"]["content"].strip()
    except Exception as e:
        return f"(LLM indisponible : {type(e).__name__})"


def repondre_question(question):
    """Ordre : dernier ticket de la session -> routage hybride (tableau) -> recherche sémantique -> hors périmètre."""
    tickets = st.session_state.tickets
    if not ID_RE.search(question) and re.search(r"\b(dernier|ajouté|ajoute|ce ticket|cette facture)\b", question.lower()):
        if not tickets:
            return {"vide": True, "message": "Vous n'avez pas encore analysé de ticket dans cette session."}
        t = tickets[-1]
        faits = f"- Entreprise : {t['entreprise']}\n- Date : {t['date']}\n- Total : {t['total']}\n- Adresse : {t['adresse']}"
        return {"vide": False, "route": "Dernier ticket", "titre": f"Ticket {t['id']}", "faits": faits, "contexte": faits,
                "tableau": None, "ids": [t["id"]]}
    df = tableau()
    if df is None:
        return {"vide": True, "message": "Aucune donnée : analysez un ticket ou vérifiez reports/resultats_llm_test_v2_P.json."}
    rep = routage_tableau(question, df)
    if rep is not None:
        return rep
    try:
        trouve = recherche_semantique(question, df, k=st.session_state["k"], seuil=st.session_state["seuil"])
    except Exception as e:
        return {"vide": True, "message": f"Recherche sémantique indisponible ({type(e).__name__}: {e})."}
    if trouve is None:
        return {"vide": True, "message": "Aucun ticket assez proche de la question : elle est probablement hors périmètre. "
                                         "Le LLM n'est pas sollicité pour ne pas inventer de réponse."}
    pert, source = trouve
    contexte = "\n".join(f"- {c['doc']}" for c in pert)
    tab = pd.DataFrame([{"id": c["id"], "entreprise": c["entreprise"], "similarité": round(c["sim"], 3)} for c in pert])
    return {"vide": False, "route": f"Recherche sémantique ({source})", "titre": "Tickets les plus proches",
            "faits": contexte, "contexte": contexte, "tableau": tab, "ids": [c["id"] for c in pert], "strict": True}


def montrer_images(ids):
    imgs = [(i, trouver_image(i)) for i in (ids or [])[:3]]
    imgs = [(i, p) for i, p in imgs if p]
    if imgs:
        for c, (i, p) in zip(st.columns(len(imgs)), imgs):
            c.image(str(p), caption=i, width=200)


# ============================================================ PAGE 1 : Analyse (5.1 + 5.2)
def page_analyse():
    st.subheader("📸 Analyse d'un ticket : de l'image aux données")
    st.markdown('<div class="pipe"><span>🖼️ Image</span><span>→</span><span>🔧 Réduction 2500 px</span><span>→</span>'
                '<span>🔤 OCR Tesseract</span><span>→</span><span>🧠 LLM qwen2.5</span><span>→</span>'
                '<span>🧹 Post-traitement</span><span>→</span><span>📦 JSON + base</span></div>', unsafe_allow_html=True)
    c1, c2 = st.columns([1, 1.2], gap="large")
    with c1:
        fichier = st.file_uploader("Glissez l'image d'un ticket", type=["jpg", "jpeg", "png"])
        if fichier is not None:
            if st.session_state.fichier != fichier.name:
                st.session_state.analyse, st.session_state.fichier = None, fichier.name
            octets = fichier.getvalue()
            st.image(octets, caption=fichier.name, width=420)
            if st.button("🚀 Lancer le pipeline et ajouter à la base de la session", type="primary"):
                if not PIPELINE_OK or CLIENT is None or cv2 is None:
                    st.error("Pipeline indisponible : voir l'état des services dans la barre latérale.")
                elif not ollama_pret():
                    st.error("Ollama n'est pas joignable : lancez-le puis réessayez.")
                else:
                    try:
                        with st.status("Pipeline en cours…", expanded=True) as statut:
                            st.write("Prétraitement, OCR, LLM, post-traitement…")
                            res = executer_pipeline(octets)
                            statut.update(label="Pipeline terminé ✅", state="complete")
                        tid = Path(fichier.name).stem
                        res["id"], res["verite"] = tid, verite_terrain(tid)
                        st.session_state.analyse = res
                        ajouter_session(tid, res["final"])
                        st.toast("Ticket ajouté : interrogeable dans l'Assistant, le Tableau de bord et l'export.", icon="✅")
                    except Exception as e:
                        st.error(f"Le pipeline a échoué : {type(e).__name__}: {e}")
    with c2:
        res = st.session_state.analyse
        if res is None:
            st.info("👈 Importez une image et lancez le pipeline.")
            return
        f = res["final"]
        k1, k2 = st.columns(2)
        k1.metric("Entreprise", f.get("company") or "—")
        k2.metric("Total", f.get("total") or "—")
        k3, k4 = st.columns(2)
        k3.metric("Date", f.get("date") or "—")
        k4.metric("Adresse", (f.get("address") or "—")[:30])
        st.bar_chart(pd.Series(res["temps"], name="secondes"), horizontal=True)
        st.caption(" · ".join(f"{k} {v:.1f} s" for k, v in res["temps"].items()) + f" · total {sum(res['temps'].values()):.1f} s")
        regles = res["regles"] or {}
        champs = ("company", "date", "address", "total")
        comp = pd.DataFrame({"LLM + post-traitement": {k: f.get(k) for k in champs},
                             "Règles v2b": {k: regles.get(k) for k in champs}}).astype(str)
        v = res.get("verite")
        if v:
            for col, src in (("LLM + post-traitement", f), ("Règles v2b", regles)):
                comp[col] = [f"{comp.loc[k, col]} " + {True: "✅", False: "❌", None: ""}[juger(k, v.get(k), src.get(k))] for k in champs]
            comp["Vérité terrain"] = [v.get(k) for k in champs]
        st.markdown("**Comparaison LLM / règles (question Q2)**")
        st.dataframe(comp)
        if v:
            st.caption("✅/❌ : critère de la partie 3.1 (total et date exacts, similarité ≥ 0,90 pour le texte).")
        with st.expander("Texte lu par l'OCR"):
            st.text(res["texte"])
        with st.expander("JSON brut du LLM (avant post-traitement)"):
            st.json(res["brut"])


# ============================================================ PAGE 2 : Assistant RAG hybride
EXEMPLES = ["Quel est le total dépensé chez GARDENIA ?", "Quel est le ticket le plus cher ?",
            "Quels tickets datent de mars 2018 ?", "Combien de tickets dans la base ?"]


def page_assistant():
    st.subheader("💬 Assistant : posez vos questions sur les tickets")
    redaction = st.toggle("Rédiger la réponse avec le LLM local", value=True)
    st.caption("Routage hybride : les calculs (totaux, sommes, listes par mois) se font sur le tableau extrait, pas par le LLM ; "
               "les autres questions passent par la recherche sémantique (ChromaDB).")
    cols = st.columns(len(EXEMPLES))
    for c, ex in zip(cols, EXEMPLES):
        if c.button(ex, key="ex_" + ex):
            st.session_state.pending = ex
    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m.get("tableau") is not None and len(m["tableau"]):
                st.dataframe(m["tableau"], hide_index=True)
            montrer_images(m.get("ids"))
    q = st.chat_input("Ex : total dépensé chez GARDENIA en mars 2018 ?") or st.session_state.pending
    st.session_state.pending = None
    if not q:
        return
    st.session_state.messages.append({"role": "user", "content": q})
    with st.chat_message("user"):
        st.markdown(q)
    with st.chat_message("assistant"):
        t0 = time.perf_counter()
        with st.spinner("Recherche…"):
            rep = repondre_question(q)
        tab, ids = None, []
        if rep["vide"]:
            texte = rep["message"]
            st.markdown(texte)
        else:
            st.markdown(f'<span class="chip">{rep["route"]}</span> **{rep["titre"]}**', unsafe_allow_html=True)
            texte = rep["faits"]
            st.markdown(texte)
            if rep.get("note"):
                st.caption(rep["note"])
            tab, ids = rep.get("tableau"), rep.get("ids", [])
            if tab is not None and len(tab):
                st.dataframe(tab, hide_index=True)
            montrer_images(ids)
            if redaction and ollama_pret():
                with st.spinner("Rédaction…"):
                    phrase = rediger(rep["contexte"], q, rep.get("strict", False))
                if phrase:
                    st.info(phrase)
                    texte += f"\n\n> {phrase}"
        st.caption(f"⏱️ {time.perf_counter() - t0:.1f} s")
    st.session_state.messages.append({"role": "assistant", "content": texte, "tableau": tab, "ids": ids})


# ============================================================ PAGE 3 : Tableau de bord
def page_dashboard():
    st.subheader("📊 Tableau de bord des dépenses")
    df = table_powerbi(tous_les_tickets())
    if df.empty:
        st.info("Aucune donnée : analysez un ticket ou vérifiez reports/resultats_llm_test_v2_P.json.")
        return
    top_all = df.groupby("entreprise")["total_rm"].sum().sort_values(ascending=False).index.tolist()
    choix = st.multiselect("Filtrer par entreprise (vide = toutes)", top_all[:60])
    if choix:
        df = df[df["entreprise"].isin(choix)]
    v = df[df["total_valide"]]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Tickets", len(df))
    k2.metric("Dépenses cumulées", f"{v['total_rm'].sum():,.2f} RM")
    k3.metric("Ticket moyen", f"{v['total_rm'].mean():,.2f} RM" if len(v) else "—")
    k4.metric("Entreprises", df["entreprise"].nunique())
    g1, g2 = st.columns(2)
    if len(v):
        g1.markdown("**Top 10 des entreprises par dépenses**")
        g1.bar_chart(v.groupby("entreprise")["total_rm"].sum().sort_values(ascending=False).head(10))
        cuts = pd.cut(v["total_rm"], [0, 10, 25, 50, 100, 250, TOTAL_MAX], include_lowest=True)
        g2.markdown("**Répartition des montants (RM)**")
        g2.bar_chart(cuts.value_counts().sort_index().rename(lambda i: str(i)))
    mois = v[v["mois_annee"] != ""].groupby("mois_annee")["total_rm"].sum()
    if len(mois):
        st.markdown("**Dépenses par mois**")
        st.line_chart(mois)
    st.markdown("**Qualité des données extraites**")
    q1, q2, q3 = st.columns(3)
    q1.progress(float(df["date_valide"].mean()), text=f"Date lisible : {df['date_valide'].mean():.0%}")
    q2.progress(float(df["total_valide"].mean()), text=f"Total fiable : {df['total_valide'].mean():.0%}")
    q3.progress(float((df["entreprise"] != "Inconnue").mean()), text=f"Entreprise : {(df['entreprise'] != 'Inconnue').mean():.0%}")
    st.caption(f"Les totaux supérieurs à {TOTAL_MAX:.0f} RM sont exclus des calculs (erreurs probables d'OCR ou d'extraction).")


# ============================================================ PAGE 4 : Power BI (5.3 + 5.4)
DAX = """Total Dépenses = CALCULATE(SUM(tickets_powerbi[total_rm]), tickets_powerbi[total_valide] = TRUE())
Nb Tickets = DISTINCTCOUNT(tickets_powerbi[ticket_id])
Ticket Moyen = DIVIDE([Total Dépenses], CALCULATE([Nb Tickets], tickets_powerbi[total_valide] = TRUE()))
% Dates Valides = DIVIDE(CALCULATE([Nb Tickets], tickets_powerbi[date_valide] = TRUE()), [Nb Tickets])
% Totaux Fiables = DIVIDE(CALCULATE([Nb Tickets], tickets_powerbi[total_valide] = TRUE()), [Nb Tickets])
Dépenses Mois Préc. = CALCULATE([Total Dépenses], DATEADD(tickets_powerbi[date], -1, MONTH))"""


def page_powerbi():
    st.subheader("🔌 Power BI : export des données et tableau de bord")
    avec_base = st.toggle("Inclure la base de test (reports/resultats_llm_test_v2_P.json)", value=True)
    df = table_powerbi(tous_les_tickets(avec_base))
    if df.empty:
        st.info("Aucune donnée à exporter.")
        return
    a, b, c = st.columns(3)
    a.metric("Lignes exportées", len(df))
    b.metric("Dates valides", f"{df['date_valide'].mean():.0%}")
    c.metric("Totaux fiables", f"{df['total_valide'].mean():.0%}")
    st.dataframe(df.head(50), hide_index=True)
    csv = df.to_csv(index=False).encode("utf-8-sig")
    d1, d2 = st.columns(2)
    d1.download_button("⬇️ Télécharger tickets_powerbi.csv", csv, "tickets_powerbi.csv", "text/csv")
    if d2.button("💾 Enregistrer dans exports\\tickets_powerbi.csv"):
        DOSSIER_EXPORT.mkdir(exist_ok=True)
        df.to_csv(DOSSIER_EXPORT / "tickets_powerbi.csv", index=False, encoding="utf-8-sig")
        st.success(f"Fichier écrit : {DOSSIER_EXPORT / 'tickets_powerbi.csv'}")
    st.caption("Colonnes : ticket_id, entreprise, adresse, date (AAAA-MM-JJ), annee, mois, mois_annee, total_rm (nombre), "
               "date_valide, total_valide, source.")
    with st.expander("📘 Guide Power BI Desktop (5.4) : mesures DAX et visuels"):
        st.markdown("1. **Accueil → Obtenir des données → Texte/CSV** : `exports\\tickets_powerbi.csv` (encodage UTF-8).  \n"
                    "2. **Transformer** : `date` en type *Date*, `total_rm` en *Nombre décimal*, `date_valide`/`total_valide` en *Vrai/Faux*.  \n"
                    "3. Créer les mesures ci-dessous (Nouvelle mesure).  \n"
                    "4. Visuels conseillés : 4 cartes (Total Dépenses, Nb Tickets, Ticket Moyen, % Totaux Fiables), "
                    "histogramme Top 10 entreprises, courbe `mois_annee` × Total Dépenses, segments (entreprise, annee, mois), "
                    "tableau détaillé avec `ticket_id`.  \n"
                    "5. Filtre de page : `total_valide = Vrai` pour les graphiques de montants.  \n"
                    "6. **Actualiser** après chaque nouvel export CSV (ou *Publier sur le web* pour l'intégrer ci-dessous).")
        st.code(DAX, language="text")
        st.divider()
    st.markdown("#### 📄 Rapport Power BI (Export PDF)")
    
    # LIGNE CORRIGÉE ICI
    chemin_pdf = RACINE / "exports" / "Assistant_Intelligent_Pt_BI.pdf"
    
    if chemin_pdf.exists():
        with open(chemin_pdf, "rb") as f:
            pdf_bytes = f.read()
            
        st.download_button(
            label="⬇️ Télécharger le rapport PDF complet",
            data=pdf_bytes,
            file_name="Assistant_Intelligent_Pt_BI.pdf",
            mime="application/pdf"
        )
        
        # Affichage intégré dans la page (via base64)
        base64_pdf = base64.b64encode(pdf_bytes).decode('utf-8')
        pdf_display = f'<iframe src="data:application/pdf;base64,{base64_pdf}" width="100%" height="700" type="application/pdf"></iframe>'
        st.markdown(pdf_display, unsafe_allow_html=True)
        
    else:
        st.warning("⚠️ Fichier PDF introuvable. Veuillez exporter votre rapport Power BI sous le nom 'Assistant_Intelligent_Pt_BI.pdf' et le placer dans le dossier 'exports'.")
# ============================================================ PAGE 5 : Démo & état (5.5)
QUESTIONS_TEST = ["Quel est le total dépensé chez GARDENIA ?", "Quel est le ticket le plus cher ?", "Quelle est la capitale de la France ?"]


def page_demo():
    st.subheader("🎬 Intégration finale et démonstration")
    st.markdown("#### 1. État des services")
    col = collection_chroma()
    etat = [("Ollama + " + MODELE_LLM, ollama_pret()), ("Tesseract / OpenCV", cv2 is not None and pytesseract is not None),
            ("Pipeline (preprocessing, LLM, post-traitement)", PIPELINE_OK), ("Extracteur par règles", extraire_regles is not None),
            ("ChromaDB (tickets_sroie)", col is not None), ("Base de tickets JSON", FICHIER_BASE.exists())]
    cols = st.columns(3)
    for i, (nom, ok) in enumerate(etat):
        cols[i % 3].write(("🟢 " if ok else "🔴 ") + nom)
    ram = ram_processus()
    if ram:
        st.caption(f"RAM du processus Streamlit : {ram:,.0f} Mo (modèles chargés à la demande).")
    st.markdown("#### 2. Test de bout en bout")
    st.caption("Image → pipeline → base de session → questions à l'assistant (calcul, recherche, hors périmètre).")
    exemples = sorted((DOSSIER_IMG / "test" / "img").glob("*.jpg"))[:10] if (DOSSIER_IMG / "test" / "img").exists() else []
    src = st.selectbox("Image de test", exemples, format_func=lambda p: p.name) if exemples else None
    if not exemples:
        st.info(f"Aucune image trouvée dans {DOSSIER_IMG / 'test' / 'img'}. Utilisez la page Analyse avec une image importée.")
    if src is not None and st.button("▶️ Lancer le test de bout en bout"):
        etapes = []
        try:
            res = executer_pipeline(src.read_bytes())
            ajouter_session(src.stem, res["final"])
            etapes.append(("Pipeline image → JSON", True, f"{sum(res['temps'].values()):.1f} s · {res['final'].get('company')} · {res['final'].get('total')}"))
        except Exception as e:
            etapes.append(("Pipeline image → JSON", False, f"{type(e).__name__}: {e}"))
        for q in QUESTIONS_TEST:
            t0 = time.perf_counter()
            try:
                r = repondre_question(q)
                etapes.append((q, True, (r.get("route") if not r["vide"] else "refus/hors périmètre") + f" · {time.perf_counter() - t0:.1f} s"))
            except Exception as e:
                etapes.append((q, False, f"{type(e).__name__}: {e}"))
        for nom, ok, det in etapes:
            st.write(("✅ " if ok else "❌ ") + f"**{nom}** : {det}")
    st.markdown("#### 3. Synthèse des performances du projet")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("OCR (CER test, reduire_2500)", "0,263", help="Partie 2.4 : 100 images de test")
    m2.metric("4 champs : règles / LLM", "54 / 58", help="Sur 247 images de test, plafond OCR : 120")
    m3.metric("Vitesse règles / LLM", "0,27 ms / 9,4 s", help="Médiane par ticket (partie 3.6)")
    m4.metric("Écart règles↔LLM", "+1,6 pt", help="IC 95 % [-3,6 ; +6,9] : non démontré")
    st.caption("Chiffres issus des bilans 2.4 et 3.6 ; à compléter avec les résultats de 4.5 (Q3) pour votre rapport.")
    st.markdown("#### 4. Scénario de démonstration (5 minutes)")
    st.markdown("1. **Analyse** : importer un ticket, montrer les temps par étape et la comparaison LLM / règles / vérité terrain.  \n"
                "2. **Assistant** : « total dépensé chez GARDENIA » (calcul exact sur tableau), puis « ticket le plus cher ».  \n"
                "3. **Assistant** : une question sur le ticket qu'on vient d'ajouter (« dernier ticket »).  \n"
                "4. **Assistant** : « capitale de la France » → refus propre (pas d'hallucination).  \n"
                "5. **Tableau de bord** : KPI, top 10, courbe mensuelle, qualité des données.  \n"
                "6. **Power BI** : exporter le CSV, ouvrir le rapport Power BI, montrer l'actualisation.")


# ============================================================ navigation
PAGES = {"📸 Analyse": page_analyse, "💬 Assistant": page_assistant, "📊 Tableau de bord": page_dashboard,
         "🔌 Power BI": page_powerbi, "🎬 Démo & état": page_demo}
with st.sidebar:
    st.markdown("<h1 style='text-align:center;margin-bottom:0'>⚡</h1><h3 style='text-align:center'>AI Ticket Analyzer</h3>", unsafe_allow_html=True)
    page = st.radio("Navigation", list(PAGES), label_visibility="collapsed")
    st.divider()
    st.markdown("#### ⚙️ Réglages de l'assistant")
    st.selectbox("Modèle d'embedding", EMBEDDINGS, key="embedding",
                 help="Le multilingue comprend mieux le français (index en mémoire, ChromaDB seulement pour all-MiniLM).")
    st.slider("Passages utilisés (k)", 1, 8, key="k")
    st.slider("Seuil de pertinence", 0.0, 0.8, step=0.05, key="seuil")
    st.divider()
    st.markdown("#### 🛰️ État des services")
    st.write(("🟢" if ollama_pret() else "🔴") + f" Ollama ({MODELE_LLM})")
    _col = collection_chroma()
    st.write(("🟢" if _col is not None else "🟠") + " ChromaDB (tickets_sroie)" + (f" · {_col.count()} docs" if _col is not None else ""))
    st.write(("🟢" if PIPELINE_OK else "🔴") + " Pipeline OCR → LLM")
    st.write("🟢 Routage hybride (intégré)")
    if ERREURS:
        with st.expander("Détails des erreurs d'import"):
            for e in ERREURS:
                st.caption(e)
    st.caption(f"Tickets de la session : {len(st.session_state.tickets)}")
    c1, c2 = st.columns(2)
    if c1.button("🧹 Libérer RAM", help="Décharge qwen2.5 d'Ollama (rechargé à la prochaine requête)"):
        st.toast("Modèle déchargé." if decharger_llm() else "Déchargement impossible.", icon="🧹")
    if c2.button("🗑️ Reset"):
        for cle in ("tickets", "messages", "analyse", "fichier"):
            st.session_state[cle] = [] if cle in ("tickets", "messages") else None
        st.rerun()
    st.caption("Mehdi RIZQY · Master SIDI · FST Errachidia")

st.markdown('<div class="hero"><h1>⚡ Assistant intelligent de tickets</h1>'
            '<p>OCR → LLM local → RAG hybride → Power BI · posez vos questions en langage naturel</p></div>', unsafe_allow_html=True)
PAGES[page]()
"""Prompt v2 du LLM : derive du prompt v1 (src/extracteur_llm.py) en remplacant 3 lignes. Voir reports/protocole_3-5b.md."""
REMPLACEMENTS = [
    ('- "company" : Le nom du magasin ou de l\'entreprise.',
     '- "company" : Le nom du magasin ou de l\'entreprise, avec sa forme juridique si elle est imprimee '
     '(SDN BHD, BHD, S/B...). Sans le numero d\'enregistrement entre parentheses.'),
    ('- "address" : L\'adresse du magasin.',
     '- "address" : L\'adresse complete du magasin, en commencant par le numero (NO, LOT, UNIT...). '
     'Sans telephone, fax, numero de TVA ni numero d\'enregistrement. Ce n\'est jamais une date ni une heure.'),
    ('- "total" : Le montant total pay\u00e9 (juste le nombre, sans devise).',
     '- "total" : Le montant total a payer pour les achats (ligne TOTAL, GRAND TOTAL ou TOTAL INCL GST), '
     'ecrit avec ses decimales, par exemple 8.70. Ce n\'est PAS l\'argent donne (CASH, PAYMENT, PAID) '
     'ni la monnaie rendue (CHANGE).'),
]


def construire(prompt_v1):
    p = prompt_v1
    for ancien, nouveau in REMPLACEMENTS:
        assert p.count(ancien) == 1, f"ligne du prompt v1 introuvable : {ancien[:40]!r}"
        p = p.replace(ancien, nouveau)
    return p

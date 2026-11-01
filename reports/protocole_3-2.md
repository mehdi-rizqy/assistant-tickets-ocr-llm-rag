# Protocole 3.2 : extracteur par regles (fixe avant la mesure)

## Donnees
- 100 images de developpement (data/dev_list.txt, split train), texte OCR : data/processed/ocr_reduire_2500
- Jeu de test (247 images) : NON utilise en 3.2

## Regles v1 (src/extracteur_regles.py, ecrites sans regarder les erreurs de la v1)
- company : premiere ligne des 6 premieres contenant un suffixe de societe (SDN BHD, BHD, ENTERPRISE, TRADING, RESTAURANT, STORE, MART, CO., COMPANY, CAFE, BAKERY, HOLDINGS, PLT...), sinon premiere ligne avec 3 lettres ou plus. Numero d'enregistrement entre parentheses retire.
- address : lignes suivant la societe, jusqu'a une ligne de Tel/Fax/GST/Reg/Invoice/Receipt/Cash/Date ou une date, maximum 4 lignes, jointes par un espace.
- date : candidats = motifs jj/mm/aa(aa), aa(aa)/mm/jj et jj MOIS aa(aa) valides pour parse_date, annee entre 2000 et 2030. Priorite aux lignes contenant "DATE", sinon premier candidat du texte.
- total : trois niveaux de mots-cles (GRAND TOTAL / PAYABLE / AMOUNT DUE ; TOTAL INCL / SALES / AMT ; TOTAL), lignes SUB-TOTAL, QTY, ITEM, EXCL, CASH, CHANGE exclues. Premier montant de la premiere ligne du niveau le plus haut, ligne suivante si aucun montant. Sinon plus grand montant du texte.

## Mesure (src/mesure_regles.py)
- Principal : total exact ; date exacte ; similarite >= 0,90 pour company et address (regle de 3.1, inchangee)
- Secondaires, informatifs : exactitude conditionnelle au plafond ; baseline triviale du total (plus grand montant)
- Erreurs separees : valeur absente de l'OCR / regle ne renvoie rien / mauvaise valeur

## Discipline
- Resultat v1 enregistre AVANT toute modification (reports/extraction_regles_v1_dev.csv)
- Chaque changement v2 : raison, champ touche, effet mesure, dans reports/notes_extraction.md
- Regles ecrites en regardant ces 100 images : chiffres OPTIMISTES. Seules les 247 images de test (3.6) corrigeront.
- Interdit : modifier le critere d'evaluation ou le pipeline OCR (reduire_2500) apres avoir vu les resultats

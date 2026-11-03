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

## Changements v2 (decides apres avoir vu les erreurs de la v1 sur ces 100 images : chiffres OPTIMISTES)
Source des erreurs : reports/diag_regles_v1.txt. v1 = tag git v1-regles (mesure corrigee : similarite >= 0,90 pour company et address).
v1 : company 63/100, date 72/100, address 44/99, total 64/100, 4 champs 20/100 (baseline total 42/100).

### Corrections de bugs
1. company : frontieres de mots sur MART et STORE (JIMART@SP3 masquait OGN GROUP SDN BHD)
2. company : lignes d'enregistrement ou de titre jamais prises pour un nom (CO.REG, Company No, GST, TAX INVOICE)
3. company : parenthese parasite apres BHD supprimee (X51005719896)
4. total : montant strictement positif exige (Round Adj 0.00, GST@ 0.00%)
5. total : "ligne suivante" seulement apres toutes les lignes avec montant (en-tete "Prix Total", X51006008197)
6. total : EXEL exclu, "inci." accepte pour inclusive (X51006350763)
7. address : lignes d'enregistrement sautees, date "05 Mar 2018" et heure comme arret

### Regles plus generales
8. total : priorite a AFTER ADJ / ROUNDED / FINAL TOTAL et aux lignes ROUNDING avec montant >= 1 (X51005447860, X51008164524, X51007339095, X51006620189)
9. total : sans mot-cle, sous-total puis plus grand montant hors lignes de paiement (X51005719899, X51008145450, X51005442338)
10. company : ligne de forme juridique seule precedee de la ligne du nom (POPULAR BOOK, LIAN CHI PU TIAN)
11. company : termes SYARIKAT, PERNIAGAAN, SB
12. address : debut a la premiere ligne ressemblant a une adresse, sinon debut actuel (DOMINO'S PIZZA PERMAS JAYA)
13. address : arret aussi sur TOTAL et QTY

### Ecartes
- 2 erreurs de date (deux lectures differentes sur le meme ticket) ; chiffres mal lus sur la ligne de total ; X51006414674 (Grand Total 3.90) ; regle PIZZA (trop collee a un ticket)

### Decision, fixee avant de coder
Par champ : changements gardes si corrigees > cassees par rapport a la v1 (comparaison ticket par ticket, 100 images). Sinon retires pour ce champ.

## v2b (une seule iteration supplementaire, limitee aux regressions de la v2 ; causes lues dans reports/diag_regles_v2.txt)
v2 : company 71/100, date 72/100, address 53/99, total 74/100, 4 champs 29/100 (tag v2-regles).
1. company : le ratio de lettres du repli est calcule sur le nom nettoye du numero d'enregistrement (X51006327978, X51006620189, X51006557202)
2. company : suffixes SDN BHO / BHO (OCR) et S/B (X51005757323)
3. address : une ligne TEL / FAX / date / heure arrete l'adresse meme si elle contient aussi GST (X51005719899)
4. address : une ligne d'enregistrement (GST, Reg, Company No) ARRETE l'adresse une fois commencee ; elle est sautee seulement avant (X51005447860, X51005605286, X51006414680, X51005757323)
5. address : remplace le marqueur de debut (regle 12 de la v2) par : sauter les premieres lignes qui repetent le nom de l'entreprise (partial_ratio >= 85) (X51006008197, DOMINO'S PIZZA)
Non modifie : X51006502531 (FamilyMart : \bMART\b ne peut pas satisfaire a la fois FamilyMart et JIMART@SP3). Limite.
Decision, fixee avant de coder : par champ, v2b gardee si corrigees > cassees par rapport a la v2 (ticket par ticket). date et total ne doivent pas bouger. Pas d'autre iteration : la valeur reelle sera mesuree en 3.6.

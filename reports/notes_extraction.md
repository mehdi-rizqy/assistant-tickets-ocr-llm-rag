# Notes sur l'extraction (partie 3.1)

## Plafond de l'OCR (100 images de developpement, texte : reduire_2500)
- company : 59 exact, 81 approx (similarite partielle >= 0,90)
- date : 73
- address : 45 exact, 86 approx
- total : 77
- 4 champs presents (approx) dans le meme document : 54 / 100
- montants candidats par document : moyenne 8,9 ; dates candidates : moyenne 1,0

## Regle d'evaluation fixee avant de voir un extracteur (1er novembre 2026)
- date, total : correspondance exacte apres normalisation
- company, address : correct si similarite >= 0,90 entre textes normalises ;
  la correspondance exacte est aussi rapportee
- document "tout correct" : les 4 champs corrects selon ces criteres
- seuil 0,90 : choix arbitraire fixe a l'avance ; sensibilite (0,85 et 0,95) a rapporter

## Mise a jour (apres correctifs, 100 images de developpement, texte : reduire_2500) [REMPLACE par la section "Bilan 3.1" ci-dessous]
- company : 59 exact, 81 approx ; date : 73 ; address : 45 exact, 86 approx (sur 99 images evaluables) ; total : 82
- 4 champs presents (approx) : 59 / 100 ; montants candidats par document : 9,3
- 1 adresse de reference vide (X51005663280) : champ non evalue
- Totaux absents (18) : 1 separateur, 4 ecarts d'arrondi (3 coherents avec l'arrondi a 5 sen), 13 perdus
- Dates absentes (27) : 2 separateurs, 25 perdues ; confusions lettre/chiffre : aucune
- La reference du total est le montant final apres arrondi ("Grand Total")

## Complement a la regle d'evaluation (ajoute avant tout extracteur)
- critere principal inchange : total exact ; date exacte ; similarite >= 0,90 pour company et address
- rapports secondaires, a titre informatif : total a 0,05 pres ; exactitude conditionnelle au plafond
  (valeurs correctes / valeurs presentes dans le texte OCR)

## Complement a la regle d'evaluation (ajoute avant tout extracteur)
- critere principal inchange : total exact ; date exacte ; similarite >= 0,90 pour company et address
- rapports secondaires, a titre informatif : total a 0,05 pres ; exactitude conditionnelle au plafond
  (valeurs correctes / valeurs presentes dans le texte OCR)


## Bilan 3.1 (100 images de developpement, texte : reduire_2500)

### Plafond de l'OCR (valeur de reference presente dans le texte lu)
- company : 59 exact, 81 approx ; date : 74 ; address : 45 exact, 86 approx (sur 99 evaluables) ; total : 82
- 4 champs presents dans le meme document (approx) : 60 / 100
- Le plafond mesure la presence de la valeur, pas la capacite d'une regle a la reperer parmi ~9 montants candidats ni a la delimiter. Pour company et address, l'ecart exact -> approx (59 -> 81, 45 -> 86) indique des valeurs abimees.
- Correctif des dates : espaces autour des separateurs acceptes (date 73 -> 74). Choix assumes, verrouilles par src/test_espaces.py : "53 60" non retrouve pour 53.60 ; "02- "04 2018" non retrouve.

### Valeurs absentes du texte OCR
- Totaux absents (18) : 1 separateurs ; 17 non retrouves en lecture stricte. La categorie "arrondi" (tolerance 0,05) n'est PAS fiable : sur X51005719896 le total est abime par l'OCR (5.80 au lieu de 35.80) et le 35.82 proche est une coincidence, sans ligne d'arrondi sur le ticket.
- Dates absentes (26) : 1 separateurs (02- "04 2018) ; 25 non retrouvees en lecture stricte. "Perdu" est une etiquette par elimination, pas une preuve. La mention "confusions lettre/chiffre : aucune" est SUPPRIMEE : il y en a (ex. 19/62/2018 pour 19/02/2018, 14/dun/2017 pour 14/Jun/2017, 25-01-146 pour 25-01-16).
- Lien avec la qualite de l'OCR (CER median, absents contre presents) : total 0,310 contre 0,132 ; date 0,208 contre 0,132. Total : 10 absents sur 18 ont un CER >= 0,30. Date : 18 absentes sur 26 ont un CER < 0,30 (ticket bien lu ailleurs).
- Examen visuel de 6 dates absentes (echantillon choisi parce que mon filtre ne trouvait rien, non representatif des 26) : la date est lisible sur l'image dans les 6 cas, au meme format que la reference. Dans le texte OCR : 4 abimees (un caractere faux, prefixe perdu, separateurs fusionnes 171012018), 2 absentes. Le contraste en recupere 2 completement (X51005447860, X51006619698) et 1 partiellement.

### Double lecture (exploratoire, borne optimiste)
- Union de toutes les variantes : 87 / 100 sur 4 champs, mais choisie avec la bonne reponse connue.
- reduire_2500 + contraste : 75 contre 60 pour reduire_2500 seul (+15). reduire_2500 + baseline : 66 (+6). Ecart propre au contraste : environ +9.
- Les ecarts de 1 a 3 entre variantes seules sont dans le bruit de mesure de 2.3. Pipeline fige : reduire_2500.

### Pistes pour 3.2 (hypotheses, non mesurees)
- La date est tantot en haut, tantot en bas du ticket ; "premiere date du texte" serait fragile.
- Un tampon peut contenir un bout de date (X51005361946).
- Valider les dates (mois <= 12, annee plausible) rejetterait 19/62/2018 et 25-01-146.
- Un jour/mois/annee colles (171012018) est recuperable par une regle tolerante.

### A confirmer
- "La reference du total est le montant final apres arrondi" : CONFIRME sur 1 cas (X51005663280 : Total 102.39, ligne 0.01, puis Total 102.40 en gros ; la valeur de reference est absente du texte OCR et aucun mot "Rounding" n'apparait). REFUTE pour X51005719896 (pas d'arrondi, total abime par l'OCR). X51006329399 et X51007846270 non verifies.
- Cause de la perte locale des dates (ligne pointillee sur X51005453729) : hypothese visuelle.


## Bilan 3.2 : extracteur par regles (100 images de developpement, texte reduire_2500)
Mesure : total et date exacts ; similarite >= 0,90 pour company et address (regle de 3.1). Rapport conditionnel : correct parmi les valeurs presentes dans l'OCR.

| version | company | date | address (/99) | total | 4 champs | note |
| v1 (tag v1-regles) | 63 | 72 | 44 | 64 | 20 | ecrite sans voir ses erreurs |
| v2 (tag v2-regles) | 71 | 72 | 53 | 74 | 29 | ecrite en voyant les erreurs de la v1 |
| v2b (tag v2b-regles) | 74 | 72 | 61 | 74 | 35 | une iteration de plus, limitee aux regressions |
Plafond (3.1) : company 81, date 74, address 86, total 82, 4 champs 60. Baseline du total (plus grand montant) : 42.
Conditionnel au plafond (v2b) : company 73/81, date 72/74, address 60/86, total 74/82.

Decision (protocole) : v2b retenue pour company (3 corrigees, 0 cassees vs v2) et address (12 corrigees, 4 cassees).
Les 4 cassees de l'adresse (X51005719896, X51005806702, X51006389893, X51006556815) viennent du remplacement du marqueur de debut d'adresse (v2) par la comparaison avec le nom de l'entreprise : echange entre deux regles.

Limites :
- v2 et v2b ont ete ecrites en regardant les erreurs de ces 100 images : chiffres OPTIMISTES. Seule l'evaluation sur les 247 images de test (3.6) donnera la valeur reelle. L'ecart v1 -> v2b (4 champs : 20 -> 35) est en partie du surapprentissage.
- Erreurs restantes identifiees mais non traitees (decision : pas d'iteration supplementaire, pour comparer en 3.5 avec le LLM un extracteur par regles non pousse a l'optimum) : adresse sur la meme ligne qu'une date et une heure (3 cas), noms d'entreprise sur plusieurs lignes ou avec prefixe, FamilyMart (JIMART@SP3 oppose), chiffres mal lus sur la ligne du total.
- Deux tickets corrects sans etre "presents" selon le plafond (X51005719883 company, X51006619697 address) : cause non determinee. Les chiffres conditionnels les excluent.
- "Correct" (ratio sur la chaine entiere) et "present" (partial_ratio dans le texte) sont deux criteres voisins, pas identiques.
- L'hypothese "la reference du total est le montant final apres arrondi" est appuyee par l'OCR sur 5 tickets (AFTER ADJ, ROUNDED, FINAL TOTAL, Rounding), verifiee a l'image sur 1 seul (X51005663280).
- Le test synthetique de la v2b ne contenait pas les 4 tickets casses : un test sur textes reconstitues ne remplace pas la mesure complete.

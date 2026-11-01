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

## Mise a jour (apres correctifs, 100 images de developpement, texte : reduire_2500)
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

## Mise a jour (apres correctifs, 100 images de developpement, texte : reduire_2500)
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

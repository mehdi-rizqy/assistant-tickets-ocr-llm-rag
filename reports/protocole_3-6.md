# Protocole 3.6 : evaluation finale sur le jeu de test

## Statut (a lire en premier)
- Les predictions (regles v2b, LLM v2 + P) ont ete produites AVANT ce protocole, sans protocole ecrit.
- Un premier calcul a ete fait avec un script non conforme a 3.1 (src/evaluer_test_final_3_6.py : dates mal normalisees, autre similarite) : regles 71.76 / 68.01 / 52.16 / 63.98 / 21.04 et LLM 68.30 / 55.33 / 57.35 / 66.86 / 21.33 (company / date / address / total / 4 champs, en %, sur 347 images). Il n'est pas la reference.
- La regle de decision ci-dessous est ecrite apres ce premier regard, mais avant le calcul au critere de 3.1 : elle n'est pas aveugle.

## Systemes figes
Regles v2b (tag v2b-regles) ; LLM v2 + post-traitement P (tag v2-llm) ; OCR reduire_2500. Aucun extracteur, prompt, post-traitement ou seuil n'est modifie apres cette ecriture.

## Donnees
- Principal : 247 images de test non utilisees (data/test247_list.txt = test_list_complete.txt moins les 100 images de 2.4).
- Secondaire : les 347 images (les 100 images de 2.4 ont servi a choisir le pretraitement OCR, pas l'extraction).

## Mesure
Critere de 3.1 (src/evaluer_comparaison.py, valide sur le developpement) : date et total exacts ; similarite >= 0,90 pour company et address ; champ sans reference exclu. Rapports : exactitude par champ, plafond de l'OCR, exactitude conditionnelle, 4 champs, erreurs separees, baseline du total, durees.

## Regle de decision Q2 (par champ et pour les 4 champs, 5 comparaisons)
Ecart apparie LLM - regles en points, IC a 95 % par bootstrap (2000 reechantillonnages, graine 42), test du signe exact. IC > 0 : LLM meilleur ; IC < 0 : regles meilleures ; sinon "difference non demontree". Avec 5 comparaisons, environ une est attendue "significative" par hasard.

## Limites
Regles reglees sur le developpement, LLM reglees sur un jeu separe (mesure sur un jeu qui avantage les regles) ; LLM bruite (3 bascules sur 100 en adresse) ; un seul passage ; petit modele ; anglais seulement ; OCR de l'ensemble des 247 images a verifier contre le pipeline fige.

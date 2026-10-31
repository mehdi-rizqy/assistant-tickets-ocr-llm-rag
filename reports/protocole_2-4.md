# Protocole de la confirmation 2.4 (fixe avant de voir les resultats sur le jeu de test)

Date : 31 octobre 2026

## Jeu de test
100 images de data/test_list.txt, tirees du dossier test de SROIE2019.
Jamais utilisees pour regler quoi que ce soit.

## Pipelines
- original : aucun pretraitement
- reduire_2500 : base
- reduire+contraste : candidat
- reduire+bords+marge : candidat

## Mesures
CER (moyenne, mediane), WER, comparaisons appariees, intervalle de confiance a 95 %
(bootstrap, 2000 tirages, graine 42), seuil de changement 0.05.

## Regle de decision
1. Base : reduire_2500 contre original.
   - CONFIRMEE si la borne haute de l'IC est negative.
   - REFUTEE si la borne basse est positive : le pipeline retenu est alors original.
   - NON CONCLUANTE sinon : on garde reduire_2500 par defaut, en le disant dans le rapport.
2. Un candidat est compare a reduire_2500 (et non a original). Il est adopte seulement si
   l'IC de (candidat - base) est entierement negatif ET si le nombre d'images ameliorees est
   superieur ou egal au nombre d'images degradees au seuil 0.05.
   Si les deux candidats passent, on retient celui au CER moyen le plus bas.
3. Sinon, le pipeline retenu est reduire_2500.

## Interdit apres avoir vu les resultats
Modifier les pipelines, les parametres ou les seuils, ou en ajouter.
Un plantage evident peut etre corrige, puis on relance a l'identique.

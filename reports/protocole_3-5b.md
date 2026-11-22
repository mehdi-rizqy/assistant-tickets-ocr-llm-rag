# Protocole 3.5b : une iteration d'amelioration du LLM (option B)

## Point de depart : LLM v1 (tag v1-llm)
qwen2.5:1.5b, prompt et parametres de src/extracteur_llm.py. Mesure sur 100 images de developpement (critere de 3.1) :
company 48/100, date 68/100, address 57/99, total 60/100, 4 champs 18/100 ; regles v2b : 74, 72, 61, 74, 35 ; regles v1 : 63, 72, 44, 64, 20.
Le prompt de la v1 a-t-il ete modifie apres le passage sur les 100 images de developpement ? REPONSE : non, d'apres Mehdi, le prompt de src/extracteur_llm.py n'a pas ete modifie apres le passage sur les 100 images de developpement (coherent avec les dates de fichiers : script 11:31, predictions 13:02).

## Jeux de donnees
- Jeu de REGLAGE : 100 images tirees des 526 images de train hors developpement (graine 42, data/reglage_list.txt). On y regarde les erreurs et on y decide les changements.
- Jeu de MESURE : les 100 images de developpement. On ne decide aucun changement d'apres leurs erreurs ; on y mesure v1 contre v2.
- Jeu de TEST (247 images non utilisees) : INTERDIT jusqu'a la partie 3.6.
- Reserve : les idees de post-traitement viennent en partie d'erreurs deja vues sur le developpement (numero d'enregistrement conserve). A noter dans les limites.

## Changements autorises
(a) post-traitement deterministe de la sortie du LLM (sans relancer le modele) ;
(b) changements du prompt (consignes) ; si des exemples sont ajoutes, ils viennent UNIQUEMENT du jeu de reglage ;
(c) parametres d'inference (temperature, num_ctx...), sauf le modele.
Interdit : changer de modele (option C ecartee), modifier le critere d'evaluation (3.1), toucher au test, ajouter un changement apres avoir vu la mesure sur le developpement.

## Mesures
src/mesure_llm.py (critere de 3.1 : total et date exacts ; similarite >= 0,90 pour company et address) : exactitude par champ, conditionnelle au plafond, 4 champs, erreurs separees, comparaison appariee aux regles.

## Regle de decision, fixee avant de coder
- Post-traitement (a) : garde, champ par champ, si corrigees > cassees par rapport a la v1 sur le developpement.
- Prompt et parametres (b, c) : la v2 est adoptee si la somme des (corrigees - cassees) sur les 4 champs est > 0 ET si le nombre de documents a 4 champs corrects ne baisse pas. Sinon on garde la v1 (avec le post-traitement retenu).
- UNE seule iteration : la version testee sur le developpement est la version finale.
- La liste detaillee des changements sera ajoutee dans ce fichier et commitee AVANT le code.

## Limites
Un petit modele (1,5 milliard de parametres) ; reglage sur 100 images seulement ; le LLM est lent (environ 12 s par ticket) ; un seul passage par jeu ; anglais seulement.



## Correction (decouverte apres le commit du protocole) : texte OCR de la mesure v1 [section de reference, remplace toute version precedente]
- Le passage LLM sur les 100 images de developpement (reports/resultats_llm_dev.json, tag v1-llm) a lu data/processed/ocr_baseline, et non ocr_reduire_2500 (pipeline fige en 2.4, utilise par les regles et le plafond). D'apres le code de src/experience_llm_batch.py et les dates de fichiers.
- Verification : avec le plafond calcule sur ocr_baseline, les valeurs "correctes au-dessus du plafond" tombent de 1/2/2/4 a 0/0/0/0 ; les plafonds deviennent 78/73/91/84 (colonne baseline du tableau de 3.1).
- 0 texte identique sur 100 entre ocr_baseline et ocr_reduire_2500 : aucune prediction reutilisable. La v1 est repassee sur les 100 images avec ocr_reduire_2500 (reports/resultats_llm_v1_dev.json). Le code de la v1 (prompt, parametres) est inchange.
- La premiere mesure (texte baseline) est conservee mais ne doit pas etre comparee aux regles : les plafonds sont plus hauts pour address (91 contre 86) et total (84 contre 82), plus bas pour company (78 contre 81) et date (73 contre 74). Le sens du biais n'est pas uniforme.
- Le seuil de 80 % de la partie 3.5 a ete choisi apres avoir vu les scores stricts : chiffres a posteriori. Reference : critere de 3.1 (0,90).
- Hypothese a verifier sur le jeu de reglage : le prompt demande "le montant total paye" ; des totaux predits semblent etre l'argent donne (CASH).

## Note d'execution (apres le passage LLM v1 sur reduire_2500)
- Le passage sur les 100 images de developpement a bloque sur X51005719883 (reponse sans fin). Le script llm_runner.py a recu un delai maximal de 180 s et num_predict = 512 (garde-fou) ; ces deux options sont des ajouts d'execution, elles ne modifient pas le prompt ni les sorties normales (60 a 150 tokens). Le ticket X51005719883 est en json_invalide (44 s, plafond atteint).
- Les 25 premieres predictions de reports/resultats_llm_v1_dev.json ont ete produites avant l'ajout de num_predict (aucune n'est en erreur) ; les 75 suivantes avec.
- Duree : environ 10 s par ticket (3 a 17 s).
- Le client Python a d'abord echoue avec "Server disconnected without sending a response" ; cause non determinee (proxy applique a localhost ou serveur Ollama bloque). NO_PROXY est desormais force pour localhost dans llm_runner.py.
- Les scripts experience_llm_test.py, experience_regles_test.py, evaluer_final_test.py et ocr_test_images.py ne sont PAS utilises pour 3.6 : ils lisent un dossier "baseline", traiteraient 347 images, et evaluer_final_test.py n'applique pas le critere de 3.1 (seuil 0,8, autre normalisation des dates). Verification : aucun dossier OCR de test ni fichier de resultats de test n'existe ; ocr_test_images.py importe reduire_2500, absent de preprocessing.py (il n'a jamais pu s'executer).

## Bruit du LLM v1 (mesure sur le developpement : deux passages identiques, texte reduire_2500)
- Resultat correct/faux qui change entre les deux passages : company 0, date 0, address 3 (tickets 2, 58 et 62, tous de vrai a faux), total 0.
- Predictions dont le texte differe, quel que soit le score : company 2, date 1, address 9, total 5. 16 tickets distincts sur 100 ont au moins un champ different.
- Hypothese "les differences viennent du redemarrage du serveur apres les 25 premiers tickets" : REFUTEE (2 des 3 basculements sont apres le 25e ticket).
- Les 3 basculements vont dans le meme sens ; avec 3 evenements, ce n'est pas inhabituel (une chance sur quatre sous hasard symetrique) : aucune conclusion sur une asymetrie.
- Le ticket X51005719883 boucle (json_invalide) aux deux passages : echec reproductible.

## Regle de decision amendee (avant tout code de la v2)
- Post-traitement deterministe (a) : applique aux predictions deja faites, donc sans bruit. Il est garde, champ par champ, si corrigees > cassees.
- Changement de prompt ou de parametres (b, c) : il faut repasser le LLM, donc le bruit s'ajoute. La v2 est adoptee seulement si la somme sur les 4 champs de (corrigees - cassees) est >= +5 (bruit mesure : 3 basculements sur 400 evaluations champ par ticket), ET si le nombre de documents a 4 champs corrects ne baisse pas. Cette marge remplace "somme > 0".
- Une seule iteration : la version testee sur le developpement est la version finale.

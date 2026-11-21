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



# Protocole 3.3 : choix d'un modele Ollama (fixe avant la mesure)

## Objectif
Eliminer les modeles inutilisables sur la machine (7,8 Go de RAM, pas de GPU) et en garder 1 ou 2 pour 3.4.
Cette partie mesure vitesse, memoire et fiabilite du format JSON. Elle ne mesure PAS la precision d'extraction (3.4 et 3.5).

## Candidats (tags a verifier sur ollama.com/library)
qwen3.5:2b, qwen3.5:4b, gemma4:e2b, gemma4:e4b, llama3.2:3b ; optionnel : phi4-mini

## Echantillon et conditions
- 10 textes OCR de developpement (1 ticket sur 10 de data/dev_list.txt, texte reduire_2500), memes textes et meme prompt pour tous les modeles
- Le prompt de src/bench_ollama.py sert a mesurer la vitesse : ce n'est PAS le prompt final de 3.4
- temperature 0, num_ctx 4096, num_predict 256, format = schema JSON (4 champs), think false
- Applications lourdes fermees ; RAM libre notee avant la mesure
- Le premier appel de chaque modele inclut le chargement : il est exclu de la mediane

## Mesures
Chargement (1er appel), duree par ticket (mediane, max), tokens/s en generation et en lecture du prompt, memoire occupee (/api/ps), JSON valide (n sur 10), erreurs.

## Regle de decision, fixee avant la mesure
- Elimine si : erreur de chargement ou de memoire, plus d'1 appel en erreur sur 10, plus d'1 JSON invalide sur 10, ou duree mediane par ticket > 30 s
  (350 tickets environ a traiter : 30 s = 3 h par passage complet)
- Parmi les restants : retenir (a) le plus rapide et (b) le plus gros en memoire. Un seul restant : il est retenu.
- La precision de ces 1 ou 2 modeles est comparee en 3.4 sur les 100 images de developpement, avec un prompt fixe avant la mesure.
- Aucun restant : repli sur un modele plus petit (qwen3.5:0.8b) ou sur une API gratuite (prevue au cadrage).

## Limites
10 tickets ; vitesse dependante de la charge de la machine ; aucune mesure de precision ici ; les 100 images de developpement ont deja servi aux regles.

# Notes sur l'experience 2.3

## Bruit de mesure (meme image, chargement Pillow puis OpenCV)
- Ecart moyen |baseline - original| : 0.0254 (100 images)
- Images avec un ecart > 0.01 : 46 ; > 0.03 : 26 ; > 0.05 : 13 ; ecart maximal : 0.221
- CER moyen : 0.227 (Pillow) contre 0.231 (OpenCV) : ecarts qui se compensent en moyenne
- Cause supposee (non verifiee) : differences de decodage du JPEG
- Consequence : seuil "inchange" de 0.01 trop fin ; classement par tranche d'apres une seule lecture biaise (regression vers la moyenne)

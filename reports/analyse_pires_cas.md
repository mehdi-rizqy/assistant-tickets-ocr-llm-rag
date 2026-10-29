# Analyse des pires cas OCR (baseline, sans pretraitement)

| Image | CER | Observation |
|---|---|---|
| X51006619696 | 0.99 | Ticket droit, lisible a l'oeil, texte gris clair, bandes noires en haut et en bas. Les 4 modes de segmentation echouent (0 a 5 mots) : segmentation exclue. Hypothese : contraste faible, binarisation perturbee par les bandes noires. |
| X51006387812 | 0.93 | Ticket etroit, police en pointilles fine, points noirs, tampon et annotations manuscrites. Le mode psm 4 lit nettement mieux que le mode par defaut (79 mots contre 15) : la segmentation par defaut est en cause. |
| X51006392122 | 0.91 | Deux gros points noirs, bord dechire, fragments d'un autre ticket, tampon POSTED sur le texte. Seule la ligne la plus sombre est lue : texte gris perdu. |
| X51007846270 | 0.99 (WER 1.86) | Image A4 a 600 dpi (4961x7016), petit ticket au centre, bruit sur le fond. Le texte utile est lu (nom du magasin correct) mais 309 mots sont produits : insertions de bruit. Ne pas agrandir. |

Conclusion : causes differentes. Pretraitements a comparer : recadrage (bords noirs, fond), contraste, binarisation, suppression du bruit, reduction des images trop grandes. Le mode de segmentation de Tesseract est un autre levier a comparer.
Limite : annotations manuscrites et tampons non supprimables par pretraitement.

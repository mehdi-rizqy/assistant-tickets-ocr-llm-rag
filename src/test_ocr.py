import pytesseract
from PIL import Image

# Si la commande tesseract n'est pas trouvée, décommente la ligne suivante :
# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

chemin_image = "data/raw/test.jpg"   # adapte ce chemin

image = Image.open(chemin_image)
texte = pytesseract.image_to_string(image, lang="eng")

print("----- TEXTE EXTRAIT -----")
print(texte)
print("----- FIN -----")
import ollama
import time
import psutil
import os

# Le modèle que vous venez de télécharger
MODELE_CHOISI = "qwen2.5:1.5b"

texte_ocr_test = """
SIME DARBY AUTO
LOT 12, JALAN INDUSTRI
TEL: 03-5544 1122
DATE: 15/06/2019 14:32
CASHIER: ALI
1. ENGINE OIL 5W-30    45.00
2. OIL FILTER          25.00
TOTAL RM:              70.00
CASH                   100.00
CHANGE                  30.00
THANK YOU FOR YOUR VISIT
"""

def mesurer_vitesse_et_ram(modele, texte):
    print(f"--- Test du modèle : {modele} ---")
    
    prompt = f"Extrait la date et le montant total de ce texte :\n{texte}"
    
    # Mesure de la RAM avant
    ram_avant = psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024) 
    
    start_time = time.time()
    
    try:
        response = ollama.generate(
            model=modele,
            prompt=prompt,
            options={
                "num_ctx": 2048, # Limite le contexte pour économiser la RAM
                "temperature": 0.0 
            }
        )
        
        end_time = time.time()
        
        eval_count = response.get('eval_count', 0)
        eval_duration = response.get('eval_duration', 1) 
        
        temps_total = end_time - start_time
        tokens_par_seconde = (eval_count / eval_duration) * 10**9 if eval_duration > 0 else 0
        
        ram_apres = psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)
        
        print(f"\nRéponse :\n{response['response'].strip()}\n")
        print(f"Temps total : {temps_total:.2f} secondes")
        print(f"Vitesse de génération : {tokens_par_seconde:.2f} tokens/seconde")
        print(f"Tokens générés : {eval_count}")
        print(f"RAM utilisée par le script : {ram_apres - ram_avant:.2f} Mo\n")
        
    except Exception as e:
        print(f"Erreur : {e}")

if __name__ == "__main__":
    mesurer_vitesse_et_ram(MODELE_CHOISI, texte_ocr_test)
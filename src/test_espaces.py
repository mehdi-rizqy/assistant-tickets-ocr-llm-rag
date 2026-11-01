from extraction_eval import present_dans_ocr

def verifier(nom, cond):
    print(("[OK] " if cond else "[ECHEC] ") + nom)

verifier("date : '26- 03-18' retrouvee", present_dans_ocr("date", "26-03-18", "DATE 26- 03-18")[0])
verifier("total : '53. 60' retrouve", present_dans_ocr("total", "53.60", "TOTAL 53. 60")[0])
verifier("total : '53 60' NON retrouve (choix assume)", not present_dans_ocr("total", "53.60", "TOTAL 53 60")[0])
verifier("date : '02- “04 2018' NON retrouvee (limite connue)",
         not present_dans_ocr("date", "02-04-2018", "DATE 02- “04 2018")[0])

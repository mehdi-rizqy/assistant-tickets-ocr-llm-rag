import random
from pathlib import Path

RACINE = Path("data/raw/sroie/SROIE2019")
N = 100
random.seed(42)  # graine fixe : on obtient toujours les mêmes images


def noms_complets(split):
    """Retourne les identifiants qui ont image + transcription + champs."""
    imgs = {p.stem for p in (RACINE / split / "img").glob("*.jpg")}
    boxes = {p.stem for p in (RACINE / split / "box").glob("*.txt")}
    ents = {p.stem for p in (RACINE / split / "entities").glob("*.txt")}
    return sorted(imgs & boxes & ents)


dev = random.sample(noms_complets("train"), N)
test = random.sample(noms_complets("test"), N)

Path("data/dev_list.txt").write_text("\n".join(sorted(dev)), encoding="utf-8")
Path("data/test_list.txt").write_text("\n".join(sorted(test)), encoding="utf-8")

print(f"Dev  : {len(dev)} images (tirées dans train)")
print(f"Test : {len(test)} images (tirées dans test)")

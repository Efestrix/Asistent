# Směrovač pro režim Auto: podle textu dotazu vybere vhodný model.
import re

MODEL_KOD = "qwen2.5-coder:3b"   # model specializovaný na programování
MODEL_OBECNY = "gemma3:4b"       # model na všechno ostatní (qwen3 dlouho přemýšlí)

# Začátky slov, podle kterých poznáme dotaz na programování.
# \w* za slovem znamená „a cokoliv dál“, takže "kód" najde i "kódu", "kódování".
KLICOVA_SLOVA = [
    r"python\w*", r"kód\w*", r"kod\w*", r"funkc\w*", r"program\w*", r"skript\w*",
    r"javascript", r"java", r"html", r"css", r"sql", r"c\+\+", r"c#",
    r"bug\w*", r"error", r"debug\w*", r"proměnn\w*", r"algoritm\w*",
]

# (?<!\w) = „před slovem nesmí být písmeno“, (?!\w) = „za ním taky ne“.
# Díky tomu "java" nenajde "javor" a funguje to i pro "c++" a "c#".
VZOR = re.compile(r"(?<!\w)(" + "|".join(KLICOVA_SLOVA) + r")(?!\w)", re.IGNORECASE)


def vyber_model(text):
    """Vrátí název modelu, který se pro tenhle dotaz hodí nejvíc."""
    if "```" in text:            # blok kódu = skoro jistě dotaz na kód
        return MODEL_KOD
    if VZOR.search(text):        # našli jsme některé klíčové slovo
        return MODEL_KOD
    return MODEL_OBECNY

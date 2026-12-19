# Režim Rada: otázku dostane víc modelů, každý odpoví a nakonec jeden odpovědi shrne.
from app.ollama_klient import OllamaChyba, posli_chat
from app.osobnosti import pridej_instrukce

MODEL_SHRNUTI = "gemma3:4b"  # shrnuje rychlá gemma3 (qwen3 by přemýšlel minuty)

ZADANI_SHRNUTI = """Několik AI asistentů odpovědělo na stejnou otázku.
Porovnej jejich odpovědi, vyber z nich to správné a nejužitečnější a napiš jednu nejlepší odpověď.
Když si odpovědi odporují, řekni, která je podle tebe správně a proč.
Odpovídej česky a nezmiňuj, že jsi dostal víc odpovědí.

OTÁZKA:
{otazka}

{odpovedi}"""


def porad_se(zpravy, modely, posli=posli_chat, osobnosti=None):
    """Zeptá se postupně všech modelů a odpovědi nechá shrnout.

    Vrací slovník:
      "odpovedi" – model → jeho odpověď
      "chyby"    – model → co se pokazilo (může být i "shrnutí")
      "shrnuti"  – výsledná odpověď, nebo None když se shrnutí nepovedlo
    """
    osobnosti = osobnosti or {}
    odpovedi = {}
    chyby = {}

    # Modely se ptáme jeden po druhém: na 8 GB grafiku se dva najednou nevejdou.
    for model in modely:
        try:
            odpovedi[model] = posli(model, pridej_instrukce(zpravy, model, osobnosti))
        except OllamaChyba as chyba:
            chyby[model] = str(chyba)  # jeden pokažený model Radu nezastaví

    if not odpovedi:
        raise OllamaChyba("Žádný model neodpověděl. " + " ".join(chyby.values()))

    if len(odpovedi) == 1:  # s jedinou odpovědí není co porovnávat
        return {"odpovedi": odpovedi, "chyby": chyby, "shrnuti": next(iter(odpovedi.values()))}

    otazka = zpravy[-1]["content"]
    texty = "\n\n".join(f"ODPOVĚĎ {i}:\n{text}" for i, text in enumerate(odpovedi.values(), start=1))
    zadani = ZADANI_SHRNUTI.format(otazka=otazka, odpovedi=texty)

    try:
        shrnuti = posli(MODEL_SHRNUTI, [{"role": "user", "content": zadani}])
    except OllamaChyba as chyba:
        shrnuti = None
        chyby["shrnutí"] = str(chyba)

    return {"odpovedi": odpovedi, "chyby": chyby, "shrnuti": shrnuti}

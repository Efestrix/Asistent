# Klient pro Ollamu: posílá zprávy modelům a vrací jejich odpovědi.
# Ollama běží na tvém počítači a poslouchá na adrese http://localhost:11434
import httpx

OLLAMA_ADRESA = "http://localhost:11434"


class OllamaChyba(Exception):
    """Naše vlastní chyba se srozumitelnou českou zprávou."""


def _vytvor_http():
    # timeout=300: malé modely na GTX 1070 občas přemýšlí dlouho (hlavně qwen3)
    return httpx.Client(base_url=OLLAMA_ADRESA, timeout=300)


def posli_chat(model, zpravy, http=None):
    """Pošle konverzaci modelu a vrátí jeho odpověď jako text.

    model  – název modelu, např. "qwen3:4b"
    zpravy – seznam slovníků, např. [{"role": "user", "content": "Ahoj"}]
    http   – volitelně vlastní klient (používají testy)
    """
    http = http or _vytvor_http()
    telo = {"model": model, "messages": zpravy, "stream": False}

    try:
        odpoved = http.post("/api/chat", json=telo)
    except httpx.ConnectError:
        raise OllamaChyba("Ollama neběží. Spusť ji (ikona v liště nebo příkaz 'ollama serve').")
    except httpx.TimeoutException:
        raise OllamaChyba(f"Model {model} odpovídal moc dlouho.")

    if odpoved.status_code == 404:
        raise OllamaChyba(f"Model {model} není nainstalovaný. Stáhni ho: ollama pull {model}")
    if odpoved.status_code != 200:
        raise OllamaChyba(f"Ollama vrátila chybu {odpoved.status_code}: {odpoved.text}")

    return odpoved.json()["message"]["content"]


def seznam_modelu(http=None):
    """Vrátí názvy všech stažených modelů, např. ["qwen3:4b", "gemma3:4b"]."""
    http = http or _vytvor_http()
    try:
        odpoved = http.get("/api/tags")
    except httpx.ConnectError:
        raise OllamaChyba("Ollama neběží. Spusť ji (ikona v liště nebo příkaz 'ollama serve').")
    return [m["name"] for m in odpoved.json()["models"]]

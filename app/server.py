# Webový server: přijímá zprávy z prohlížeče, pošle je Ollamě a vrátí odpověď.
# Spuštění: start.bat (nebo .venv\Scripts\python -m uvicorn app.server:app --port 8000)
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.ollama_klient import OllamaChyba, posli_chat, seznam_modelu
from app.smerovac import vyber_model

# Složka s webovou stránkou. Počítáme ji od tohoto souboru,
# takže funguje, i když se změní písmeno disku.
SLOZKA_WEB = Path(__file__).parent.parent / "web"

app = FastAPI(title="Lokální AI asistent")


class Zprava(BaseModel):
    """Jedna zpráva v konverzaci: kdo ji napsal (role) a co (content)."""
    role: str
    content: str


class ChatPozadavek(BaseModel):
    """Co nám posílá prohlížeč."""
    model: str
    zpravy: list[Zprava]


@app.post("/api/chat")
def chat(pozadavek: ChatPozadavek):
    if not pozadavek.zpravy or not pozadavek.zpravy[-1].content.strip():
        raise HTTPException(status_code=400, detail="Zpráva je prázdná.")

    posledni_text = pozadavek.zpravy[-1].content
    model = vyber_model(posledni_text) if pozadavek.model == "auto" else pozadavek.model
    zpravy = [z.model_dump() for z in pozadavek.zpravy]  # z objektů uděláme obyčejné slovníky

    try:
        odpoved = posli_chat(model, zpravy)
    except OllamaChyba as chyba:
        raise HTTPException(status_code=503, detail=str(chyba))

    return {"model": model, "odpoved": odpoved}


@app.get("/api/modely")
def modely():
    try:
        return seznam_modelu()
    except OllamaChyba as chyba:
        raise HTTPException(status_code=503, detail=str(chyba))


# Všechno ostatní (/, /style.css, /app.js) jsou soubory ze složky web/.
# Musí být až na konci, jinak by „spolkla“ i adresy /api/...
app.mount("/", StaticFiles(directory=SLOZKA_WEB, html=True), name="web")

# Webový server: přijímá zprávy z prohlížeče, pošle je Ollamě a vrátí odpověď.
# Spuštění: start.bat (nebo .venv\Scripts\python -m uvicorn app.server:app --port 8000)
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app import historie
from app.osobnosti import nacti_osobnosti, pridej_instrukce, uloz_osobnosti
from app.rada import porad_se
from app.ollama_klient import OllamaChyba, posli_chat, seznam_modelu
from app.smerovac import vyber_model
from app.web_hledani import HledaniChyba, hledej, pridej_zdroje

# Složky počítáme od tohoto souboru, takže fungují, i když se změní písmeno disku.
SLOZKA_PROJEKTU = Path(__file__).parent.parent
SLOZKA_WEB = SLOZKA_PROJEKTU / "web"
SLOZKA_DATA = SLOZKA_PROJEKTU / "data"            # tady leží osobnosti.json
SLOZKA_KONVERZACE = SLOZKA_DATA / "konverzace"
DELKA_NAZVU = 40
MODELY_RADY = ["gemma3:4b", "qwen3:4b", "qwen2.5-coder:3b"]  # kdo zasedá v Radě

app = FastAPI(title="Lokální AI asistent")


class Zprava(BaseModel):
    """Jedna zpráva v konverzaci: kdo ji napsal (role) a co (content)."""
    role: str
    content: str
    model: str | None = None         # který model odpověděl (jen pro historii, Ollamě ho neposíláme)
    zdroje: list[dict] | None = None  # odkazy z hledání na webu (jen pro historii)


class ChatPozadavek(BaseModel):
    """Co nám posílá prohlížeč."""
    model: str
    zpravy: list[Zprava]
    web: bool = False  # zapnutý přepínač Web = nejdřív hledat na internetu


class RadaPozadavek(BaseModel):
    zpravy: list[Zprava]
    web: bool = False


def _priprav_zpravy(pozadavek):
    """Společný začátek chatu i Rady: kontrola, převod na slovníky a případně hledání na webu.

    Vrací dvojici (zpravy, zdroje) – zdroje jsou None, když se nehledalo.
    """
    if not pozadavek.zpravy or not pozadavek.zpravy[-1].content.strip():
        raise HTTPException(status_code=400, detail="Zpráva je prázdná.")

    # z objektů uděláme obyčejné slovníky – Ollama dostane jen roli a text
    zpravy = [z.model_dump(include={"role", "content"}) for z in pozadavek.zpravy]
    if not pozadavek.web:
        return zpravy, None

    try:
        zdroje = hledej(pozadavek.zpravy[-1].content)
    except HledaniChyba as chyba:
        raise HTTPException(status_code=503, detail=str(chyba))
    return pridej_zdroje(zpravy, zdroje), zdroje


@app.post("/api/chat")
def chat(pozadavek: ChatPozadavek):
    zpravy, zdroje = _priprav_zpravy(pozadavek)

    posledni_text = pozadavek.zpravy[-1].content  # model vybíráme podle otázky, ne podle výsledků hledání
    model = vyber_model(posledni_text) if pozadavek.model == "auto" else pozadavek.model
    zpravy = pridej_instrukce(zpravy, model, nacti_osobnosti(SLOZKA_DATA))

    try:
        odpoved = posli_chat(model, zpravy)
    except OllamaChyba as chyba:
        raise HTTPException(status_code=503, detail=str(chyba))

    vysledek = {"model": model, "odpoved": odpoved}
    if zdroje is not None:
        vysledek["zdroje"] = zdroje
    return vysledek


@app.post("/api/rada")
def rada(pozadavek: RadaPozadavek):
    zpravy, zdroje = _priprav_zpravy(pozadavek)
    try:
        vysledek = porad_se(zpravy, MODELY_RADY, posli=posli_chat, osobnosti=nacti_osobnosti(SLOZKA_DATA))
    except OllamaChyba as chyba:
        raise HTTPException(status_code=503, detail=str(chyba))

    if zdroje is not None:
        vysledek["zdroje"] = zdroje
    return vysledek


@app.get("/api/modely")
def modely():
    try:
        return seznam_modelu()
    except OllamaChyba as chyba:
        raise HTTPException(status_code=503, detail=str(chyba))


class UlozitKonverzaci(BaseModel):
    """Co prohlížeč posílá, když chce konverzaci uložit."""
    zpravy: list[Zprava]


def _vytvor_nazev(zpravy):
    """Název konverzace = začátek první zprávy od uživatele."""
    prvni = next((z.content for z in zpravy if z.role == "user"), "Nová konverzace")
    prvni = " ".join(prvni.split())  # nové řádky a vícenásobné mezery → jedna mezera
    if len(prvni) > DELKA_NAZVU:
        return prvni[:DELKA_NAZVU].rstrip() + "…"
    return prvni


@app.get("/api/konverzace")
def seznam_konverzaci():
    return historie.seznam(SLOZKA_KONVERZACE)


@app.get("/api/konverzace/{id}")
def nacti_konverzaci(id: str):
    konverzace = historie.nacti(id, SLOZKA_KONVERZACE)
    if konverzace is None:
        raise HTTPException(status_code=404, detail="Konverzace neexistuje.")
    return konverzace


@app.put("/api/konverzace/{id}")
def uloz_konverzaci(id: str, data: UlozitKonverzaci):
    konverzace = {
        "nazev": _vytvor_nazev(data.zpravy),
        "datum": datetime.now().isoformat(timespec="seconds"),
        "zpravy": [z.model_dump(exclude_none=True) for z in data.zpravy],
    }
    try:
        historie.uloz(id, konverzace, SLOZKA_KONVERZACE)
    except ValueError as chyba:
        raise HTTPException(status_code=400, detail=str(chyba))
    return {"ok": True}


@app.delete("/api/konverzace/{id}")
def smaz_konverzaci(id: str):
    try:
        historie.smaz(id, SLOZKA_KONVERZACE)
    except ValueError as chyba:
        raise HTTPException(status_code=400, detail=str(chyba))
    return {"ok": True}


@app.get("/api/osobnosti")
def osobnosti():
    return nacti_osobnosti(SLOZKA_DATA)


@app.put("/api/osobnosti")
def uloz_nove_osobnosti(data: dict[str, str]):  # slovník model → instrukce
    uloz_osobnosti(data, SLOZKA_DATA)
    return {"ok": True}


# Všechno ostatní (/, /style.css, /app.js) jsou soubory ze složky web/.
# Musí být až na konci, jinak by „spolkla“ i adresy /api/...
app.mount("/", StaticFiles(directory=SLOZKA_WEB, html=True), name="web")

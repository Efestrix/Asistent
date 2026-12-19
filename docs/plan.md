# Lokální AI asistent – plán lekcí

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Každou lekci Claude píše sám a uživateli (začátečník v Pythonu) ji česky vysvětlí řádek po řádku.

**Goal:** Webový chat s lokálními modely z Ollamy (výběr modelu, Auto, Rada, historie, osobnosti), celý na disku F:.

**Architecture:** Malý FastAPI server v Pythonu mluví s Ollamou přes HTTP (`http://localhost:11434`) a servíruje jednu statickou stránku (HTML/CSS/JS). Data (historie, osobnosti) jsou JSON soubory ve složce `data/`.

**Tech Stack:** Python 3, FastAPI, uvicorn, httpx, pytest; čisté HTML/CSS/JS.

**Spec:** `F:\AI\Asistent\docs\navrh.md`

## Global Constraints

- Vše leží v `F:\AI\Asistent`; cesty v kódu relativní ke složce projektu (písmeno disku se může změnit).
- Modely: `gemma3:4b`, `qwen3:4b`, `qwen2.5-coder:3b`.
- Auto: dotaz na kód → `qwen2.5-coder:3b`, jinak `gemma3:4b` (původně qwen3, ten ale dlouho přemýšlí). Rada shrnuje `qwen3:4b`.
- Žádné online služby. Komentáře a texty v UI česky.
- Minimum závislostí: `fastapi`, `uvicorn`, `httpx`, `pytest`.
- Testy nikdy nevolají skutečnou Ollamu (podvrhneme odpověď).

## Review Focus

- Ollama neběží → uživatel vidí srozumitelnou českou hlášku, server nespadne (test v Lekci 1).
- Model není stažený → hláška „model X není nainstalovaný“ (test v Lekci 1).
- Prázdná zpráva → server ji odmítne, nic neposílá modelu (test v Lekci 3).
- Poškozený nebo chybějící JSON s historií → začne se s prázdnou historií, nic nespadne (test v Lekci 4).
- V Radě jeden model selže → ostatní odpovědi se přesto zobrazí a shrnou (test v Lekci 6).

---

### Lekce 0: Příprava projektu

**Files:** Create `requirements.txt`, `.gitignore`, `start.bat`; `git init`.

- [ ] Vytvořit `.venv` (`python -m venv .venv`) a nainstalovat `requirements.txt`. Ověřit: `.venv\Scripts\python -c "import fastapi"` bez chyby.
- [ ] `git init`, `.gitignore` obsahuje `.venv/`, `data/`, `__pycache__/`. Commit.

### Lekce 1: Klient pro Ollamu + chat v terminálu

**Files:** Create `app/ollama_klient.py`, `app/terminal_chat.py`, `tests/test_ollama_klient.py`

**Interfaces – Produces:**
- `class OllamaChyba(Exception)` – zpráva česky.
- `posli_chat(model: str, zpravy: list[dict], http: httpx.Client | None = None) -> str` – POST `/api/chat`, `stream: false`, vrací `message.content`.
- `seznam_modelu(http=None) -> list[str]` – GET `/api/tags`.

- [ ] Testy (s `httpx.MockTransport`): `test_vrati_odpoved` (vrací „Ahoj“), `test_ollama_nebezi` (ConnectError → `OllamaChyba` obsahující „Ollama neběží“), `test_chybi_model` (404 → `OllamaChyba` obsahující název modelu).
- [ ] `pytest` → FAIL; implementace; `pytest` → PASS.
- [ ] `terminal_chat.py`: smyčka input → `posli_chat("qwen3:4b", historie)`. Ručně ověřit se skutečnou Ollamou. Commit.

### Lekce 2: Auto výběr modelu

**Files:** Create `app/smerovac.py`, `tests/test_smerovac.py`

**Interfaces – Produces:** `vyber_model(text: str) -> str`

- [ ] Testy: „napiš funkci v pythonu“ → `qwen2.5-coder:3b`; text s ```` ``` ```` → coder; „jaké je hlavní město Francie“ → `qwen3:4b`.
- [ ] Implementace přes seznam klíčových slov (python, kód, funkce, chyba, javascript, html, sql, ```…). PASS. Commit.

### Lekce 3: Webový server a stránka

**Files:** Create `app/server.py`, `web/index.html`, `web/style.css`, `web/app.js`, `tests/test_server.py`; Modify `start.bat`

**Interfaces – Produces:** `POST /api/chat` tělo `{model: str, zpravy: list[dict]}` (model `"auto"` povolen) → `{model: str, odpoved: str}`; `GET /api/modely` → `list[str]`; `/` servíruje `web/`.

- [ ] Testy (`TestClient`, `posli_chat` podvržen): odpověď se vrátí; `model="auto"` volá `vyber_model`; prázdná poslední zpráva → 400; `OllamaChyba` → 503 s českou hláškou.
- [ ] Implementace, PASS. Stránka: výběr modelu, okno konverzace, pole na zprávu.
- [ ] `start.bat` spustí uvicorn a otevře `http://localhost:8000`. Ručně ověřit. Commit.

### Lekce 4: Historie konverzací

**Files:** Create `app/historie.py`, `tests/test_historie.py`; Modify `app/server.py`, `web/app.js`

**Interfaces – Produces:** `uloz(id: str, konverzace: dict, slozka: Path)`, `nacti(id, slozka) -> dict | None`, `seznam(slozka) -> list[dict]` (id, název, datum); endpointy `GET /api/konverzace`, `GET/PUT /api/konverzace/{id}`.

- [ ] Testy: ulož a načti zpět totéž; poškozený soubor → `seznam` ho přeskočí, `nacti` vrátí `None`; chybějící složka se vytvoří.
- [ ] Implementace, PASS; boční panel s konverzacemi na stránce. Commit.

### Lekce 5: Osobnosti

**Files:** Create `app/osobnosti.py`, `tests/test_osobnosti.py`; Modify `app/server.py`, `web/*`

**Interfaces – Produces:** `nacti_osobnosti(slozka) -> dict[str, str]` (model → instrukce), `uloz_osobnosti(data, slozka)`; při chatu se instrukce vloží jako první zpráva `{"role": "system"}`; `GET/PUT /api/osobnosti`.

- [ ] Testy: bez souboru → prázdný slovník; systémová zpráva se přidá jen když instrukce existuje.
- [ ] Implementace, PASS; okno nastavení na stránce. Commit.

### Lekce 6: Režim Rada

**Files:** Create `app/rada.py`, `tests/test_rada.py`; Modify `app/server.py`, `web/*`

**Interfaces – Produces:** `porad_se(zpravy: list[dict], modely: list[str], posli=posli_chat) -> dict` → `{"odpovedi": {model: str}, "chyby": {model: str}, "shrnuti": str}`; `POST /api/rada`.

- [ ] Testy: tři modely odpoví → shrnutí dostane všechny tři odpovědi; jeden model vyhodí `OllamaChyba` → je v `chyby`, shrnutí se udělá ze zbylých; všechny selžou → `OllamaChyba`.
- [ ] Implementace (modely postupně, ne naráz – 8 GB VRAM), PASS. Na stránce přepínač „Rada“ a zobrazení odpovědí pod sebou + shrnutí. Commit.

### Lekce 7: Hledání na webu

**Files:** Create `app/web_hledani.py`, `tests/test_web_hledani.py`; Modify `requirements.txt`, `app/server.py`, `tests/test_server.py`, `web/*`

**Interfaces – Produces:**
- `class HledaniChyba(Exception)`
- `hledej(dotaz: str, pocet: int = 5, hledac=None) -> list[dict]` – položky `{"nazev", "odkaz", "uryvek"}`; `hledac(dotaz, max_results)` podvrhují testy.
- `pridej_zdroje(zpravy: list[dict], vysledky: list[dict]) -> list[dict]` – nový seznam, poslední zpráva uživatele doplněná o očíslované výsledky a pokyn.
- `POST /api/chat` a `POST /api/rada` přijímají `web: bool = False`; při `web` vrací navíc `zdroje: list[dict]`. `HledaniChyba` → 503.

- [ ] Testy: mapování polí z ddgs; prázdné výsledky → []; výjimka hledače → `HledaniChyba`; `pridej_zdroje` obsahuje odkazy i otázku a nemění původní seznam; server s `web=true` pošle Ollamě zdroje a vrátí je; bez `web` se nehledá; chyba hledání → 503; Rada s webem.
- [ ] Implementace, PASS; přepínač Web a seznam zdrojů na stránce. Ověřit v prohlížeči. Commit.

### Lekce 8: Dokumenty (8a přikládání a krátké, 8b chytré hledání)

**Files:** Create `app/dokumenty.py`, `tests/test_dokumenty.py`; Modify `requirements.txt`, `app/ollama_klient.py`, `app/server.py`, `tests/test_ollama_klient.py`, `tests/test_server.py`, `web/*`

**Interfaces – Produces:**
- `class DokumentChyba(Exception)`; `precti_soubor(nazev: str, obsah: bytes) -> list[dict]` – strany `{"strana": int | None, "text": str}`.
- `rozsekej(strany, velikost=800, prekryv=150) -> list[dict]` – kousky `{"text", "strana"}`.
- `najdi_kousky(vektor_otazky, kousky, pocet=4) -> list[dict]` (kosinová podobnost).
- `pridej_dokument(konverzace_id, nazev, obsah, slozka, embed) -> dict` (meta: id, nazev, stran, rezim "cely"|"hledani"); `seznam_dokumentu(konverzace_id, slozka)`, `smaz_dokument(...)`, `smaz_vse(konverzace_id, slozka)`.
- `kontext_dokumentu(konverzace_id, otazka, slozka, embed) -> (text, zdroje)`; `pridej_kontext(zpravy, text) -> list[dict]`.
- Ollama: `posli_embed(texty: list[str], model="bge-m3", http=None) -> list[list[float]]`; `posli_chat` posílá `options.num_ctx = 8192`.
- API: `GET/POST /api/konverzace/{id}/dokumenty` (POST tělo `{nazev, data_base64}`), `DELETE /api/konverzace/{id}/dokumenty/{dok_id}`; chat a Rada přijímají `konverzace_id`.

- [ ] 8a testy: TXT (UTF-8 i cp1250), DOCX, PDF po stranách; nepodporovaný typ a PDF bez textu → `DokumentChyba`; krátký dokument → režim "cely" a celý text v kontextu; API nahrání/seznam/smazání; chat s `konverzace_id` pošle text modelu. Implementace, 📎 na stránce, commit.
- [ ] 8b testy: `rozsekej` (velikost, překryv, strana), `najdi_kousky`, dlouhý dokument → režim "hledani" a v kontextu jen nalezené kousky + zdroje se stranou; `posli_embed`; chyba embeddingu → 503. Implementace, ověřit v prohlížeči, commit.

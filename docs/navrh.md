# Lokální AI asistent – návrh

Datum: 2026-12-18

## Proč
Chci pracovat s AI modely lokálně, bez internetu a předplatného, a zároveň se při tom naučit Python.
Inspirace: Odysseus (AI pracovní prostor, režim Compare) a OpenUltron (hlasový asistent).

## Cíle
- Webový chat v prohlížeči, spouštěný jedním souborem `start.bat`.
- Výběr modelu: gemma3:4b, qwen3:4b, qwen2.5-coder:3b, nebo **Auto** (dotaz na kód → coder, jinak gemma3; změněno 2026-12-19, protože qwen3 před odpovědí přemýšlí i několik minut).
- Režim **Rada**: všechny tři modely odpoví postupně, qwen3 odpovědi porovná a sepíše nejlepší.
- Historie konverzací uložená na externím disku.
- Vlastní „osobnosti“: instrukce pro každý model (např. „odpovídej česky a stručně“).
- Všechno běží jen lokálně.
- Výuka: kód píše Claude, každý kousek vysvětlí řádek po řádku; projekt jde po malých lekcích, každá končí něčím funkčním.

## Co tam (zatím) nebude
- Hlas, ovládání počítače, e-mail, kalendář, Docker, agenti. Můžou přijít později jako další lekce.

## Omezení
- GTX 1070 s 8 GB: vejde se jeden model najednou, v Radě se modely střídají (pomalejší).
- Uživatel Python zatím neumí → co nejméně závislostí, čitelný kód, české komentáře.
- Vše na disku F: (`F:\AI\Asistent`), modely už jsou v `F:\AI\Models` (OLLAMA_MODELS).

## Možnosti, které jsme zvažovali
1. **Vlastní malá aplikace v Pythonu + jednoduchá webová stránka** (zvoleno): uživatel jí rozumí celé, dobře se na ní učí.
2. Hotové UI (např. Open WebUI): umí hodně hned, ale nic se nenaučíš a je těžké ho upravit.
3. Fork Odyssea: obrovský projekt (Docker, mnoho funkcí), na začátek s Pythonem příliš.

## Technické volby (Claude)
- Python 3 + FastAPI (server) + čisté HTML/CSS/JS (stránka), bez build kroků.
- Komunikace s Ollamou přes její HTTP API na `localhost:11434`.
- Historie a osobnosti jako JSON soubory ve `F:\AI\Asistent\data`.
- Virtuální prostředí `.venv` přímo na disku F:.

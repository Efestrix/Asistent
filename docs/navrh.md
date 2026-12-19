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

## Rozšíření: hledání na webu (Lekce 7, 2026-12-19)
- Přepínač **Web** vedle „Rada“. Když je zapnutý, poslední zpráva se nejdřív vyhledá na DuckDuckGo (balíček `ddgs`, bez klíče a registrace).
- Prvních 5 výsledků (nadpis, úryvek, odkaz) dostane model spolu s otázkou a pokynem odpovědět podle nich a uvádět čísla zdrojů [1], [2]…
- Pod odpovědí se zobrazí zdroje jako odkazy; ukládají se i do historie.
- Funguje v obyčejném chatu i v Radě.
- Na internet odchází jen hledaný dotaz, nikdy historie ani konverzace. Když hledání selže, uživatel uvidí českou chybu s radou vypnout Web.
- Zvažováno: model rozhodne sám, kdy hledat (zamítnuto – malé modely se pletou, dotazy by odcházely bez vědomí uživatele); Brave/Google API (placené, klíč); vlastní SearXNG (Docker, složité).

## Rozšíření: dokumenty (Lekce 8, 2026-12-19)
- Tlačítko 📎 u pole na psaní: PDF, Word (.docx), TXT/MD. Dokument patří ke konverzaci (`data/dokumenty/<id konverzace>/`), konverzace jich může mít víc, ✕ ho odebere; smazání konverzace smaže i její dokumenty.
- Krátký dokument (do `MAX_ZNAKU_CELY` = 8000 znaků, ~2–3 strany) dostane model celý.
- Dlouhý se při nahrání rozseká na kousky (~800 znaků s překryvem) a každý dostane otisk (embedding) od modelu `bge-m3` (vícejazyčný, umí česky). Ke každé otázce se najdou 4 nejpodobnější kousky (kosinová podobnost) a jen ty dostane model; odpověď ukáže zdroje „soubor, str. X“.
- Kontext modelů zvětšen na 8192 tokenů (`num_ctx`), aby se vešel dokument i historie.
- Funguje i s Radou a Webem. Dokumenty se nikam neposílají.
- Nepodporováno: naskenovaná PDF bez textu (chce OCR), společná knihovna dokumentů.
- Zvažováno: jen celý text (nezvládne dlouhé), jen RAG (zbytečně složité pro krátké); `nomic-embed-text` (hlavně angličtina).

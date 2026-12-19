# Osobnosti: vlastní instrukce pro modely, např. „odpovídej česky a stručně“.
# Ukládají se do jednoho souboru data/osobnosti.json jako slovník  model → instrukce.
import json
from pathlib import Path

VSE = "*"  # klíč pro instrukce, které dostanou všechny modely
SOUBOR = "osobnosti.json"


def nacti_osobnosti(slozka):
    """Vrátí slovník model → instrukce. Když soubor chybí nebo je poškozený, vrátí {}."""
    try:
        return json.loads((Path(slozka) / SOUBOR).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def uloz_osobnosti(osobnosti, slozka):
    slozka = Path(slozka)
    slozka.mkdir(parents=True, exist_ok=True)
    (slozka / SOUBOR).write_text(json.dumps(osobnosti, ensure_ascii=False, indent=2), encoding="utf-8")


def pridej_instrukce(zpravy, model, osobnosti):
    """Vrátí NOVÝ seznam zpráv: na začátku systémová zpráva s instrukcemi (pokud nějaké jsou).

    Systémová zpráva (role "system") je pokyn pro model, který uživatel v chatu nevidí.
    """
    casti = [osobnosti.get(VSE, ""), osobnosti.get(model, "")]
    instrukce = "\n\n".join(c.strip() for c in casti if c.strip())
    if not instrukce:
        return list(zpravy)
    return [{"role": "system", "content": instrukce}] + list(zpravy)

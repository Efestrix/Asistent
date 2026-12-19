# Ukládání konverzací na disk. Každá konverzace = jeden soubor <id>.json ve složce.
import json
import re
from pathlib import Path

# Povolené id: písmena bez diakritiky, číslice a pomlčka, nejvýš 64 znaků.
# Id se stává názvem souboru, takže nesmí obsahovat třeba "../" (útěk ze složky).
POVOLENE_ID = re.compile(r"[A-Za-z0-9-]{1,64}")


def _soubor(id, slozka):
    """Vrátí cestu k souboru konverzace, nebo vyhodí chybu u nebezpečného id."""
    if not POVOLENE_ID.fullmatch(id):
        raise ValueError(f"Neplatné id konverzace: {id!r}")
    return Path(slozka) / f"{id}.json"


def uloz(id, konverzace, slozka):
    """Uloží konverzaci (slovník s klíči nazev, datum, zpravy) do souboru."""
    soubor = _soubor(id, slozka)
    soubor.parent.mkdir(parents=True, exist_ok=True)  # složku vytvoříme, pokud chybí
    data = {**konverzace, "id": id}

    # Nejdřív zapíšeme do dočasného souboru a pak ho přejmenujeme.
    # Kdyby se počítač vypnul uprostřed zápisu, původní soubor zůstane celý.
    docasny = soubor.with_suffix(".tmp")
    docasny.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    docasny.replace(soubor)


def nacti(id, slozka):
    """Vrátí konverzaci jako slovník, nebo None, když neexistuje nebo je poškozená."""
    try:
        return json.loads(_soubor(id, slozka).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, ValueError):
        return None


def seznam(slozka):
    """Vrátí přehled konverzací (bez zpráv), nejnovější první."""
    slozka = Path(slozka)
    if not slozka.exists():
        return []

    prehled = []
    for soubor in slozka.glob("*.json"):
        konverzace = nacti(soubor.stem, slozka)  # .stem = název souboru bez .json
        if konverzace is None:
            continue  # poškozený soubor přeskočíme
        prehled.append({
            "id": konverzace["id"],
            "nazev": konverzace.get("nazev", "Bez názvu"),
            "datum": konverzace.get("datum", ""),
        })

    prehled.sort(key=lambda k: k["datum"], reverse=True)
    return prehled


def smaz(id, slozka):
    """Smaže konverzaci. Když už neexistuje, nic se nestane."""
    _soubor(id, slozka).unlink(missing_ok=True)

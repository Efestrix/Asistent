# Dokumenty přiložené ke konverzaci: čtení PDF/Word/TXT, ukládání a příprava textu pro model.
# Uložení: data/dokumenty/<id konverzace>/<id dokumentu>.json
import io
import json
import shutil
import time
import uuid
from pathlib import Path

from app.historie import POVOLENE_ID

MAX_ZNAKU_CELY = 8000  # kratší dokument dostane model celý (~2–3 strany)
PODPOROVANE = (".pdf", ".docx", ".txt", ".md")
VELIKOST_KOUSKU = 800  # znaků
PREKRYV = 150          # kolik znaků z konce kousku se zopakuje na začátku dalšího
POCET_KOUSKU = 4       # kolik nejpodobnějších kousků dostane model
DAVKA_OTISKU = 32      # kolik kousků posíláme na otisky najednou


class DokumentChyba(Exception):
    """Dokument nejde přečíst – zpráva je česky."""


# ---------- čtení souborů ----------

def precti_soubor(nazev, obsah):
    """Z obsahu souboru (bytes) vytáhne text. Vrací seznam stran [{"strana", "text"}].

    U PDF je strana číslo stránky, u ostatních None (Word ani TXT stránky nemají).
    """
    pripona = Path(nazev).suffix.lower()
    if pripona not in PODPOROVANE:
        raise DokumentChyba(f"Typ souboru {pripona or '(bez přípony)'} nepodporuji. Umím: {', '.join(PODPOROVANE)}.")

    if pripona == ".pdf":
        strany = _precti_pdf(obsah)
    elif pripona == ".docx":
        strany = [{"strana": None, "text": _precti_docx(obsah)}]
    else:
        strany = [{"strana": None, "text": _precti_text(obsah)}]

    strany = [s for s in strany if s["text"].strip()]
    if not strany:
        if pripona == ".pdf":
            raise DokumentChyba("V PDF není žádný text. Nejspíš je naskenované (obrázky stránek) – to zatím neumím přečíst.")
        raise DokumentChyba("Dokument je prázdný.")
    return strany


def _precti_pdf(obsah):
    from pypdf import PdfReader  # import až tady: balíček je potřeba jen pro PDF
    try:
        ctecka = PdfReader(io.BytesIO(obsah))
        return [{"strana": i, "text": (stranka.extract_text() or "").strip()}
                for i, stranka in enumerate(ctecka.pages, start=1)]
    except Exception as chyba:  # pypdf hází různé chyby u poškozených souborů
        raise DokumentChyba(f"PDF se nepodařilo přečíst: {chyba}")


def _precti_docx(obsah):
    from docx import Document
    try:
        dokument = Document(io.BytesIO(obsah))
    except Exception as chyba:
        raise DokumentChyba(f"Word se nepodařilo přečíst: {chyba}")
    return "\n".join(odstavec.text for odstavec in dokument.paragraphs if odstavec.text.strip())


def _precti_text(obsah):
    # Nejdřív zkusíme UTF-8 (dnešní standard), pak cp1250 (starší české Windows).
    for kodovani in ("utf-8-sig", "cp1250"):
        try:
            return obsah.decode(kodovani).strip()
        except UnicodeDecodeError:
            continue
    raise DokumentChyba("Textový soubor má neznámé kódování.")


# ---------- ukládání ----------

def _slozka_konverzace(konverzace_id, slozka):
    if not POVOLENE_ID.fullmatch(konverzace_id):
        raise ValueError(f"Neplatné id konverzace: {konverzace_id!r}")
    return Path(slozka) / konverzace_id


def _meta(dokument):
    """Krátký popis dokumentu pro seznam na stránce (bez textu)."""
    return {k: dokument[k] for k in ("id", "nazev", "stran", "rezim")}


def pridej_dokument(konverzace_id, nazev, obsah, slozka, embed):
    """Přečte a uloží dokument ke konverzaci. Vrátí jeho popis (id, nazev, stran, rezim).

    embed – funkce, která z textů udělá otisky (používá se jen u dlouhých dokumentů)
    """
    cil = _slozka_konverzace(konverzace_id, slozka)
    strany = precti_soubor(nazev, obsah)
    text = "\n\n".join(s["text"] for s in strany)

    dokument = {
        "id": uuid.uuid4().hex,
        "nazev": Path(nazev).name,
        "stran": sum(1 for s in strany if s["strana"] is not None) or None,
        "rezim": "cely",
        "text": text,
        "nahrano": time.time(),
    }
    if len(text) > MAX_ZNAKU_CELY:
        # Dlouhý dokument: rozsekáme ho na kousky a každému spočítáme otisk.
        kousky = rozsekej(strany)
        vektory = []
        for zacatek in range(0, len(kousky), DAVKA_OTISKU):  # po dávkách, ať Ollamu nezahltíme
            davka = kousky[zacatek:zacatek + DAVKA_OTISKU]
            vektory.extend(embed([k["text"] for k in davka]))
        for kousek, vektor in zip(kousky, vektory):
            kousek["vektor"] = vektor
        dokument.update(rezim="hledani", kousky=kousky)
        del dokument["text"]  # celý text už nepotřebujeme, máme kousky

    cil.mkdir(parents=True, exist_ok=True)
    (cil / f"{dokument['id']}.json").write_text(json.dumps(dokument, ensure_ascii=False), encoding="utf-8")
    return _meta(dokument)


def _nacti_vse(konverzace_id, slozka):
    cil = _slozka_konverzace(konverzace_id, slozka)
    if not cil.exists():
        return []
    dokumenty = []
    for soubor in cil.glob("*.json"):
        try:
            dokumenty.append(json.loads(soubor.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            continue
    return sorted(dokumenty, key=lambda d: d.get("nahrano", 0))  # v pořadí nahrání


def seznam_dokumentu(konverzace_id, slozka):
    return [_meta(d) for d in _nacti_vse(konverzace_id, slozka)]


def smaz_dokument(konverzace_id, dokument_id, slozka):
    if not POVOLENE_ID.fullmatch(dokument_id):
        raise ValueError(f"Neplatné id dokumentu: {dokument_id!r}")
    (_slozka_konverzace(konverzace_id, slozka) / f"{dokument_id}.json").unlink(missing_ok=True)


def smaz_vse(konverzace_id, slozka):
    """Smaže všechny dokumenty konverzace (při mazání konverzace)."""
    shutil.rmtree(_slozka_konverzace(konverzace_id, slozka), ignore_errors=True)


# ---------- dlouhé dokumenty: kousky a hledání ----------

def rozsekej(strany, velikost=VELIKOST_KOUSKU, prekryv=PREKRYV):
    """Rozdělí text na kousky po nejvýš `velikost` znacích. Slova nikdy nepůlí.

    Konec každého kousku se zopakuje na začátku dalšího (překryv), aby věta
    na hranici nepřišla o souvislost. Každý kousek si pamatuje svoji stranu.
    """
    kousky = []
    for strana in strany:
        slova = strana["text"].split()
        i = 0
        while i < len(slova):
            # přidávej slova, dokud se vejdou
            j, delka = i, 0
            while j < len(slova) and delka + len(slova[j]) + (j > i) <= velikost:
                delka += len(slova[j]) + (j > i)  # (j > i) = mezera před slovem, kromě prvního
                j += 1
            if j == i:  # jediné slovo delší než celý kousek – výjimečně ho uřízneme
                slova[i] = slova[i][:velikost]
                j = i + 1
            kousky.append({"text": " ".join(slova[i:j]), "strana": strana["strana"]})
            if j >= len(slova):
                break
            # další kousek začne o pár slov dřív (překryv)
            k, delka_prekryvu = j, 0
            while k - 1 > i and delka_prekryvu + len(slova[k - 1]) + 1 <= prekryv:
                k -= 1
                delka_prekryvu += len(slova[k]) + 1
            i = k
    return kousky


def _podobnost(a, b):
    """Kosinová podobnost: 1 = stejný směr (stejný význam), 0 = nesouvisí."""
    soucin = sum(x * y for x, y in zip(a, b))
    delka_a = sum(x * x for x in a) ** 0.5
    delka_b = sum(y * y for y in b) ** 0.5
    return soucin / (delka_a * delka_b) if delka_a and delka_b else 0.0


def najdi_kousky(vektor_otazky, kousky, pocet=POCET_KOUSKU):
    """Vrátí `pocet` kousků, jejichž otisk je otázce nejpodobnější."""
    return sorted(kousky, key=lambda k: _podobnost(vektor_otazky, k["vektor"]), reverse=True)[:pocet]


# ---------- příprava pro model ----------

def kontext_dokumentu(konverzace_id, otazka, slozka, embed):
    """Vrátí (text pro model, zdroje). Bez dokumentů vrátí ("", []).

    Krátké dokumenty jdou celé, z dlouhých jen kousky nejpodobnější otázce.
    """
    dokumenty = _nacti_vse(konverzace_id, slozka)
    casti = [f"=== Dokument: {d['nazev']} ===\n{d['text']}" for d in dokumenty if d["rezim"] == "cely"]
    zdroje = []

    # kousky ze všech dlouhých dokumentů dohromady (každý si pamatuje, odkud je)
    vsechny_kousky = [{**k, "nazev": d["nazev"], "poradi": i}
                      for i, d in enumerate(dokumenty) if d["rezim"] == "hledani"
                      for k in d["kousky"]]
    if vsechny_kousky:
        vektor_otazky = embed([otazka])[0]
        nalezene = najdi_kousky(vektor_otazky, vsechny_kousky)
        nalezene.sort(key=lambda k: (k["poradi"], k["strana"] or 0))  # ať jdou v pořadí jako v dokumentu
        for kousek in nalezene:
            kde = kousek["nazev"] + (f", str. {kousek['strana']}" if kousek["strana"] else "")
            casti.append(f"=== Úryvek z dokumentu {kde} ===\n{kousek['text']}")
            zdroj = {"nazev": kousek["nazev"], "strana": kousek["strana"]}
            if zdroj not in zdroje:
                zdroje.append(zdroj)

    return "\n\n".join(casti), zdroje


def pridej_kontext(zpravy, text):
    """Vrátí NOVÝ seznam zpráv, kde poslední zpráva obsahuje i text dokumentů."""
    if not text:
        return list(zpravy)
    doplneni = (f"Přiložené dokumenty:\n\n{text}\n\n"
                "Když se zpráva týká dokumentů, odpověz podle nich.\n\n"
                f"Zpráva uživatele: {zpravy[-1]['content']}")
    return list(zpravy[:-1]) + [{**zpravy[-1], "content": doplneni}]

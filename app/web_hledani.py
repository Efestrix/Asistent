# Hledání na webu přes balíček ddgs (bez registrace a klíče).
# Na internet odchází JEN hledaný dotaz – konverzace a historie zůstávají u tebe.

# Vyhledávače v pořadí, v jakém je zkoušíme. DuckDuckGo občas nic nevrátí,
# pak to zkusíme přes Bing. (Jiné ddgs vracejí jen nepoužitelné odkazy „/go/v1/…“.)
VYHLEDAVACE = ["duckduckgo", "bing"]
POCET_VYSLEDKU = 5
MAX_DELKA_DOTAZU = 200


class HledaniChyba(Exception):
    """Hledání se nepovedlo – zpráva je česky."""


def _ddgs_hledac(dotaz, max_results, backend):
    # import až tady: testy, které hledač podvrhnou, ddgs vůbec nepotřebují
    from ddgs import DDGS
    return DDGS().text(dotaz, max_results=max_results, backend=backend)


def hledej(dotaz, pocet=POCET_VYSLEDKU, hledac=None):
    """Vrátí seznam výsledků [{"nazev", "odkaz", "uryvek"}, …]. Prázdný, když nic nenajde."""
    hledac = hledac or _ddgs_hledac
    dotaz = dotaz.strip()[:MAX_DELKA_DOTAZU]
    chyby = []

    for vyhledavac in VYHLEDAVACE:
        try:
            surove = hledac(dotaz, pocet, vyhledavac)
        except Exception as chyba:  # ddgs hází různé chyby: bez internetu, zablokováno, nic nenalezeno…
            chyby.append(f"{vyhledavac}: {chyba}")
            continue

        vysledky = [
            {"nazev": v.get("title", ""), "odkaz": v.get("href", ""), "uryvek": v.get("body", "")}
            for v in surove
            if v.get("href", "").startswith("http")  # jen plné odkazy, na které jde kliknout
        ]
        if vysledky:
            return vysledky

    if len(chyby) == len(VYHLEDAVACE):  # žádný vyhledávač se ani nepodařilo zavolat
        raise HledaniChyba("Hledání na webu selhalo nebo nic nenašlo. Zkus jiný dotaz, "
                           "zkontroluj internet, nebo vypni Web. (" + "; ".join(chyby) + ")")
    return []


def pridej_zdroje(zpravy, vysledky):
    """Vrátí NOVÝ seznam zpráv: k poslední zprávě přidá výsledky hledání a pokyn, jak s nimi pracovat."""
    otazka = zpravy[-1]["content"]

    if vysledky:
        seznam = "\n\n".join(
            f"[{i}] {v['nazev']}\n{v['uryvek']}\nOdkaz: {v['odkaz']}"
            for i, v in enumerate(vysledky, start=1)
        )
        doplneni = (f"Výsledky hledání na webu:\n\n{seznam}\n\n"
                    "Odpověz na otázku podle těchto výsledků. Za informace dej číslo zdroje, např. [1]. "
                    "Když ve výsledcích odpověď není, řekni to.\n\n"
                    f"Otázka: {otazka}")
    else:
        doplneni = ("Hledání na webu k této otázce nic nenašlo. Odpověz podle toho, co víš, "
                    f"a upozorni, že informace nemusí být aktuální.\n\nOtázka: {otazka}")

    return list(zpravy[:-1]) + [{**zpravy[-1], "content": doplneni}]

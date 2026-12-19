# Testy pro app/web_hledani.py – na internet se nechodí, hledač podvrhneme.
import pytest

from app.web_hledani import VYHLEDAVACE, HledaniChyba, hledej, pridej_zdroje

VYSLEDKY_DDGS = [
    {"title": "Počasí Brno", "href": "https://pocasi.cz/brno", "body": "Zítra 10 °C, oblačno."},
    {"title": "Radar", "href": "https://radar.cz", "body": "Srážky nad Moravou."},
]


def hledac_ktery_vrati(vysledky_podle_vyhledavace):
    """Falešný hledač: pro každý vyhledávač vrátí předem dané výsledky (nebo vyhodí chybu)."""
    volani = []

    def hledac(dotaz, max_results, backend):
        volani.append((dotaz, max_results, backend))
        vysledek = vysledky_podle_vyhledavace.get(backend, [])
        if isinstance(vysledek, Exception):
            raise vysledek
        return vysledek

    hledac.volani = volani
    return hledac


def test_prevede_pole_na_cesky():
    hledac = hledac_ktery_vrati({VYHLEDAVACE[0]: VYSLEDKY_DDGS})
    assert hledej("počasí Brno", hledac=hledac) == [
        {"nazev": "Počasí Brno", "odkaz": "https://pocasi.cz/brno", "uryvek": "Zítra 10 °C, oblačno."},
        {"nazev": "Radar", "odkaz": "https://radar.cz", "uryvek": "Srážky nad Moravou."},
    ]
    assert hledac.volani == [("počasí Brno", 5, VYHLEDAVACE[0])]


def test_kdyz_prvni_vyhledavac_selze_zkusi_dalsi():
    hledac = hledac_ktery_vrati({VYHLEDAVACE[0]: Exception("No results found."), VYHLEDAVACE[1]: VYSLEDKY_DDGS})
    assert len(hledej("dotaz", hledac=hledac)) == 2
    assert [b for _, _, b in hledac.volani] == VYHLEDAVACE[:2]


def test_vysledky_bez_plneho_odkazu_se_zahodi():
    # některé vyhledávače vracejí jen „/go/v1/…“, na to se kliknout nedá
    spatne = [{"title": "X", "href": "/go/v1/abc", "body": "..."}]
    hledac = hledac_ktery_vrati({VYHLEDAVACE[0]: spatne, VYHLEDAVACE[1]: VYSLEDKY_DDGS})
    assert [v["odkaz"] for v in hledej("dotaz", hledac=hledac)] == ["https://pocasi.cz/brno", "https://radar.cz"]


def test_nic_nenalezeno_vrati_prazdny_seznam():
    assert hledej("asdfghjkl", hledac=hledac_ktery_vrati({})) == []


def test_vsechny_vyhledavace_spadnou_je_ceska_chyba():
    hledac = hledac_ktery_vrati({b: ConnectionError("bez internetu") for b in VYHLEDAVACE})
    with pytest.raises(HledaniChyba, match="Hledání na webu selhalo"):
        hledej("dotaz", hledac=hledac)


def test_dlouhy_dotaz_se_zkrati():
    hledac = hledac_ktery_vrati({VYHLEDAVACE[0]: VYSLEDKY_DDGS})
    hledej("a" * 1000, hledac=hledac)
    assert len(hledac.volani[0][0]) <= 200


ZPRAVY = [{"role": "user", "content": "Ahoj"}, {"role": "assistant", "content": "Čau"},
          {"role": "user", "content": "Jaké bude zítra počasí v Brně?"}]
VYSLEDKY = [{"nazev": "Počasí Brno", "odkaz": "https://pocasi.cz/brno", "uryvek": "Zítra 10 °C."}]


def test_pridej_zdroje_doplni_posledni_zpravu():
    nove = pridej_zdroje(ZPRAVY, VYSLEDKY)
    posledni = nove[-1]["content"]
    assert nove[-1]["role"] == "user"
    assert "[1] Počasí Brno" in posledni
    assert "https://pocasi.cz/brno" in posledni
    assert "Zítra 10 °C." in posledni
    assert "Jaké bude zítra počasí v Brně?" in posledni
    assert nove[:2] == ZPRAVY[:2]  # starší zprávy beze změny


def test_pridej_zdroje_nemeni_puvodni_seznam():
    pridej_zdroje(ZPRAVY, VYSLEDKY)
    assert ZPRAVY[-1]["content"] == "Jaké bude zítra počasí v Brně?"


def test_bez_vysledku_rekne_modelu_ze_nic_nenaslo():
    nove = pridej_zdroje(ZPRAVY, [])
    assert "nic nenašlo" in nove[-1]["content"]

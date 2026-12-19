# Testy pro app/osobnosti.py
from app.osobnosti import VSE, nacti_osobnosti, pridej_instrukce, uloz_osobnosti


def test_bez_souboru_prazdny_slovnik(tmp_path):
    assert nacti_osobnosti(tmp_path) == {}


def test_ulozi_a_nacte(tmp_path):
    uloz_osobnosti({"gemma3:4b": "Mluv jako pirát."}, tmp_path / "nova-slozka")
    assert nacti_osobnosti(tmp_path / "nova-slozka") == {"gemma3:4b": "Mluv jako pirát."}


def test_poskozeny_soubor_prazdny_slovnik(tmp_path):
    (tmp_path / "osobnosti.json").write_text("{rozbité", encoding="utf-8")
    assert nacti_osobnosti(tmp_path) == {}


ZPRAVY = [{"role": "user", "content": "Ahoj"}]


def test_bez_instrukci_se_nic_neprida():
    assert pridej_instrukce(ZPRAVY, "gemma3:4b", {}) == ZPRAVY


def test_prazdna_instrukce_se_neprida():
    assert pridej_instrukce(ZPRAVY, "gemma3:4b", {"gemma3:4b": "   "}) == ZPRAVY


def test_instrukce_modelu_je_prvni_systemova_zprava():
    vysledek = pridej_instrukce(ZPRAVY, "gemma3:4b", {"gemma3:4b": "Mluv jako pirát."})
    assert vysledek == [{"role": "system", "content": "Mluv jako pirát."}] + ZPRAVY


def test_instrukce_pro_vsechny_a_pro_model_se_spoji():
    osobnosti = {VSE: "Odpovídej česky.", "gemma3:4b": "Mluv jako pirát.", "qwen3:4b": "Buď stručný."}
    vysledek = pridej_instrukce(ZPRAVY, "gemma3:4b", osobnosti)
    assert vysledek[0] == {"role": "system", "content": "Odpovídej česky.\n\nMluv jako pirát."}


def test_puvodni_seznam_se_nezmeni():
    zpravy = [{"role": "user", "content": "Ahoj"}]
    pridej_instrukce(zpravy, "gemma3:4b", {"gemma3:4b": "Mluv jako pirát."})
    assert zpravy == [{"role": "user", "content": "Ahoj"}]

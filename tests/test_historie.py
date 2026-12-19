# Testy pro app/historie.py
# tmp_path je dočasná prázdná složka, kterou pytest vytvoří pro každý test zvlášť.
import pytest

from app.historie import nacti, seznam, smaz, uloz


def priklad(nazev="Pozdrav", datum="2026-12-19T10:00:00"):
    return {"nazev": nazev, "datum": datum, "zpravy": [{"role": "user", "content": "Ahoj"}]}


def test_ulozi_a_nacte_zpet(tmp_path):
    uloz("abc", priklad(), tmp_path)
    nactena = nacti("abc", tmp_path)
    assert nactena["nazev"] == "Pozdrav"
    assert nactena["zpravy"] == [{"role": "user", "content": "Ahoj"}]
    assert nactena["id"] == "abc"


def test_neexistujici_vrati_none(tmp_path):
    assert nacti("neni", tmp_path) is None


def test_vytvori_chybejici_slozku(tmp_path):
    slozka = tmp_path / "data" / "konverzace"
    uloz("abc", priklad(), slozka)
    assert nacti("abc", slozka) is not None


def test_seznam_nejnovejsi_prvni_a_bez_zprav(tmp_path):
    uloz("stara", priklad("Stará", "2026-12-01T10:00:00"), tmp_path)
    uloz("nova", priklad("Nová", "2026-12-19T10:00:00"), tmp_path)
    assert seznam(tmp_path) == [
        {"id": "nova", "nazev": "Nová", "datum": "2026-12-19T10:00:00"},
        {"id": "stara", "nazev": "Stará", "datum": "2026-12-01T10:00:00"},
    ]


def test_poskozeny_soubor_nic_nerozbije(tmp_path):
    uloz("dobra", priklad(), tmp_path)
    (tmp_path / "rozbita.json").write_text("{tohle není json", encoding="utf-8")
    assert [k["id"] for k in seznam(tmp_path)] == ["dobra"]
    assert nacti("rozbita", tmp_path) is None


def test_seznam_prazdne_slozky(tmp_path):
    assert seznam(tmp_path / "jeste-neni") == []


def test_smaz(tmp_path):
    uloz("abc", priklad(), tmp_path)
    smaz("abc", tmp_path)
    assert nacti("abc", tmp_path) is None
    smaz("abc", tmp_path)  # smazat už smazané nevadí


@pytest.mark.parametrize("spatne_id", ["../tajne", "a/b", "", "a" * 100, "C:"])
def test_nebezpecne_id_je_odmitnuto(tmp_path, spatne_id):
    # id se stává názvem souboru – nesmí s ním jít utéct mimo složku
    with pytest.raises(ValueError):
        uloz(spatne_id, priklad(), tmp_path)

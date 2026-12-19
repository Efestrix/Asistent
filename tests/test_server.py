# Testy pro app/server.py
# TestClient posílá serveru požadavky, jako by to byl prohlížeč – ale bez spouštění serveru.
# Skutečnou Ollamu nahradíme falešnou funkcí přes monkeypatch.
import pytest
from fastapi.testclient import TestClient

import app.server as server
from app.ollama_klient import OllamaChyba

klient = TestClient(server.app)


@pytest.fixture(autouse=True)
def docasne_osobnosti(monkeypatch, tmp_path):
    """autouse = platí pro každý test: osobnosti se čtou z prázdné dočasné složky,
    takže tvoje skutečné nastavení v data/ testy neovlivní."""
    slozka = tmp_path / "osobnosti"
    monkeypatch.setattr(server, "SLOZKA_DATA", slozka)
    return slozka


@pytest.fixture
def falesna_ollama(monkeypatch):
    """Místo Ollamy zapíše, co dostala, a odpoví 'Ahoj'."""
    videno = {}

    def falesny_chat(model, zpravy):
        videno["model"] = model
        videno["zpravy"] = zpravy
        return "Ahoj"

    monkeypatch.setattr(server, "posli_chat", falesny_chat)
    return videno


def test_chat_vrati_odpoved(falesna_ollama):
    r = klient.post("/api/chat", json={"model": "gemma3:4b", "zpravy": [{"role": "user", "content": "Čau"}]})
    assert r.status_code == 200
    assert r.json() == {"model": "gemma3:4b", "odpoved": "Ahoj"}
    assert falesna_ollama["zpravy"] == [{"role": "user", "content": "Čau"}]


def test_auto_vybere_coder_pro_kod(falesna_ollama):
    r = klient.post("/api/chat", json={"model": "auto", "zpravy": [{"role": "user", "content": "Oprav mi kód v Pythonu"}]})
    assert r.json()["model"] == "qwen2.5-coder:3b"
    assert falesna_ollama["model"] == "qwen2.5-coder:3b"


def test_prazdna_zprava_je_odmitnuta(falesna_ollama):
    r = klient.post("/api/chat", json={"model": "auto", "zpravy": [{"role": "user", "content": "   "}]})
    assert r.status_code == 400
    assert "model" not in falesna_ollama  # Ollama se vůbec nevolala


def test_bez_zprav_je_odmitnuto(falesna_ollama):
    r = klient.post("/api/chat", json={"model": "auto", "zpravy": []})
    assert r.status_code == 400


def test_chyba_ollamy_je_cesky(monkeypatch):
    def rozbita_ollama(model, zpravy):
        raise OllamaChyba("Ollama neběží.")

    monkeypatch.setattr(server, "posli_chat", rozbita_ollama)
    r = klient.post("/api/chat", json={"model": "qwen3:4b", "zpravy": [{"role": "user", "content": "Ahoj"}]})
    assert r.status_code == 503
    assert r.json()["detail"] == "Ollama neběží."


def test_seznam_modelu(monkeypatch):
    monkeypatch.setattr(server, "seznam_modelu", lambda: ["qwen3:4b", "gemma3:4b"])
    r = klient.get("/api/modely")
    assert r.json() == ["qwen3:4b", "gemma3:4b"]


@pytest.fixture
def docasna_data(monkeypatch, tmp_path):
    """Konverzace se v testech ukládají do dočasné složky, ne do skutečné data/."""
    monkeypatch.setattr(server, "SLOZKA_KONVERZACE", tmp_path)
    return tmp_path


ZPRAVY = [{"role": "user", "content": "Jak se peče chleba v troubě doma bez domácí pekárny?"},
          {"role": "assistant", "content": "Takhle…"}]


def test_ulozit_a_nacist_konverzaci(docasna_data):
    r = klient.put("/api/konverzace/abc-1", json={"zpravy": ZPRAVY})
    assert r.status_code == 200
    r = klient.get("/api/konverzace/abc-1")
    assert r.json()["zpravy"] == ZPRAVY


def test_nazev_je_zacatek_prvni_zpravy(docasna_data):
    klient.put("/api/konverzace/abc-1", json={"zpravy": ZPRAVY})
    polozka = klient.get("/api/konverzace").json()[0]
    assert polozka["id"] == "abc-1"
    assert polozka["nazev"] == "Jak se peče chleba v troubě doma bez dom…"
    assert polozka["datum"]  # datum se doplní samo


def test_jmeno_modelu_se_ulozi_ale_ollama_ho_nedostane(docasna_data, falesna_ollama):
    zpravy = [{"role": "user", "content": "Ahoj"}, {"role": "assistant", "content": "Čau", "model": "gemma3:4b"},
              {"role": "user", "content": "Jak se máš?"}]
    klient.put("/api/konverzace/abc-1", json={"zpravy": zpravy})
    assert klient.get("/api/konverzace/abc-1").json()["zpravy"][1]["model"] == "gemma3:4b"

    klient.post("/api/chat", json={"model": "qwen3:4b", "zpravy": zpravy})
    assert falesna_ollama["zpravy"][1] == {"role": "assistant", "content": "Čau"}


def test_neexistujici_konverzace_je_404(docasna_data):
    assert klient.get("/api/konverzace/neni").status_code == 404


def test_nebezpecne_id_je_400(docasna_data):
    assert klient.put("/api/konverzace/a..b", json={"zpravy": ZPRAVY}).status_code == 400


def test_smazat_konverzaci(docasna_data):
    klient.put("/api/konverzace/abc-1", json={"zpravy": ZPRAVY})
    assert klient.delete("/api/konverzace/abc-1").status_code == 200
    assert klient.get("/api/konverzace").json() == []


def test_osobnosti_ulozit_a_nacist():
    assert klient.get("/api/osobnosti").json() == {}
    klient.put("/api/osobnosti", json={"*": "Odpovídej česky.", "gemma3:4b": "Mluv jako pirát."})
    assert klient.get("/api/osobnosti").json() == {"*": "Odpovídej česky.", "gemma3:4b": "Mluv jako pirát."}


def test_chat_posle_instrukce_jako_systemovou_zpravu(falesna_ollama):
    klient.put("/api/osobnosti", json={"gemma3:4b": "Mluv jako pirát."})
    klient.post("/api/chat", json={"model": "gemma3:4b", "zpravy": [{"role": "user", "content": "Ahoj"}]})
    assert falesna_ollama["zpravy"] == [{"role": "system", "content": "Mluv jako pirát."},
                                        {"role": "user", "content": "Ahoj"}]


def test_instrukce_jineho_modelu_se_neposlou(falesna_ollama):
    klient.put("/api/osobnosti", json={"qwen3:4b": "Buď stručný."})
    klient.post("/api/chat", json={"model": "gemma3:4b", "zpravy": [{"role": "user", "content": "Ahoj"}]})
    assert falesna_ollama["zpravy"] == [{"role": "user", "content": "Ahoj"}]


def test_rada_vrati_odpovedi_vsech_a_shrnuti(falesna_ollama):
    r = klient.post("/api/rada", json={"zpravy": [{"role": "user", "content": "Kolik je 2 + 2?"}]})
    assert r.status_code == 200
    data = r.json()
    assert set(data["odpovedi"]) == {"gemma3:4b", "qwen3:4b", "qwen2.5-coder:3b"}
    assert data["shrnuti"] == "Ahoj"  # falešná Ollama odpovídá vždy „Ahoj“
    assert data["chyby"] == {}


def test_rada_prazdna_zprava_je_400(falesna_ollama):
    r = klient.post("/api/rada", json={"zpravy": [{"role": "user", "content": " "}]})
    assert r.status_code == 400


def test_rada_vsechny_selzou_je_503(monkeypatch):
    def rozbita_ollama(model, zpravy):
        raise OllamaChyba("Ollama neběží.")

    monkeypatch.setattr(server, "posli_chat", rozbita_ollama)
    r = klient.post("/api/rada", json={"zpravy": [{"role": "user", "content": "Ahoj"}]})
    assert r.status_code == 503


ZDROJE = [{"nazev": "Počasí Brno", "odkaz": "https://pocasi.cz/brno", "uryvek": "Zítra 10 °C."}]


@pytest.fixture
def falesny_web(monkeypatch):
    """Místo internetu: zapíše dotaz a vrátí ZDROJE."""
    dotazy = []

    def falesne_hledani(dotaz):
        dotazy.append(dotaz)
        return ZDROJE

    monkeypatch.setattr(server, "hledej", falesne_hledani)
    return dotazy


def test_chat_s_webem_posle_zdroje_modelu_a_vrati_je(falesna_ollama, falesny_web):
    r = klient.post("/api/chat", json={"model": "gemma3:4b", "web": True,
                                       "zpravy": [{"role": "user", "content": "Počasí v Brně?"}]})
    assert falesny_web == ["Počasí v Brně?"]
    assert "https://pocasi.cz/brno" in falesna_ollama["zpravy"][-1]["content"]
    assert r.json()["zdroje"] == ZDROJE


def test_chat_bez_webu_nehleda(falesna_ollama, falesny_web):
    r = klient.post("/api/chat", json={"model": "gemma3:4b", "zpravy": [{"role": "user", "content": "Ahoj"}]})
    assert falesny_web == []
    assert falesna_ollama["zpravy"][-1]["content"] == "Ahoj"
    assert "zdroje" not in r.json()


def test_chyba_hledani_je_503(falesna_ollama, monkeypatch):
    from app.web_hledani import HledaniChyba

    def rozbite_hledani(dotaz):
        raise HledaniChyba("Hledání na webu selhalo.")

    monkeypatch.setattr(server, "hledej", rozbite_hledani)
    r = klient.post("/api/chat", json={"model": "gemma3:4b", "web": True,
                                       "zpravy": [{"role": "user", "content": "Ahoj"}]})
    assert r.status_code == 503
    assert "Hledání na webu selhalo" in r.json()["detail"]


def test_rada_s_webem(falesna_ollama, falesny_web):
    r = klient.post("/api/rada", json={"web": True, "zpravy": [{"role": "user", "content": "Počasí v Brně?"}]})
    assert falesny_web == ["Počasí v Brně?"]
    assert r.json()["zdroje"] == ZDROJE


def test_zdroje_se_ulozi_do_historie(docasna_data):
    zpravy = [{"role": "user", "content": "Počasí?"},
              {"role": "assistant", "content": "10 °C [1]", "model": "gemma3:4b", "zdroje": ZDROJE}]
    klient.put("/api/konverzace/abc-1", json={"zpravy": zpravy})
    assert klient.get("/api/konverzace/abc-1").json()["zpravy"][1]["zdroje"] == ZDROJE


import base64

@pytest.fixture(autouse=True)
def docasne_dokumenty(monkeypatch, tmp_path):
    slozka = tmp_path / "dokumenty"
    monkeypatch.setattr(server, "SLOZKA_DOKUMENTY", slozka)
    return slozka


def nahraj(konverzace_id, nazev, obsah):
    return klient.post(f"/api/konverzace/{konverzace_id}/dokumenty",
                       json={"nazev": nazev, "data_base64": base64.b64encode(obsah).decode()})


def test_nahrat_a_zobrazit_dokument():
    r = nahraj("konv-1", "ukol.txt", "Spočítej 2 + 2.".encode())
    assert r.status_code == 200
    assert r.json()["nazev"] == "ukol.txt"
    assert r.json()["rezim"] == "cely"
    assert [d["nazev"] for d in klient.get("/api/konverzace/konv-1/dokumenty").json()] == ["ukol.txt"]


def test_chat_dostane_text_dokumentu(falesna_ollama):
    nahraj("konv-1", "ukol.txt", "Spočítej 2 + 2.".encode())
    klient.post("/api/chat", json={"model": "gemma3:4b", "konverzace_id": "konv-1",
                                   "zpravy": [{"role": "user", "content": "Co mám udělat?"}]})
    posledni = falesna_ollama["zpravy"][-1]["content"]
    assert "Spočítej 2 + 2." in posledni
    assert "Co mám udělat?" in posledni


def test_chat_bez_dokumentu_nic_nepridava(falesna_ollama):
    klient.post("/api/chat", json={"model": "gemma3:4b", "konverzace_id": "konv-1",
                                   "zpravy": [{"role": "user", "content": "Ahoj"}]})
    assert falesna_ollama["zpravy"][-1]["content"] == "Ahoj"


def test_nepodporovany_dokument_je_400():
    r = nahraj("konv-1", "obrazek.png", b"\x89PNG")
    assert r.status_code == 400
    assert "nepodporuji" in r.json()["detail"]


def test_poskozena_data_jsou_400():
    r = klient.post("/api/konverzace/konv-1/dokumenty", json={"nazev": "a.txt", "data_base64": "%%%nesmysl"})
    assert r.status_code == 400


def test_smazat_dokument():
    dok_id = nahraj("konv-1", "ukol.txt", b"A").json()["id"]
    assert klient.delete(f"/api/konverzace/konv-1/dokumenty/{dok_id}").status_code == 200
    assert klient.get("/api/konverzace/konv-1/dokumenty").json() == []


def test_smazani_konverzace_smaze_i_dokumenty(docasna_data):
    klient.put("/api/konverzace/konv-1", json={"zpravy": ZPRAVY})
    nahraj("konv-1", "ukol.txt", b"A")
    klient.delete("/api/konverzace/konv-1")
    assert klient.get("/api/konverzace/konv-1/dokumenty").json() == []


def test_dlouhy_dokument_bez_modelu_otisku_je_503(monkeypatch):
    def rozbity_embed(texty):
        raise OllamaChyba("Model bge-m3 není nainstalovaný. Stáhni ho: ollama pull bge-m3")

    monkeypatch.setattr(server, "posli_embed", rozbity_embed)
    r = nahraj("konv-1", "skripta.txt", ("slovo " * 3000).encode())
    assert r.status_code == 503
    assert "bge-m3" in r.json()["detail"]


def test_chat_s_dlouhym_dokumentem_vrati_zdroje(falesna_ollama, monkeypatch):
    monkeypatch.setattr(server, "posli_embed", lambda texty: [[1.0, 0.0]] * len(texty))
    nahraj("konv-1", "skripta.txt", ("slovo " * 3000).encode())
    r = klient.post("/api/chat", json={"model": "gemma3:4b", "konverzace_id": "konv-1",
                                       "zpravy": [{"role": "user", "content": "O čem to je?"}]})
    assert r.json()["zdroje"] == [{"nazev": "skripta.txt", "strana": None}]
    assert "Úryvek z dokumentu skripta.txt" in falesna_ollama["zpravy"][-1]["content"]


def test_hlavni_stranka():
    r = klient.get("/")
    assert r.status_code == 200
    assert "<html" in r.text.lower()

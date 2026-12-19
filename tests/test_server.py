# Testy pro app/server.py
# TestClient posílá serveru požadavky, jako by to byl prohlížeč – ale bez spouštění serveru.
# Skutečnou Ollamu nahradíme falešnou funkcí přes monkeypatch.
import pytest
from fastapi.testclient import TestClient

import app.server as server
from app.ollama_klient import OllamaChyba

klient = TestClient(server.app)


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


def test_hlavni_stranka():
    r = klient.get("/")
    assert r.status_code == 200
    assert "<html" in r.text.lower()

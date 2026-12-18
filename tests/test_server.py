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


def test_hlavni_stranka():
    r = klient.get("/")
    assert r.status_code == 200
    assert "<html" in r.text.lower()

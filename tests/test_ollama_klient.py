# Testy pro app/ollama_klient.py
# Skutečnou Ollamu tu nevoláme: podvrhneme jí odpověď přes httpx.MockTransport.
import json

import httpx
import pytest

from app.ollama_klient import OllamaChyba, posli_chat, posli_embed, seznam_modelu


def falesny_klient(obsluha):
    """Vytvoří httpx klienta, který místo Ollamy zavolá naši funkci `obsluha`."""
    return httpx.Client(transport=httpx.MockTransport(obsluha), base_url="http://ollama")


def test_vrati_odpoved():
    def obsluha(pozadavek):
        return httpx.Response(200, json={"message": {"role": "assistant", "content": "Ahoj"}})

    odpoved = posli_chat("qwen3:4b", [{"role": "user", "content": "Čau"}], http=falesny_klient(obsluha))
    assert odpoved == "Ahoj"


def test_posle_spravny_model_a_zpravy():
    videno = {}

    def obsluha(pozadavek):
        videno["cesta"] = pozadavek.url.path
        videno["telo"] = pozadavek.read()
        return httpx.Response(200, json={"message": {"content": "ok"}})

    posli_chat("gemma3:4b", [{"role": "user", "content": "test"}], http=falesny_klient(obsluha))
    assert videno["cesta"] == "/api/chat"
    assert b'"gemma3:4b"' in videno["telo"]
    assert b'"stream":false' in videno["telo"].replace(b" ", b"")


def test_vetsi_kontext():
    # 8192 tokenů, aby se vešly přiložené dokumenty i historie
    videno = {}

    def obsluha(pozadavek):
        videno["telo"] = json.loads(pozadavek.read())
        return httpx.Response(200, json={"message": {"content": "ok"}})

    posli_chat("gemma3:4b", [{"role": "user", "content": "test"}], http=falesny_klient(obsluha))
    assert videno["telo"]["options"]["num_ctx"] == 8192


def test_posli_embed():
    videno = {}

    def obsluha(pozadavek):
        videno["cesta"] = pozadavek.url.path
        videno["telo"] = json.loads(pozadavek.read())
        return httpx.Response(200, json={"embeddings": [[0.1, 0.2], [0.3, 0.4]]})

    vektory = posli_embed(["první", "druhý"], http=falesny_klient(obsluha))
    assert vektory == [[0.1, 0.2], [0.3, 0.4]]
    assert videno["cesta"] == "/api/embed"
    assert videno["telo"] == {"model": "bge-m3", "input": ["první", "druhý"]}


def test_posli_embed_chybi_model():
    def obsluha(pozadavek):
        return httpx.Response(404, json={"error": "model 'bge-m3' not found"})

    with pytest.raises(OllamaChyba, match="ollama pull bge-m3"):
        posli_embed(["text"], http=falesny_klient(obsluha))


def test_ollama_nebezi():
    def obsluha(pozadavek):
        raise httpx.ConnectError("spojení odmítnuto")

    with pytest.raises(OllamaChyba, match="Ollama neběží"):
        posli_chat("qwen3:4b", [], http=falesny_klient(obsluha))


def test_chybi_model():
    def obsluha(pozadavek):
        return httpx.Response(404, json={"error": "model 'neexistuje:1b' not found"})

    with pytest.raises(OllamaChyba, match="neexistuje:1b"):
        posli_chat("neexistuje:1b", [], http=falesny_klient(obsluha))


def test_seznam_modelu():
    def obsluha(pozadavek):
        return httpx.Response(200, json={"models": [{"name": "qwen3:4b"}, {"name": "gemma3:4b"}]})

    assert seznam_modelu(http=falesny_klient(obsluha)) == ["qwen3:4b", "gemma3:4b"]

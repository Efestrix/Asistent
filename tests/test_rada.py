# Testy pro app/rada.py – skutečnou Ollamu nahradí falešná funkce `posli`.
import pytest

from app.ollama_klient import OllamaChyba
from app.rada import MODEL_SHRNUTI, porad_se

OTAZKA = [{"role": "user", "content": "Kolik je 2 + 2?"}]
MODELY = ["gemma3:4b", "qwen3:4b", "qwen2.5-coder:3b"]


class FalesnaOllama:
    """Pamatuje si každé volání. Modely ze seznamu `rozbite` vyhodí chybu."""

    def __init__(self, rozbite=()):
        self.volani = []
        self.rozbite = rozbite

    def __call__(self, model, zpravy):
        self.volani.append((model, zpravy))
        if model in self.rozbite:
            raise OllamaChyba(f"{model} spadl")
        if "Porovnej" in zpravy[-1]["content"]:
            return "SHRNUTÍ"
        return f"odpověď od {model}"


def test_vsechny_modely_odpovi_a_shrnou_se():
    ollama = FalesnaOllama()
    vysledek = porad_se(OTAZKA, MODELY, posli=ollama)

    assert vysledek["odpovedi"] == {m: f"odpověď od {m}" for m in MODELY}
    assert vysledek["chyby"] == {}
    assert vysledek["shrnuti"] == "SHRNUTÍ"

    # poslední volání je shrnutí: dostane ho MODEL_SHRNUTI a obsahuje otázku i všechny odpovědi
    model, zpravy = ollama.volani[-1]
    assert model == MODEL_SHRNUTI
    for m in MODELY:
        assert f"odpověď od {m}" in zpravy[-1]["content"]
    assert "Kolik je 2 + 2?" in zpravy[-1]["content"]


def test_modely_se_ptaji_postupne_ve_stejnem_poradi():
    ollama = FalesnaOllama()
    porad_se(OTAZKA, MODELY, posli=ollama)
    assert [m for m, _ in ollama.volani[:3]] == MODELY  # po jednom, kvůli 8 GB grafice


def test_jeden_model_selze_ostatni_se_shrnou():
    ollama = FalesnaOllama(rozbite=["qwen3:4b"])
    vysledek = porad_se(OTAZKA, MODELY, posli=ollama)
    assert vysledek["chyby"] == {"qwen3:4b": "qwen3:4b spadl"}
    assert set(vysledek["odpovedi"]) == {"gemma3:4b", "qwen2.5-coder:3b"}
    assert vysledek["shrnuti"] == "SHRNUTÍ"


def test_vsechny_selzou():
    with pytest.raises(OllamaChyba):
        porad_se(OTAZKA, MODELY, posli=FalesnaOllama(rozbite=MODELY))


def test_selze_shrnuti_odpovedi_zustanou():
    vysledek = porad_se(OTAZKA, ["qwen3:4b", "qwen2.5-coder:3b"], posli=FalesnaOllama(rozbite=[MODEL_SHRNUTI]))
    assert len(vysledek["odpovedi"]) == 2
    assert vysledek["shrnuti"] is None
    assert "shrnutí" in vysledek["chyby"]


def test_jedina_odpoved_se_neshrnuje():
    ollama = FalesnaOllama(rozbite=["gemma3:4b", "qwen3:4b"])
    vysledek = porad_se(OTAZKA, MODELY, posli=ollama)
    assert vysledek["shrnuti"] == "odpověď od qwen2.5-coder:3b"
    assert len(ollama.volani) == 3  # žádné volání navíc na shrnutí


def test_osobnosti_dostane_kazdy_model_svoje():
    ollama = FalesnaOllama()
    porad_se(OTAZKA, MODELY, posli=ollama, osobnosti={"qwen3:4b": "Buď stručný."})
    zpravy_podle_modelu = dict(ollama.volani[:3])
    assert zpravy_podle_modelu["qwen3:4b"][0] == {"role": "system", "content": "Buď stručný."}
    assert zpravy_podle_modelu["gemma3:4b"] == OTAZKA

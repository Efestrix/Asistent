# Testy pro app/smerovac.py – Auto výběr modelu
from app.smerovac import MODEL_KOD, MODEL_OBECNY, vyber_model


def test_dotaz_na_python_jde_coderu():
    assert vyber_model("Napiš funkci v Pythonu, která sečte dvě čísla") == MODEL_KOD


def test_blok_kodu_jde_coderu():
    assert vyber_model("Proč tohle nefunguje?\n```\nprint('ahoj'\n```") == MODEL_KOD


def test_obecny_dotaz_jde_gemme():
    assert vyber_model("Jaké je hlavní město Francie?") == MODEL_OBECNY


def test_velka_pismena_nevadi():
    assert vyber_model("JAVASCRIPT mi hází chybu") == MODEL_KOD


def test_slovo_uvnitr_jineho_slova_se_nepocita():
    # „java“ je klíčové slovo, ale „javor“ je strom – hledáme celá slova
    assert vyber_model("Javor je listnatý strom") == MODEL_OBECNY


def test_modely_jsou_spravne():
    assert MODEL_KOD == "qwen2.5-coder:3b"
    assert MODEL_OBECNY == "gemma3:4b"  # qwen3 dlouho přemýšlí, gemma3 odpovídá hned

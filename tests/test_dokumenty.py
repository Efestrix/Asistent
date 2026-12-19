# Testy pro app/dokumenty.py
import io

import pytest
from docx import Document

from app.dokumenty import (MAX_ZNAKU_CELY, DokumentChyba, kontext_dokumentu, pridej_dokument,
                           pridej_kontext, precti_soubor, seznam_dokumentu, smaz_dokument, smaz_vse)


def vytvor_pdf(stranky):
    """Vyrobí malé PDF s textem na každé stránce (jen ASCII – kvůli jednoduchému písmu)."""
    objekty = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    deti = []
    for text in stranky:
        obsah = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
        objekty.append(f"<< /Length {len(obsah)} >>\nstream\n{obsah.decode()}\nendstream")
        objekty.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                       f"/Resources << /Font << /F1 3 0 R >> >> /Contents {len(objekty)} 0 R >>")
        deti.append(f"{len(objekty)} 0 R")
    objekty[1] = f"<< /Type /Pages /Kids [{' '.join(deti)}] /Count {len(stranky)} >>"

    vystup = b"%PDF-1.4\n"
    pozice = []
    for i, objekt in enumerate(objekty, start=1):
        pozice.append(len(vystup))
        vystup += f"{i} 0 obj\n{objekt}\nendobj\n".encode()
    xref = len(vystup)
    vystup += f"xref\n0 {len(objekty) + 1}\n0000000000 65535 f \n".encode()
    vystup += "".join(f"{p:010d} 00000 n \n" for p in pozice).encode()
    vystup += f"trailer\n<< /Size {len(objekty) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return vystup


def vytvor_docx(odstavce):
    dokument = Document()
    for odstavec in odstavce:
        dokument.add_paragraph(odstavec)
    buffer = io.BytesIO()
    dokument.save(buffer)
    return buffer.getvalue()


# ---------- čtení souborů ----------

def test_txt_utf8():
    assert precti_soubor("poznamky.txt", "Žluťoučký kůň".encode("utf-8")) == [{"strana": None, "text": "Žluťoučký kůň"}]


def test_txt_ve_starem_kodovani():
    # starší české soubory z Windows bývají v kódování cp1250
    assert precti_soubor("stary.txt", "Příliš žluťoučký".encode("cp1250"))[0]["text"] == "Příliš žluťoučký"


def test_docx():
    strany = precti_soubor("ukol.docx", vytvor_docx(["První odstavec.", "Druhý odstavec."]))
    assert strany == [{"strana": None, "text": "První odstavec.\nDruhý odstavec."}]


def test_pdf_po_strankach():
    strany = precti_soubor("skripta.pdf", vytvor_pdf(["Prvni strana", "Druha strana"]))
    assert [s["strana"] for s in strany] == [1, 2]
    assert "Prvni strana" in strany[0]["text"]
    assert "Druha strana" in strany[1]["text"]


def test_velka_pismena_v_pripone():
    assert precti_soubor("POZNAMKY.TXT", b"ahoj")[0]["text"] == "ahoj"


def test_nepodporovany_typ():
    with pytest.raises(DokumentChyba, match="nepodporuji"):
        precti_soubor("obrazek.png", b"\x89PNG")


def test_pdf_bez_textu_je_cesky_vysvetleno():
    with pytest.raises(DokumentChyba, match="naskenovan"):
        precti_soubor("sken.pdf", vytvor_pdf([""]))


def test_poskozene_pdf():
    with pytest.raises(DokumentChyba):
        precti_soubor("rozbite.pdf", b"tohle neni pdf")


# ---------- ukládání a kontext (krátké dokumenty) ----------

def zadny_embed(texty):
    raise AssertionError("krátký dokument nesmí volat embedding")


def test_kratky_dokument_se_ulozi_cely(tmp_path):
    meta = pridej_dokument("konv-1", "ukol.txt", "Spočítej 2 + 2.".encode(), tmp_path, embed=zadny_embed)
    assert meta["nazev"] == "ukol.txt"
    assert meta["rezim"] == "cely"
    assert seznam_dokumentu("konv-1", tmp_path) == [meta]


def test_kontext_kratkeho_dokumentu_obsahuje_cely_text(tmp_path):
    pridej_dokument("konv-1", "ukol.txt", "Spočítej 2 + 2.".encode(), tmp_path, embed=zadny_embed)
    text, zdroje = kontext_dokumentu("konv-1", "Co mám udělat?", tmp_path, embed=zadny_embed)
    assert "ukol.txt" in text
    assert "Spočítej 2 + 2." in text
    assert zdroje == []


def test_bez_dokumentu_prazdny_kontext(tmp_path):
    assert kontext_dokumentu("konv-1", "Ahoj", tmp_path, embed=zadny_embed) == ("", [])


def test_dokumenty_jine_konverzace_nejsou_videt(tmp_path):
    pridej_dokument("konv-1", "ukol.txt", b"tajne", tmp_path, embed=zadny_embed)
    assert seznam_dokumentu("konv-2", tmp_path) == []


def test_smazani_dokumentu_a_cele_konverzace(tmp_path):
    prvni = pridej_dokument("konv-1", "a.txt", b"A", tmp_path, embed=zadny_embed)
    pridej_dokument("konv-1", "b.txt", b"B", tmp_path, embed=zadny_embed)
    smaz_dokument("konv-1", prvni["id"], tmp_path)
    assert [d["nazev"] for d in seznam_dokumentu("konv-1", tmp_path)] == ["b.txt"]
    smaz_vse("konv-1", tmp_path)
    assert seznam_dokumentu("konv-1", tmp_path) == []


def test_nebezpecne_id_konverzace(tmp_path):
    with pytest.raises(ValueError):
        pridej_dokument("../ven", "a.txt", b"A", tmp_path, embed=zadny_embed)


def test_pridej_kontext_doplni_posledni_zpravu():
    zpravy = [{"role": "user", "content": "Ahoj"}, {"role": "user", "content": "Co mám udělat?"}]
    nove = pridej_kontext(zpravy, "=== ukol.txt ===\nSpočítej 2 + 2.")
    assert "Spočítej 2 + 2." in nove[-1]["content"]
    assert "Co mám udělat?" in nove[-1]["content"]
    assert zpravy[-1]["content"] == "Co mám udělat?"  # původní se nezměnil
    assert pridej_kontext(zpravy, "") == zpravy


def test_hranice_kratkeho_dokumentu():
    assert MAX_ZNAKU_CELY == 8000


# ---------- 8b: dlouhé dokumenty ----------
from app.dokumenty import najdi_kousky, rozsekej


def test_rozsekej_velikost_a_prekryv():
    text = " ".join(f"slovo{i}" for i in range(600))  # ~4800 znaků
    kousky = rozsekej([{"strana": 3, "text": text}], velikost=800, prekryv=150)
    assert len(kousky) > 5
    assert all(len(k["text"]) <= 800 for k in kousky)
    assert all(k["strana"] == 3 for k in kousky)
    # konec jednoho kousku se opakuje na začátku dalšího (aby se věta nerozsekla bez kontextu)
    assert kousky[0]["text"][-50:].split()[-1] in kousky[1]["text"]
    # žádné slovo se neztratí
    assert all(f"slovo{i}" in " ".join(k["text"] for k in kousky) for i in range(600))


def test_rozsekej_nerozdeli_slovo():
    kousky = rozsekej([{"strana": None, "text": "abc " * 500}], velikost=100, prekryv=20)
    assert all(k["text"].split() and set(k["text"].split()) == {"abc"} for k in kousky)


def test_rozsekej_zachova_strany():
    kousky = rozsekej([{"strana": 1, "text": "Jedna."}, {"strana": 2, "text": "Dva."}])
    assert [(k["strana"], k["text"]) for k in kousky] == [(1, "Jedna."), (2, "Dva.")]


def test_najdi_kousky_podle_podobnosti():
    kousky = [{"text": "psi", "vektor": [1, 0]}, {"text": "kočky", "vektor": [0, 1]},
              {"text": "spíš psi", "vektor": [0.9, 0.3]}]
    nalezene = najdi_kousky([1, 0], kousky, pocet=2)
    assert [k["text"] for k in nalezene] == ["psi", "spíš psi"]


SLOVA = ["pes", "kočka", "auto"]


def falesny_embed(volani):
    """Otisk = kolikrát text obsahuje pes/kočka/auto (+ malé číslo, aby vektor nebyl nulový)."""
    def embed(texty):
        volani.append(list(texty))
        return [[t.lower().count(s) + 0.01 for s in SLOVA] for t in texty]
    return embed


def dlouhy_text():
    # odstavce delší než jeden kousek (800 znaků), ať jsou kousky „čisté“
    odstavce = ["Pes je věrné zvíře. Pes štěká. " * 40, "Kočka spí na gauči. Kočka přede. " * 40,
                "Auto jede po dálnici. Auto troubí. " * 40] * 5
    return "\n\n".join(odstavce)


def test_dlouhy_dokument_rezim_hledani(tmp_path):
    volani = []
    meta = pridej_dokument("konv-1", "skripta.txt", dlouhy_text().encode(), tmp_path, embed=falesny_embed(volani))
    assert meta["rezim"] == "hledani"
    assert sum(len(v) for v in volani) > 10        # otisky dostaly všechny kousky
    assert all(len(v) <= 32 for v in volani)       # po dávkách, ne všechno najednou


def test_kontext_dlouheho_obsahuje_jen_nalezene_kousky(tmp_path):
    embed = falesny_embed([])
    pridej_dokument("konv-1", "skripta.txt", dlouhy_text().encode(), tmp_path, embed=embed)
    text, zdroje = kontext_dokumentu("konv-1", "Co dělá kočka?", tmp_path, embed=embed)
    # kousek na hranici odstavců může chytit i kus věty o autu, ale převažovat musí kočka
    assert text.count("Kočka") > 5 * text.count("Auto")
    assert len(text) < 6000                        # jen pár kousků, ne celý dokument
    assert zdroje and all(z["nazev"] == "skripta.txt" for z in zdroje)


def test_zdroje_obsahuji_stranu_pdf(tmp_path):
    embed = falesny_embed([])
    stranky = ["pes " * 600, "kocka " * 600, "auto " * 600, "auto " * 600]  # ASCII kvůli PDF písmu
    pridej_dokument("konv-1", "kniha.pdf", vytvor_pdf(stranky), tmp_path, embed=embed)
    _, zdroje = kontext_dokumentu("konv-1", "kocka", tmp_path, embed=lambda t: [[0.01, 1, 0.01]] * len(t))
    assert {"nazev": "kniha.pdf", "strana": 2} in zdroje


def test_kratky_a_dlouhy_dohromady(tmp_path):
    embed = falesny_embed([])
    pridej_dokument("konv-1", "ukol.txt", "Odevzdat v pátek.".encode(), tmp_path, embed=embed)
    pridej_dokument("konv-1", "skripta.txt", dlouhy_text().encode(), tmp_path, embed=embed)
    text, _ = kontext_dokumentu("konv-1", "Co dělá pes?", tmp_path, embed=embed)
    assert "Odevzdat v pátek." in text
    assert "Pes" in text


def test_kratky_dokument_otisky_nepocita(tmp_path):
    volani = []
    pridej_dokument("konv-1", "ukol.txt", b"kratky", tmp_path, embed=falesny_embed(volani))
    kontext_dokumentu("konv-1", "otazka", tmp_path, embed=falesny_embed(volani))
    assert volani == []

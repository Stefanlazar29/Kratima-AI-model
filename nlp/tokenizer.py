#!/usr/bin/env python3
"""Tokenizer NLP Diez v1.0 — română și engleză.

Stefan: „Acest model nu are fisiere NLP.” + „Si cu limba engleza.”

Normalizare: minuscule, diacritice românești unificate (ş/ș -> s,
ţ/ț -> t, ă/â -> a, î -> i) pentru potrivire, dar forma cu diacritice
se păstrează în tokenii „bruti”. Tokenii de cod (nume_cu_liniuță,
camelCase, numere, URL-uri) rămân întregi.
Doar librărie standard.
"""
import os, re, unicodedata

AICI = os.path.dirname(os.path.abspath(__file__))

_TOKEN = re.compile(
    r"https?://[^\s]+"
    r"|[A-Za-zĂÂÎȘŞȚŢăâîșşțţ]+(?:[_-][A-Za-z0-9]+)*"
    r"|\d+(?:[.,]\d+)?"
    r"|[^\sA-Za-z0-9ĂÂÎȘŞȚŢăâîșşțţ]")


def _incarca_stopwords(limba):
    cale = os.path.join(AICI, f"stopwords_{limba}.txt")
    try:
        return set(open(cale, encoding="utf-8").read().split())
    except OSError:
        return set()


STOPWORDS = {"ro": _incarca_stopwords("ro"), "en": _incarca_stopwords("en")}


def fara_diacritice(text):
    s = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in s if not unicodedata.combining(c))


def normalizeaza(text):
    """Minuscule + fără diacritice + spații curate. Pentru potrivire."""
    return " ".join(fara_diacritice((text or "").lower()).split())


def tokeni_bruti(text):
    return _TOKEN.findall(text or "")


def tokenizeaza(text, limba=None, scoate_stopwords=True):
    """Tokeni normalizați (fără diacritice), fără punctuație.

    limba: 'ro'/'en'/None (None = scoate stopwords din ambele limbi).
    Tokenii de cod cu _ sau - rămân întregi și nu sunt stopwords.
    """
    rezultat = []
    stop = (STOPWORDS.get(limba, set()) if limba
            else STOPWORDS["ro"] | STOPWORDS["en"])
    for brut in tokeni_bruti(text):
        t = normalizeaza(brut)
        if not t or not any(c.isalnum() for c in t):
            continue
        if t.startswith("http"):
            rezultat.append("url")
            continue
        if scoate_stopwords and t in stop and "_" not in t and "-" not in t:
            continue
        rezultat.append(t)
    return rezultat


# Semne de limbă: cuvinte funcționale frecvente + diacritice RO.
_SEMNE_RO = set("si cu fara pentru cum ce scrie explica invata "
                "fisierele glasul neume partitura multumesc te rog "
                "vreau poti da-mi arata spune unde cand de ce".split())
_SEMNE_EN = set("the and with without for how what write explain teach "
                "files please thank want can you show tell where when "
                "why make create give me".split())


def detecteaza_limba(text):
    """'ro' sau 'en', cu încredere 0..1. Diacriticele RO decid tare."""
    brut = text or ""
    scor_ro = scor_en = 0.0
    if any(c in brut for c in "ăâîșşțţĂÂÎȘŞȚŢ"):
        scor_ro += 3.0
    cuvinte = [normalizeaza(t) for t in tokeni_bruti(brut)]
    for c in cuvinte:
        if c in _SEMNE_RO:
            scor_ro += 1.0
        if c in _SEMNE_EN:
            scor_en += 1.0
        if c in STOPWORDS["ro"]:
            scor_ro += 0.3
        if c in STOPWORDS["en"]:
            scor_en += 0.3
    total = scor_ro + scor_en
    if total == 0:
        return {"limba": "ro", "incredere": 0.5,
                "motiv": "fără semne de limbă; implicit română"}
    limba = "ro" if scor_ro >= scor_en else "en"
    return {"limba": limba,
            "incredere": round(max(scor_ro, scor_en) / total, 3),
            "motiv": f"semne RO {scor_ro:.1f} vs EN {scor_en:.1f}"}

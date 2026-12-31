#!/usr/bin/env python3
"""Analiză de sentiment pe lexicon, RO + EN — implementare originală.

Temă după https://github.com/susanli2016/NLP-with-Python
(sentiment_analysis, TextBlob; fără licență — lexicon propriu mic).
Folosit în sheet ca semnal: cerere mulțumită / nemulțumită / neutră.
"""
from .tokenizer import normalizeaza, tokenizeaza

POZITIV = {
 "ro": set("bun buna bine frumos frumoasa multumesc multumim excelent "
           "perfect grozav minunat reusit corect clar ajutor drag "
           "felicitari bravo multumit incantat".split()),
 "en": set("good great excellent perfect wonderful beautiful thanks "
           "thank correct clear helpful happy pleased amazing love "
           "congratulations nice awesome".split())}
NEGATIV = {
 "ro": set("rau rea prost gresit greseala defect eroare picat pica "
           "nu merge stricat urat greu confuz nemultumit suparat "
           "dezamagit lent blocat lipseste".split()),
 "en": set("bad wrong error bug broken fails failed ugly hard "
           "confusing unhappy angry disappointed slow stuck missing "
           "terrible awful hate".split())}
_NEGATIE = {"nu", "nici", "fara", "not", "no", "never", "without"}


def analizeaza(text, limba="ro"):
    tokeni = [normalizeaza(t) for t in tokenizeaza(
        text, limba=limba, scoate_stopwords=False)]
    poz = neg = 0
    for i, t in enumerate(tokeni):
        semn = -1 if i and tokeni[i - 1] in _NEGATIE else 1
        if t in POZITIV.get(limba, set()):
            poz += semn
        elif t in NEGATIV.get(limba, set()):
            neg += semn
    scor = poz - neg
    eticheta = ("pozitiv" if scor > 0 else
                "negativ" if scor < 0 else "neutru")
    return {"sentiment": eticheta, "scor": scor,
            "pozitive": poz, "negative": neg}

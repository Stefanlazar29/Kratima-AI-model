#!/usr/bin/env python3
"""TF-IDF + Bag-of-Words, implementare originală (librărie standard).

Temă după https://github.com/susanli2016/NLP-with-Python
(BOW_TFIDF, Cleaning Text; fără licență — cod original, nimic copiat).
Trăsături: rădăcini de cuvinte + bigrame de rădăcini.
"""
import math
from collections import Counter

from .stemmer import radacini
from .tokenizer import tokenizeaza


def trasaturi(text, limba=None):
    tokeni = tokenizeaza(text, limba=limba)
    rad = radacini(tokeni, limba or "ro")
    bigrame = [f"{a} {b}" for a, b in zip(rad, rad[1:])]
    return rad + bigrame


class Tfidf:
    def __init__(self, vocabular=None):
        self.vocabular = vocabular or {}
        self.idf = {}

    def invata(self, texte, limbi=None, max_vocabular=1200):
        limbi = limbi or [None] * len(texte)
        df = Counter()
        for text, limba in zip(texte, limbi):
            df.update(set(trasaturi(text, limba)))
        alese = [t for t, _ in df.most_common(max_vocabular)]
        self.vocabular = {t: i for i, t in enumerate(sorted(alese))}
        n = max(len(texte), 1)
        self.idf = {t: round(math.log((1 + n) / (1 + df[t])) + 1.0, 6)
                    for t in self.vocabular}
        return self

    def vector(self, text, limba=None):
        """Dict {trasatura: greutate tf-idf normalizată}."""
        numar = Counter(t for t in trasaturi(text, limba)
                        if t in self.vocabular)
        vec = {t: (1.0 + math.log(c)) * self.idf.get(t, 1.0)
               for t, c in numar.items()}
        norma = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {t: v / norma for t, v in vec.items()}

    def salveaza(self):
        return {"vocabular": self.vocabular, "idf": self.idf}

    @classmethod
    def incarca(cls, date):
        o = cls(date.get("vocabular", {}))
        o.idf = date.get("idf", {})
        return o

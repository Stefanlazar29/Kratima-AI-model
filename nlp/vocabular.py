#!/usr/bin/env python3
"""Vocabular NLP Diez — construit din corpusul verificat + curriculum.

Vocabular general RO+EN (rădăcini, frecvențe), fără date personale:
intră doar cererile-exemplu, enunțurile șabloanelor și lecțiile.
"""
import json, os
from collections import Counter

from .stemmer import radacini
from .tokenizer import tokenizeaza

AICI = os.path.dirname(os.path.abspath(__file__))


def construieste(texte, limbi=None, max_cuvinte=1500):
    limbi = limbi or [None] * len(texte)
    frecventa, documente = Counter(), Counter()
    for text, limba in zip(texte, limbi):
        rad = radacini(tokenizeaza(text, limba=limba), limba or "ro")
        frecventa.update(rad)
        documente.update(set(rad))
    alese = [c for c, _ in frecventa.most_common(max_cuvinte)]
    return {"cuvinte": {c: i for i, c in enumerate(sorted(alese))},
            "frecventa": {c: frecventa[c] for c in alese},
            "documente": {c: documente[c] for c in alese},
            "total_texte": len(texte),
            "limbi": ["ro", "en"]}


def salveaza(vocabular, cale=None):
    cale = cale or os.path.join(AICI, "vocabular.json")
    with open(cale, "w", encoding="utf-8") as f:
        json.dump(vocabular, f, ensure_ascii=False, sort_keys=True)
    return cale


def incarca(cale=None):
    cale = cale or os.path.join(AICI, "vocabular.json")
    if not os.path.exists(cale):
        return {"cuvinte": {}, "frecventa": {}, "documente": {}}
    return json.load(open(cale, encoding="utf-8"))

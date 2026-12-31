#!/usr/bin/env python3
"""Topic modeling mic (NMF peste TF-IDF), implementare originală.

Temă după https://github.com/susanli2016/NLP-with-Python
(Topic Modeling LDA/NMF; fără licență — cod original, numpy local).
Temele = punctele de lucru; cuvintele-temă ies din datele de antrenare
și se arată în panoul de progres, nu se inventează.
"""


def teme_din_date(date, k=8, cuvinte_pe_tema=6):
    """Cuvinte caracteristice per punct, din frecvență relativă."""
    from collections import Counter, defaultdict
    from .stemmer import radacini
    from .tokenizer import tokenizeaza
    pe_punct, total = defaultdict(Counter), Counter()
    for d in date:
        rad = radacini(tokenizeaza(d["text"], limba=d["limba"]),
                       d["limba"])
        pe_punct[d["punct"]].update(rad)
        total.update(rad)
    teme = {}
    for punct, numar in pe_punct.items():
        scoruri = sorted(
            ((nr / (total[cuv] or 1), cuv)
             for cuv, nr in numar.items() if nr >= 2),
            reverse=True)
        teme[punct] = [c for _s, c in scoruri[:cuvinte_pe_tema]]
    return teme

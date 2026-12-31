#!/usr/bin/env python3
"""Clasificator NLP de intenție/punct de lucru + limbă — RO și EN.

Naive Bayes multinomial peste trăsături TF-IDF (rădăcini + bigrame),
implementare originală. Temă după
https://github.com/susanli2016/NLP-with-Python (Text Classification,
BOW_TFIDF; fără licență — cod original, nimic copiat).
Modelul salvat: nlp/model_nlp.json (greutăți, fără date personale).
"""
import json, math, os
from collections import Counter, defaultdict

from .tfidf import Tfidf, trasaturi
from .tokenizer import detecteaza_limba, normalizeaza

AICI = os.path.dirname(os.path.abspath(__file__))

# Intenția de acțiune, din verbul cererii (RO+EN).
_INTENTII = [
    ("intretinere", ("intretinere", "maintenance", "patch", "commit",
                     "repara", "fix the", "imbunatat")),
    ("invata", ("invata", "teach", "lectie", "lesson", "exercitiu",
                "exercise", "cum se compune", "how is", "how do i sing")),
    ("cauta", ("cauta", "search", "gaseste pe web", "find on the web",
               "pe internet", "online")),
    ("analizeaza", ("analizeaza", "analyze", "analyse", "statistici",
                    "statistics", "verifica", "check")),
    ("explica", ("explica", "explain", "ce este", "what is", "ce e",
                 "cum functioneaza", "how does", "de ce", "why")),
    ("scrie", ("scrie", "write", "genereaza", "generate", "creeaza",
               "create", "implementeaza", "implement", "fa ", "make",
               "redacteaza", "draft", "rezuma", "summarize")),
]


def intentie_din_verb(text):
    t = normalizeaza(text)
    for intentie, semne in _INTENTII:
        if any(s in t for s in semne):
            return intentie
    return "scrie"


class ClasificatorNLP:
    def __init__(self, model=None):
        self.model = model or {}
        self.tfidf = Tfidf.incarca(self.model.get("tfidf", {}))

    def invata(self, date, alpha=0.1):
        texte = [d["text"] for d in date]
        limbi = [d["limba"] for d in date]
        self.tfidf = Tfidf().invata(texte, limbi)
        clase = sorted({d["punct"] for d in date})
        numar_clasa = Counter(d["punct"] for d in date)
        greutati = {c: defaultdict(float) for c in clase}
        total_clasa = Counter()
        for d in date:
            for tras, greutate in self.tfidf.vector(
                    d["text"], d["limba"]).items():
                greutati[d["punct"]][tras] += greutate
                total_clasa[d["punct"]] += greutate
        vocab = len(self.tfidf.vocabular) or 1
        self.model = {
            "clase": clase,
            "prior": {c: round(math.log(numar_clasa[c] / len(date)), 6)
                      for c in clase},
            "log_prob": {
                c: {t: round(math.log((greutati[c][t] + alpha) /
                                      (total_clasa[c] + alpha * vocab)), 6)
                    for t in greutati[c]} for c in clase},
            "log_prob_necunoscut": {
                c: round(math.log(alpha /
                                  (total_clasa[c] + alpha * vocab)), 6)
                for c in clase},
            "tfidf": self.tfidf.salveaza(),
            "exemple_antrenare": len(date),
            "limbi": ["ro", "en"],
        }
        return self

    def prezice(self, text, limba=None):
        if not self.model.get("clase"):
            return {"punct": "cod", "incredere": 0.0, "top": []}
        vec = self.tfidf.vector(text, limba)
        scoruri = {}
        for clasa in self.model["clase"]:
            lp = self.model["log_prob"].get(clasa, {})
            necunoscut = self.model["log_prob_necunoscut"][clasa]
            scoruri[clasa] = self.model["prior"][clasa] + sum(
                g * lp.get(t, necunoscut) for t, g in vec.items())
        maxim = max(scoruri.values())
        exp = {c: math.exp(s - maxim) for c, s in scoruri.items()}
        suma = sum(exp.values()) or 1.0
        top = sorted(((round(v / suma, 4), c) for c, v in exp.items()),
                     reverse=True)
        return {"punct": top[0][1], "incredere": top[0][0],
                "top": [{"punct": c, "probabilitate": p}
                        for p, c in top[:3]]}

    def salveaza(self, cale=None):
        cale = cale or os.path.join(AICI, "model_nlp.json")
        with open(cale, "w", encoding="utf-8") as f:
            json.dump(self.model, f, ensure_ascii=False, sort_keys=True)
        return cale

    @classmethod
    def incarca(cls, cale=None):
        cale = cale or os.path.join(AICI, "model_nlp.json")
        if not os.path.exists(cale):
            return cls()
        return cls(json.load(open(cale, encoding="utf-8")))


def analizeaza(text, clasificator=None):
    """Analiza NLP completă a unei cereri: limbă, intenție, punct."""
    from .sentiment import analizeaza as sentiment
    from .stemmer import radacini
    from .tokenizer import tokenizeaza
    limba = detecteaza_limba(text)
    clf = clasificator or ClasificatorNLP.incarca()
    prezicere = clf.prezice(text, limba["limba"])
    tokeni = tokenizeaza(text, limba=limba["limba"])
    return {
        "limba": limba["limba"],
        "limba_incredere": limba["incredere"],
        "intentie": intentie_din_verb(text),
        "punct": prezicere["punct"],
        "punct_incredere": prezicere["incredere"],
        "top": prezicere["top"],
        "tokeni": tokeni,
        "radacini": radacini(tokeni, limba["limba"]),
        "sentiment": sentiment(text, limba["limba"]),
    }

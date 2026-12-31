"""Fișierele NLP ale lui Diez v1.0 — română și engleză.

Stefan: „Acest model nu are fisiere NLP.” + „Si cu limba engleza.”
Sursă de teme: https://github.com/susanli2016/NLP-with-Python
(fără fișier de licență — implementări originale, niciun cod copiat).

- tokenizer.py   tokenizare RO/EN, diacritice, detectarea limbii
- stopwords_*.txt stopwords română / engleză
- stemmer.py     rădăcini/lematizare simplă pe reguli RO/EN
- vocabular.py + vocabular.json   vocabular din corpusul verificat
- tfidf.py       Bag-of-Words + TF-IDF (rădăcini + bigrame)
- embeddings.py + embeddings.json embeddings mici, antrenate local
- clasificator.py + model_nlp.json intenție/punct de lucru RO/EN
- sentiment.py   sentiment pe lexicon RO/EN
- teme.py        topic modeling (cuvinte-temă per punct de lucru)
- date_nlp.py    date antrenare/test fără scurgere
- antreneaza.py  reconstruiește tot + rezultate-nlp.json
"""
from .clasificator import ClasificatorNLP, analizeaza, intentie_din_verb
from .tokenizer import detecteaza_limba, normalizeaza, tokenizeaza

__all__ = ["ClasificatorNLP", "analizeaza", "intentie_din_verb",
           "detecteaza_limba", "normalizeaza", "tokenizeaza"]

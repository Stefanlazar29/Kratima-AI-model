#!/usr/bin/env python3
"""Embeddings mici, antrenate local pe corpus (fără descărcări).

Temă după https://github.com/susanli2016/NLP-with-Python (Word2vec,
Latent Semantic Analysis; fără licență — implementare originală):
co-ocurență în fereastră -> PPMI -> SVD trunchiat (dim 32), RO+EN în
același spațiu. numpy dacă există; altfel proiecție aleatorie cu
sămânță fixă peste rândurile PPMI (tot determinist, tot local).
"""
import hashlib, json, math, os
from collections import Counter

from .stemmer import radacini
from .tokenizer import tokenizeaza

AICI = os.path.dirname(os.path.abspath(__file__))
DIM = 32


def _secvente(texte, limbi):
    return [radacini(tokenizeaza(t, limba=l), l or "ro")
            for t, l in zip(texte, limbi)]


def antreneaza(texte, limbi=None, dim=DIM, fereastra=4, max_cuvinte=600):
    limbi = limbi or [None] * len(texte)
    secvente = _secvente(texte, limbi)
    frecventa = Counter(c for s in secvente for c in s)
    cuvinte = [c for c, _ in frecventa.most_common(max_cuvinte)]
    index = {c: i for i, c in enumerate(cuvinte)}
    n = len(cuvinte)
    cooc = [[0.0] * n for _ in range(n)]
    total = 0
    for s in secvente:
        ids = [index[c] for c in s if c in index]
        for i, a in enumerate(ids):
            for b in ids[max(0, i - fereastra):i + fereastra + 1]:
                if a != b:
                    cooc[a][b] += 1.0
                    total += 1
    randuri = [sum(r) or 1.0 for r in cooc]
    ppmi = [[max(0.0, math.log((cooc[i][j] * total) /
                               (randuri[i] * randuri[j]))) if cooc[i][j]
             else 0.0 for j in range(n)] for i in range(n)]
    vectori = _svd(ppmi, dim)
    return {"dim": dim, "cuvinte": cuvinte,
            "vectori": {c: [round(float(x), 4) for x in vectori[i]]
                        for i, c in enumerate(cuvinte)},
            "metoda": "co-ocurenta -> PPMI -> SVD trunchiat, local",
            "texte_antrenare": len(texte)}


def _svd(matrice, dim):
    try:
        import numpy as np
        m = np.array(matrice, dtype=float)
        u, s, _vt = np.linalg.svd(m, full_matrices=False)
        k = min(dim, u.shape[1])
        vec = u[:, :k] * np.sqrt(s[:k])
        if k < dim:
            vec = np.hstack([vec, np.zeros((vec.shape[0], dim - k))])
        norme = np.linalg.norm(vec, axis=1, keepdims=True)
        norme[norme == 0] = 1.0
        return (vec / norme).tolist()
    except Exception:
        # Proiecție deterministă din hash, fără numpy.
        rezultat = []
        for i, rand in enumerate(matrice):
            vec = [0.0] * dim
            for j, valoare in enumerate(rand):
                if valoare:
                    h = int(hashlib.sha256(f"{j}".encode()).hexdigest(), 16)
                    for d in range(dim):
                        vec[d] += valoare * (((h >> (d % 32)) & 1) * 2 - 1)
            norma = math.sqrt(sum(x * x for x in vec)) or 1.0
            rezultat.append([x / norma for x in vec])
        return rezultat


def salveaza(model, cale=None):
    cale = cale or os.path.join(AICI, "embeddings.json")
    with open(cale, "w", encoding="utf-8") as f:
        json.dump(model, f, ensure_ascii=False, sort_keys=True)
    return cale


def incarca(cale=None):
    cale = cale or os.path.join(AICI, "embeddings.json")
    if not os.path.exists(cale):
        return {"dim": DIM, "cuvinte": [], "vectori": {}}
    return json.load(open(cale, encoding="utf-8"))


def similaritate(model, a, b):
    va, vb = model["vectori"].get(a), model["vectori"].get(b)
    if not va or not vb:
        return 0.0
    return round(sum(x * y for x, y in zip(va, vb)), 4)


def vecini(model, cuvant, k=5):
    scoruri = sorted(((similaritate(model, cuvant, c), c)
                      for c in model["vectori"] if c != cuvant),
                     reverse=True)
    return [{"cuvant": c, "similaritate": s} for s, c in scoruri[:k]
            if s > 0]

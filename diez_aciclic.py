#!/usr/bin/env python3
"""Diez Aciclic — modelul principal de gândire FĂRĂ BUCLE.

Arhitectură DAG feed-forward, pași în ordine fixă, fără recurență și fără
reveniri: fiecare pas primește doar ieșirile pașilor anteriori.

  Pas 1  Codare:      tensor 64 octeți -> rol, bază, familie, trăsături
  Pas 2  Poartă rol:  embedding rol (18 -> 24)
  Pas 3  Semn:        embedding familie+bază (hash 512 -> 32)
  Pas 4  Context:     trăsături numerice + interacțiuni (rol×familie, bază×rol)
  Pas 5  Fuziune:     concatenare -> strat ascuns tanh 96
  Pas 6  Decizie:     softmax pe poziții

Niciun pas nu se alimentează pe sine; nu există stare ascunsă purtată între
exemple (spre deosebire de GRU/RNN/Markov, păstrate doar ca comparație).
Antrenare numpy pe CPU, ponderi pe clase contra colapsului pe clasa 'baza'.
"""
import time
import numpy as np

RNG = np.random.default_rng(20261230)


def _hash2(a, b, spatiu):
    return (a.astype(np.int64) * 1000003 + b.astype(np.int64) * 9176) % spatiu


def codare(rec):
    rol = rec[:, 9].astype(int)
    baza = rec[:, 10].astype(int) | (rec[:, 11].astype(int) << 8)
    fam = rec[:, 12].astype(int) | (rec[:, 13].astype(int) << 8)
    num = rec[:, 16:64].astype(np.float64) / 255.0
    extra = np.stack([rec[:, 8] / 255.0, rec[:, 14] / 12.0], axis=1)
    inter1 = _hash2(rol, fam, 256)    # rol × familie
    inter2 = _hash2(baza, rol, 256)   # bază × rol
    def oh(v, n):
        m = np.zeros((len(v), n)); m[np.arange(len(v)), v] = 1.0; return m
    X = np.concatenate([oh(inter1, 256), oh(inter2, 256), num, extra], axis=1)
    return rol, fam % 512, baza % 512, X


class DiezAciclic:
    """DAG: codare -> porți embedding -> fuziune -> decizie. Fără bucle."""

    def __init__(self, C, d_rol=24, d_semn=32, H=96):
        self.C, self.H = C, H
        self.E_rol = RNG.normal(0, 0.3, (18, d_rol))
        self.E_fam = RNG.normal(0, 0.3, (512, d_semn))
        self.E_baza = RNG.normal(0, 0.3, (512, d_semn))
        D = d_rol + 2 * d_semn + 256 + 256 + 48 + 2
        self.W1 = RNG.normal(0, np.sqrt(2 / D), (D, H)); self.b1 = np.zeros(H)
        self.W2 = RNG.normal(0, np.sqrt(2 / H), (H, C)); self.b2 = np.zeros(C)
        self.params = [self.E_rol, self.E_fam, self.E_baza,
                       self.W1, self.b1, self.W2, self.b2]

    def _fwd(self, rol, fam, baza, X):
        feat = np.concatenate([self.E_rol[rol], self.E_fam[fam],
                               self.E_baza[baza], X], axis=1)
        h = np.tanh(feat @ self.W1 + self.b1)
        z = h @ self.W2 + self.b2
        return feat, h, z

    def prezice_probs(self, rec):
        rol, fam, baza, X = codare(rec)
        z = self._fwd(rol, fam, baza, X)[2]
        z = z - z.max(1, keepdims=True); e = np.exp(z)
        return e / e.sum(1, keepdims=True)

    def antreneaza(self, rec, y, epoci=55, lr=0.01):
        rol, fam, baza, X = codare(rec)
        contor = np.bincount(y, minlength=self.C).astype(float)
        ponderi = np.where(contor > 0, len(y) / (self.C * np.maximum(contor, 1)), 0)
        ponderi = np.clip(ponderi, 0.5, 2.0)
        m = [np.zeros_like(p) for p in self.params]
        v = [np.zeros_like(p) for p in self.params]; pas = 0
        for ep in range(epoci):
            perm = RNG.permutation(len(y))
            for i in range(0, len(y), 256):
                idx = perm[i:i+256]; pas += 1
                feat, h, z = self._fwd(rol[idx], fam[idx], baza[idx], X[idx])
                zz = z - z.max(1, keepdims=True); e = np.exp(zz)
                g = e / e.sum(1, keepdims=True)
                g[np.arange(len(idx)), y[idx]] -= 1
                g *= ponderi[y[idx]][:, None] / len(idx)
                gW2 = h.T @ g + 1e-4 * self.W2; gb2 = g.sum(0)
                gh = (g @ self.W2.T) * (1 - h ** 2)
                gW1 = feat.T @ gh + 1e-4 * self.W1; gb1 = gh.sum(0)
                gfeat = gh @ self.W1.T
                gE_rol = np.zeros_like(self.E_rol)
                np.add.at(gE_rol, rol[idx], gfeat[:, :24])
                gE_fam = np.zeros_like(self.E_fam)
                np.add.at(gE_fam, fam[idx], gfeat[:, 24:56])
                gE_baza = np.zeros_like(self.E_baza)
                np.add.at(gE_baza, baza[idx], gfeat[:, 56:88])
                grads = [gE_rol, gE_fam, gE_baza, gW1, gb1, gW2, gb2]
                for j, (p, gr) in enumerate(zip(self.params, grads)):
                    m[j] = 0.9 * m[j] + 0.1 * gr
                    v[j] = 0.999 * v[j] + 0.001 * gr ** 2
                    p -= lr * (m[j] / (1 - 0.9 ** pas)) / (
                        np.sqrt(v[j] / (1 - 0.999 ** pas)) + 1e-8)
        return self

    @property
    def parametri(self):
        return int(sum(p.size for p in self.params))


def ruleaza(rec_tr, y_tr, rec_te, y_te, C):
    t0 = time.time()
    model = DiezAciclic(C).antreneaza(rec_tr, y_tr)
    probs = model.prezice_probs(rec_te)
    return model, probs, round(time.time() - t0, 2)

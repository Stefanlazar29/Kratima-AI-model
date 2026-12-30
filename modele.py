#!/usr/bin/env python3
"""Modele de gândire Diez, rulate pe CPU doar cu numpy, pe aceiași tensori de
64 de octeți și același test neatins (sarcina: poziția părții în grup)."""
import time
import numpy as np

RNG = np.random.default_rng(20261230)


def trasaturi(rec: np.ndarray):
    """Decodare înregistrări uint8[N,64] -> matrice numerică + coduri categoriale."""
    rol = rec[:, 9].astype(int)
    baza = (rec[:, 10].astype(int) | (rec[:, 11].astype(int) << 8)) % 32
    fam = (rec[:, 12].astype(int) | (rec[:, 13].astype(int) << 8)) % 32
    num = rec[:, 16:64].astype(np.float64) / 255.0
    extra = np.stack([rec[:, 8] / 255.0, rec[:, 14] / 12.0], axis=1)
    def oh(v, n):
        m = np.zeros((len(v), n)); m[np.arange(len(v)), v] = 1.0; return m
    X = np.concatenate([oh(rol, 18), oh(baza, 32), oh(fam, 32), num, extra], axis=1)
    return X, rol, baza, fam, num


def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z); return e / e.sum(axis=1, keepdims=True)


def metrici(probs, y, masca_nonbaza):
    pred = probs.argmax(axis=1)
    top3 = np.argsort(-probs, axis=1)[:, :3]
    return {
        "acuratete_toate": round(float((pred == y).mean()), 4),
        "acuratete_nonbaza": round(float((pred[masca_nonbaza] == y[masca_nonbaza]).mean()), 4),
        "top3_toate": round(float(np.any(top3 == y[:, None], axis=1).mean()), 4),
    }


class Rezultat:
    def __init__(self, nume, descriere, probs, parametri, secunde):
        self.nume, self.descriere, self.probs = nume, descriere, probs
        self.parametri, self.secunde = int(parametri), round(float(secunde), 2)


def _majoritar_chei(chei_tr, y_tr, chei_te, C, alpha=0.5):
    tabel = {}
    for k, y in zip(chei_tr, y_tr):
        tabel.setdefault(k, np.full(C, alpha))[y] += 1
    global_ = np.full(C, alpha); np.add.at(global_, y_tr, 1)
    return np.stack([tabel.get(k, global_) / tabel.get(k, global_).sum() for k in chei_te]), len(tabel) * C


def reguli_diez(tr, te, y_tr, C):
    """Reguli presetate Diez pe rol (fără învățare), cu rezervă majoritară."""
    t0 = time.time()
    # indici POZITII: 0 baza,1 deasupra,2 dedesubt,3 stanga,4 dreapta,
    # 5 stanga-deasupra,9 conectat-dedesubt,11 nespecificat
    regula_rol = {0: 0, 1: 1, 2: 1, 3: 1, 4: 2, 5: 11, 6: 2, 7: 3, 8: 4,
                  9: 11, 10: 5, 11: 1, 12: 1, 13: 1, 14: 1, 15: 9, 16: 1}
    probs = np.full((len(te[1]), C), 0.01)
    for i, rol in enumerate(te[1]):
        probs[i, regula_rol.get(int(rol), 11)] = 0.9
    return Rezultat("01-reguli-diez", "Reguli presetate pe rol, fără antrenare",
                    probs / probs.sum(1, keepdims=True), len(regula_rol), time.time() - t0)


def majoritar_familie(tr, te, y_tr, C):
    t0 = time.time()
    chei_tr = list(zip(tr[1].tolist(), (tr[3] * 7 % 64).tolist()))
    chei_te = list(zip(te[1].tolist(), (te[3] * 7 % 64).tolist()))
    probs, par = _majoritar_chei(chei_tr, y_tr, chei_te, C)
    return Rezultat("02-majoritar-rol-familie", "Majoritar condiționat (rol, familie semn)",
                    probs, par, time.time() - t0)


def markov_ngram(tr, te, y_tr, C):
    t0 = time.time()
    p1, par1 = _majoritar_chei(list(zip(tr[2].tolist(), tr[1].tolist())), y_tr,
                               list(zip(te[2].tolist(), te[1].tolist())), C, 0.3)
    p2, par2 = _majoritar_chei(tr[1].tolist(), y_tr, te[1].tolist(), C, 0.3)
    return Rezultat("03-markov-context", "Markov: P(poziție | bază, rol) interpolat cu P(poziție | rol)",
                    0.7 * p1 + 0.3 * p2, par1 + par2, time.time() - t0)


def naive_bayes(tr, te, y_tr, C):
    t0 = time.time()
    prior = np.full(C, 0.5); np.add.at(prior, y_tr, 1); prior /= prior.sum()
    logp = np.tile(np.log(prior), (len(te[1]), 1))
    par = C
    for col_tr, col_te, n in ((tr[1], te[1], 18), (tr[2], te[2], 32), (tr[3], te[3], 32)):
        tabel = np.full((n, C), 0.5)
        np.add.at(tabel, (col_tr, y_tr), 1)
        tabel /= tabel.sum(axis=0, keepdims=True)
        logp += np.log(tabel[col_te]); par += n * C
    mu = np.zeros((C, 48)); var = np.ones((C, 48))
    for c in range(C):
        m = y_tr == c
        if m.sum() > 1:
            mu[c] = tr[4][m].mean(0); var[c] = tr[4][m].var(0) + 1e-3
    for c in range(C):
        logp[:, c] += (-0.5 * ((te[4] - mu[c]) ** 2 / var[c] + np.log(var[c])).sum(1))
    return Rezultat("04-naive-bayes", "Naive Bayes categorial + gaussian pe trăsături",
                    softmax(logp), par + 2 * C * 48, time.time() - t0)


def knn(tr, te, y_tr, C, k=15):
    t0 = time.time()
    Xtr, Xte = tr[0], te[0]
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-9
    A, B = (Xtr - mu) / sd, (Xte - mu) / sd
    probs = np.zeros((len(B), C))
    for i in range(0, len(B), 256):
        d = ((B[i:i+256, None, :] - A[None, :, :]) ** 2).sum(2)
        idx = np.argpartition(d, k, axis=1)[:, :k]
        for j, vecini in enumerate(idx):
            np.add.at(probs[i + j], y_tr[vecini], 1.0)
    probs += 0.1
    return Rezultat("05-knn-regasire", f"kNN k={k} pe tensorul decodat (regăsire de cazuri)",
                    probs / probs.sum(1, keepdims=True), len(A) * A.shape[1], time.time() - t0)


def _antrenare_liniara(X, y, C, epoci=60, lr=0.5, l2=1e-4, hinge=False):
    W = np.zeros((X.shape[1], C)); b = np.zeros(C)
    Wmed = np.zeros_like(W); bmed = np.zeros_like(b); pasi = 0
    for ep in range(epoci):
        perm = RNG.permutation(len(X))
        for i in range(0, len(X), 256):
            idx = perm[i:i+256]; xb, yb = X[idx], y[idx]
            z = xb @ W + b
            if hinge:
                marja = z[np.arange(len(idx)), yb][:, None] - z + 1.0
                marja[np.arange(len(idx)), yb] = 0
                activ = marja > 0
                g = activ.astype(float); g[np.arange(len(idx)), yb] = -activ.sum(1)
                g /= len(idx)
            else:
                g = softmax(z); g[np.arange(len(idx)), yb] -= 1; g /= len(idx)
            W -= lr * (xb.T @ g + l2 * W); b -= lr * g.sum(0); pasi += 1
            if hinge:
                Wmed += W; bmed += b
    if hinge:
        return Wmed / pasi, bmed / pasi
    return W, b


def regresie_logistica(tr, te, y_tr, C):
    t0 = time.time(); W, b = _antrenare_liniara(tr[0], y_tr, C)
    return Rezultat("06-regresie-logistica", "Softmax liniar, gradient pe loturi",
                    softmax(te[0] @ W + b), W.size + b.size, time.time() - t0)


def perceptron(tr, te, y_tr, C):
    t0 = time.time(); W, b = _antrenare_liniara(tr[0], y_tr, C, epoci=40, lr=0.2, hinge=True)
    return Rezultat("07-perceptron-mediu", "Perceptron multiclasă mediat (marjă hinge)",
                    softmax(te[0] @ W + b), W.size + b.size, time.time() - t0)


def mlp(tr, te, y_tr, C, H=64, epoci=45):
    t0 = time.time(); X, y = tr[0], y_tr; D = X.shape[1]
    W1 = RNG.normal(0, np.sqrt(2 / D), (D, H)); b1 = np.zeros(H)
    W2 = RNG.normal(0, np.sqrt(2 / H), (H, C)); b2 = np.zeros(C)
    params = [W1, b1, W2, b2]
    m = [np.zeros_like(p) for p in params]; v = [np.zeros_like(p) for p in params]; pas = 0
    for ep in range(epoci):
        perm = RNG.permutation(len(X))
        for i in range(0, len(X), 256):
            idx = perm[i:i+256]; xb, yb = X[idx], y[idx]; pas += 1
            h = np.tanh(xb @ W1 + b1); z = h @ W2 + b2
            g = softmax(z); g[np.arange(len(idx)), yb] -= 1; g /= len(idx)
            gW2 = h.T @ g + 1e-4 * W2; gb2 = g.sum(0)
            gh = (g @ W2.T) * (1 - h ** 2)
            gW1 = xb.T @ gh + 1e-4 * W1; gb1 = gh.sum(0)
            for j, (p, gr) in enumerate(zip(params, [gW1, gb1, gW2, gb2])):
                m[j] = 0.9 * m[j] + 0.1 * gr; v[j] = 0.999 * v[j] + 0.001 * gr ** 2
                p -= 0.01 * (m[j] / (1 - 0.9 ** pas)) / (np.sqrt(v[j] / (1 - 0.999 ** pas)) + 1e-8)
    probs = softmax(np.tanh(te[0] @ W1 + b1) @ W2 + b2)
    return Rezultat("08-mlp", f"MLP {D}-{H}-{C}, tanh, Adam",
                    probs, sum(p.size for p in params), time.time() - t0)


def cnn1d(tr, te, y_tr, C, F=24, epoci=35):
    """Convoluție 1D peste cele 48 de trăsături (nucleu 3), pooling mediu."""
    t0 = time.time(); X, y = tr[4], y_tr
    cat_tr = tr[0][:, :82]; cat_te = te[0][:, :82]
    K = RNG.normal(0, 0.3, (F, 3)); bk = np.zeros(F)
    W = RNG.normal(0, 0.1, (F + 82, C)); b = np.zeros(C)
    params = [K, bk, W, b]
    m = [np.zeros_like(p) for p in params]; v = [np.zeros_like(p) for p in params]; pas = 0
    def fwd(num, cat):
        xp = np.pad(num, ((0, 0), (1, 1)))
        conv = np.stack([xp[:, j:j+48] for j in range(3)], axis=2)  # N,48,3
        a = np.einsum("ntk,fk->ntf", conv, K) + bk
        h = np.maximum(a, 0).mean(axis=1)
        feat = np.concatenate([h, cat], axis=1)
        return conv, a, feat, feat @ W + b
    for ep in range(epoci):
        perm = RNG.permutation(len(X))
        for i in range(0, len(X), 256):
            idx = perm[i:i+256]; pas += 1
            conv, a, feat, z = fwd(X[idx], cat_tr[idx])
            g = softmax(z); g[np.arange(len(idx)), y[idx]] -= 1; g /= len(idx)
            gW = feat.T @ g + 1e-4 * W; gb = g.sum(0)
            gh = (g @ W.T)[:, :F] / 48.0
            ga = np.where(a > 0, gh[:, None, :], 0.0)
            gK = np.einsum("ntf,ntk->fk", ga, conv) / len(idx) + 1e-4 * K
            gbk = ga.sum(axis=(0, 1)) / len(idx)
            for j, (p, gr) in enumerate(zip(params, [gK, gbk, gW, gb])):
                m[j] = 0.9 * m[j] + 0.1 * gr; v[j] = 0.999 * v[j] + 0.001 * gr ** 2
                p -= 0.01 * (m[j] / (1 - 0.9 ** pas)) / (np.sqrt(v[j] / (1 - 0.999 ** pas)) + 1e-8)
    probs = softmax(fwd(te[4], cat_te)[3])
    return Rezultat("09-cnn1d", f"CNN 1D {F} filtre nucleu 3 peste trăsături + cap liniar",
                    probs, sum(p.size for p in params), time.time() - t0)


def gru(tr, te, y_tr, C, H=24, epoci=18):
    """GRU mic peste 12 jetoane a câte 4 trăsături; BPTT manual."""
    t0 = time.time()
    def jetoane(num): return num.reshape(len(num), 12, 4)
    X, y = jetoane(tr[4]), y_tr
    cat_tr, cat_te = tr[0][:, :82], te[0][:, :82]
    D = 4
    Wz = RNG.normal(0, 0.3, (D + H, H)); Wr = RNG.normal(0, 0.3, (D + H, H))
    Wh = RNG.normal(0, 0.3, (D + H, H))
    W = RNG.normal(0, 0.1, (H + 82, C)); b = np.zeros(C)
    params = [Wz, Wr, Wh, W, b]
    sig = lambda x: 1 / (1 + np.exp(-np.clip(x, -30, 30)))
    def fwd(xb, cat):
        h = np.zeros((len(xb), H)); cache = []
        for t in range(12):
            xh = np.concatenate([xb[:, t], h], axis=1)
            z = sig(xh @ Wz); r = sig(xh @ Wr)
            xrh = np.concatenate([xb[:, t], r * h], axis=1)
            hh = np.tanh(xrh @ Wh)
            cache.append((xh, z, r, xrh, hh, h))
            h = (1 - z) * h + z * hh
        feat = np.concatenate([h, cat], axis=1)
        return cache, feat, feat @ W + b
    m = [np.zeros_like(p) for p in params]; v = [np.zeros_like(p) for p in params]; pas = 0
    for ep in range(epoci):
        perm = RNG.permutation(len(X))
        for i in range(0, len(X), 256):
            idx = perm[i:i+256]; xb, yb = X[idx], y[idx]; pas += 1
            cache, feat, zz = fwd(xb, cat_tr[idx])
            g = softmax(zz); g[np.arange(len(idx)), yb] -= 1; g /= len(idx)
            gW = feat.T @ g + 1e-4 * W; gb = g.sum(0)
            dh = (g @ W.T)[:, :H]
            gWz = np.zeros_like(Wz); gWr = np.zeros_like(Wr); gWh = np.zeros_like(Wh)
            for t in reversed(range(12)):
                xh, z, r, xrh, hh, h_prev = cache[t]
                dz = dh * (hh - h_prev) * z * (1 - z)
                dhh = dh * z * (1 - hh ** 2)
                gWh += xrh.T @ dhh
                dxrh = dhh @ Wh.T
                dr = dxrh[:, D:] * h_prev * r * (1 - r)
                gWr += xh.T @ dr
                gWz += xh.T @ dz
                dh = dh * (1 - z) + dxrh[:, D:] * r + (dz @ Wz.T)[:, D:] + (dr @ Wr.T)[:, D:]
            grads = [gWz / len(idx), gWr / len(idx), gWh / len(idx), gW, gb]
            for j, (p, gr) in enumerate(zip(params, grads)):
                gr = np.clip(gr, -5, 5)
                m[j] = 0.9 * m[j] + 0.1 * gr; v[j] = 0.999 * v[j] + 0.001 * gr ** 2
                p -= 0.008 * (m[j] / (1 - 0.9 ** pas)) / (np.sqrt(v[j] / (1 - 0.999 ** pas)) + 1e-8)
    probs = softmax(fwd(jetoane(te[4]), cat_te)[2])
    return Rezultat("10-gru", f"GRU H={H} peste 12 jetoane de trăsături + cap liniar",
                    probs, sum(p.size for p in params), time.time() - t0)


def atentie(tr, te, y_tr, C, Dm=24, epoci=35):
    """Atenție cu interogare învățată peste 12 jetoane (pooling atentiv)."""
    t0 = time.time()
    def jetoane(num): return num.reshape(len(num), 12, 4)
    X, y = jetoane(tr[4]), y_tr
    cat_tr, cat_te = tr[0][:, :82], te[0][:, :82]
    P = RNG.normal(0, 0.4, (4, Dm)); q = RNG.normal(0, 0.4, Dm)
    W = RNG.normal(0, 0.1, (Dm + 82, C)); b = np.zeros(C)
    params = [P, q, W, b]
    def fwd(xb, cat):
        e = np.tanh(np.einsum("ntd,dm->ntm", xb, P))       # N,12,Dm
        scor = e @ q                                        # N,12
        a = softmax(scor)
        pooled = np.einsum("nt,ntm->nm", a, e)
        feat = np.concatenate([pooled, cat], axis=1)
        return e, a, feat, feat @ W + b
    m = [np.zeros_like(p) for p in params]; v = [np.zeros_like(p) for p in params]; pas = 0
    for ep in range(epoci):
        perm = RNG.permutation(len(X))
        for i in range(0, len(X), 256):
            idx = perm[i:i+256]; xb, yb = X[idx], y[idx]; pas += 1
            e, a, feat, z = fwd(xb, cat_tr[idx])
            g = softmax(z); g[np.arange(len(idx)), yb] -= 1; g /= len(idx)
            gW = feat.T @ g + 1e-4 * W; gb = g.sum(0)
            dpooled = (g @ W.T)[:, :Dm]
            da = np.einsum("nm,ntm->nt", dpooled, e)
            de = a[:, :, None] * dpooled[:, None, :]
            dscor = a * (da - (a * da).sum(1, keepdims=True))
            gq = np.einsum("nt,ntm->m", dscor, e) / len(idx)
            de = de + dscor[:, :, None] * q[None, None, :]
            dpre = de * (1 - e ** 2)
            gP = np.einsum("ntd,ntm->dm", xb, dpre) / len(idx)
            for j, (p, gr) in enumerate(zip(params, [gP, gq, gW, gb])):
                m[j] = 0.9 * m[j] + 0.1 * gr; v[j] = 0.999 * v[j] + 0.001 * gr ** 2
                p -= 0.01 * (m[j] / (1 - 0.9 ** pas)) / (np.sqrt(v[j] / (1 - 0.999 ** pas)) + 1e-8)
    probs = softmax(fwd(jetoane(te[4]), cat_te)[3])
    return Rezultat("11-atentie", f"Atenție pooling Dm={Dm} peste jetoane + cap liniar",
                    probs, sum(p.size for p in params), time.time() - t0)


def arbore(tr, te, y_tr, C, adancime=9, frunza_min=25):
    t0 = time.time(); X, y = tr[0], y_tr
    noduri = [0]
    def construieste(idx, d):
        noduri[0] += 1
        contor = np.bincount(y[idx], minlength=C).astype(float)
        if d == 0 or len(idx) < 2 * frunza_min or (contor > 0).sum() == 1:
            return ("frunza", (contor + 0.5) / (contor.sum() + 0.5 * C))
        coloane = RNG.choice(X.shape[1], size=min(28, X.shape[1]), replace=False)
        cel_mai_bun = None
        for col in coloane:
            valori = np.quantile(X[idx, col], [0.25, 0.5, 0.75])
            for prag in np.unique(valori):
                st = idx[X[idx, col] <= prag]
                if len(st) < frunza_min or len(idx) - len(st) < frunza_min:
                    continue
                def gini(ii):
                    p = np.bincount(y[ii], minlength=C) / len(ii); return 1 - (p ** 2).sum()
                scor = (len(st) * gini(st) + (len(idx) - len(st)) * gini(idx[X[idx, col] > prag])) / len(idx)
                if cel_mai_bun is None or scor < cel_mai_bun[0]:
                    cel_mai_bun = (scor, col, prag)
        if cel_mai_bun is None:
            return ("frunza", (contor + 0.5) / (contor.sum() + 0.5 * C))
        _, col, prag = cel_mai_bun
        st = idx[X[idx, col] <= prag]; dr = idx[X[idx, col] > prag]
        return ("nod", col, prag, construieste(st, d - 1), construieste(dr, d - 1))
    radacina = construieste(np.arange(len(X)), adancime)
    def prezice(nod, x):
        while nod[0] == "nod":
            nod = nod[3] if x[nod[1]] <= nod[2] else nod[4]
        return nod[1]
    probs = np.stack([prezice(radacina, x) for x in te[0]])
    return Rezultat("12-arbore-decizie", f"CART adâncime {adancime}, frunză ≥{frunza_min}",
                    probs, noduri[0] * 3, time.time() - t0)


def graf_propagare(tr, te, y_tr, C, prototipuri=1500, pasi=3):
    """Difuzie pe graf de similaritate: etichetele prototipurilor se propagă."""
    t0 = time.time()
    idx = RNG.choice(len(tr[0]), size=min(prototipuri, len(tr[0])), replace=False)
    A, B = tr[0][idx], te[0]
    mu, sd = tr[0].mean(0), tr[0].std(0) + 1e-9
    A, B = (A - mu) / sd, (B - mu) / sd
    etichete = np.zeros((len(A), C)); etichete[np.arange(len(A)), y_tr[idx]] = 1.0
    probs = np.zeros((len(B), C))
    for i in range(0, len(B), 256):
        d = ((B[i:i+256, None, :] - A[None, :, :]) ** 2).sum(2)
        W = np.exp(-d / (2 * np.median(d) + 1e-9))
        W /= W.sum(1, keepdims=True) + 1e-12
        p = W @ etichete
        for _ in range(pasi - 1):  # difuzie repetată prin graf
            p = 0.5 * p + 0.5 * (W @ etichete)
        probs[i:i+256] = p
    probs += 0.01
    return Rezultat("13-graf-propagare", f"Propagare pe graf kNN, {len(A)} prototipuri, {pasi} pași difuzie",
                    probs / probs.sum(1, keepdims=True), len(A) * A.shape[1], time.time() - t0)


MODELE = [reguli_diez, majoritar_familie, markov_ngram, naive_bayes, knn,
          regresie_logistica, perceptron, mlp, cnn1d, gru, atentie,
          arbore, graf_propagare]

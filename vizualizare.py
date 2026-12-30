#!/usr/bin/env python3
"""Vizualizare neuroni, relații matriciale și tip de gândire (Diez Aciclic).

Generează HTML/SVG fără dependențe grele, din greutățile REALE ale modelului
antrenat (local) sau dintr-un eșantion sintetic etichetat ca atare (repo public):
  python3 vizualizare.py            -> ../vizualizare-locala.html (greutăți reale)
  python3 vizualizare.py --sintetic -> vizualizare-esantion.html (sintetic)
"""
import os, sys
import numpy as np

AICI = os.path.dirname(os.path.abspath(__file__))
POZITII = ["baza", "deasupra", "dedesubt", "stanga", "dreapta", "stanga-deasupra",
           "stanga-dedesubt", "dreapta-sus", "stanga-sus", "conectat-dedesubt",
           "conectat", "nespecificat", "mijloc", "mijloc-sus", "secundar",
           "orizontal", "vertical"]


def incarca_greutati(sintetic: bool):
    if sintetic:
        rng = np.random.default_rng(64)
        return [rng.normal(0, 0.3, (18, 24)), rng.normal(0, 0.3, (512, 32)),
                rng.normal(0, 0.3, (512, 32)),
                rng.normal(0, 0.05, (650, 96)), np.zeros(96),
                rng.normal(0, 0.2, (96, 17)), np.zeros(17)], "SINTETIC (inițializare aleatoare, etichetat)"
    cale = os.path.join(os.path.dirname(AICI), "date-locale",
                        "diez-aciclic-greutati.npz")
    d = np.load(cale)
    return [d[f"p{i}"] for i in range(7)], "REAL (model antrenat local)"


def culoare(v, vmax):
    t = max(-1.0, min(1.0, v / (vmax + 1e-12)))
    if t >= 0:
        return f"rgb({int(255-200*t)},{int(255-120*t)},255)"
    return f"rgb(255,{int(255+180*t)},{int(255+180*t)})"


def harta(M, titlu, max_r=48, max_c=48):
    r = max(1, M.shape[0] // max_r); c = max(1, M.shape[1] // max_c)
    mic = M[:r * max_r, :c * max_c].reshape(max_r, r, max_c, c).mean(axis=(1, 3)) \
        if M.shape[0] >= max_r and M.shape[1] >= max_c else M
    vmax = np.abs(mic).max()
    celule = "".join(
        f'<rect x="{j*8}" y="{i*8}" width="8" height="8" fill="{culoare(mic[i,j],vmax)}"/>'
        for i in range(mic.shape[0]) for j in range(mic.shape[1]))
    return (f"<h3>{titlu}: formă {M.shape}, normă Frobenius "
            f"{np.linalg.norm(M):.2f}, max|w| {np.abs(M).max():.3f}</h3>"
            f'<svg width="{mic.shape[1]*8}" height="{mic.shape[0]*8}">{celule}</svg>'
            "<p>Albastru = pozitiv, roșu = negativ (medii pe blocuri la afișare).</p>")


def retea(activari):
    straturi = [("Intrare\n64 octeți", 8), ("Poartă rol\n24", 6),
                ("Semn\n32+32", 6), ("Context\n562", 6),
                ("Fuziune\n96 neuroni", 10), ("Decizie\n17 poziții", 8)]
    W, H = 980, 420
    xs = np.linspace(70, W - 90, len(straturi))
    noduri = []
    for s, (nume, n) in enumerate(straturi):
        ys = np.linspace(50, H - 70, n)
        noduri.append(list(zip([xs[s]] * n, ys)))
    linii = "".join(
        f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" '
        f'stroke="#bbb" stroke-width="0.6"/>'
        for s in range(len(noduri) - 1) for a in noduri[s] for b in noduri[s + 1])
    cercuri = ""
    for s, (nume, n) in enumerate(straturi):
        act = activari[s] if s < len(activari) else np.zeros(n)
        idx = np.linspace(0, len(act) - 1, n).astype(int) if len(act) else range(n)
        for k, (x, y) in enumerate(noduri[s]):
            v = float(act[idx[k]]) if len(act) else 0.0
            cercuri += (f'<circle cx="{x}" cy="{y}" r="11" fill="{culoare(v, 1.0)}" '
                        f'stroke="#555"><title>activare {v:.3f}</title></circle>')
        etichete = "".join(
            f'<text x="{xs[s]}" y="{H-38+i*15}" text-anchor="middle" '
            f'font-size="12">{rand}</text>'
            for i, rand in enumerate(nume.split("\n")))
        cercuri += etichete
    sageti = "".join(
        f'<text x="{(xs[s]+xs[s+1])/2}" y="28" text-anchor="middle" '
        f'font-size="16">→</text>' for s in range(len(xs) - 1))
    return f'<svg width="{W}" height="{H}">{linii}{cercuri}{sageti}</svg>'


def main():
    sintetic = "--sintetic" in sys.argv
    (E_rol, E_fam, E_baza, W1, b1, W2, b2), sursa = incarca_greutati(sintetic)
    # exemplu de intrare: înregistrare sintetică de 64 de octeți sau una reală locală
    if sintetic:
        rng = np.random.default_rng(7)
        rec = np.zeros(64, dtype=np.uint8)
        rec[9] = 1; rec[16:64] = rng.integers(0, 256, 48, dtype=np.uint8)
    else:
        rec = np.load(os.path.join(os.path.dirname(AICI), "date-locale",
                                   "pozitionare-test.npy"))[10]
    rol = int(rec[9])
    fam = (int(rec[12]) | (int(rec[13]) << 8)) % 512
    baza = (int(rec[10]) | (int(rec[11]) << 8)) % 512
    num = rec[16:64].astype(float) / 255
    # pași de gândire aciclici, în ordine fixă
    a_rol, a_fam, a_baza = E_rol[rol], E_fam[fam], E_baza[baza]
    feat = np.concatenate([a_rol, a_fam, a_baza, np.zeros(562)])
    feat[88:88+48] = num
    h = np.tanh(feat @ W1 + b1)
    z = h @ W2 + b2
    e = np.exp(z - z.max()); probs = e / e.sum()
    ordine = np.argsort(-probs)[:5]
    puternice = np.argsort(-np.abs(W2), axis=None)[:10]
    randuri = "".join(
        f"<tr><td>neuron ascuns {int(i)//17}</td><td>{POZITII[int(i)%17]}</td>"
        f"<td>{W2.flat[int(i)]:.3f}</td></tr>" for i in puternice)
    top = "".join(f"<li>{POZITII[i]}: {probs[i]:.3f}</li>" for i in ordine)
    activari = [num, a_rol, np.concatenate([a_fam, a_baza]), feat[88:], h, probs]
    html = f"""<!DOCTYPE html><html lang="ro"><meta charset="utf-8">
<title>Diez Aciclic — neuroni, matrici, tip de gândire</title>
<body style="font-family:sans-serif;max-width:1020px;margin:2em auto">
<h1>Diez Aciclic — vizualizare neuroni și relații matriciale</h1>
<p>Greutăți: <b>{sursa}</b>. Tip de gândire: <b>aciclic (DAG, feed-forward)</b> —
pași în ordine fixă, fără reveniri, fără stare purtată între exemple.
Tipurile cu bucle (GRU/RNN/Markov) sunt doar termeni de comparație marcați,
nu modelul livrat.</p>
<h2>1. Rețeaua și activările pe un exemplu de 64 de octeți</h2>
{retea(activari)}
<p>Intrare: rol={rol}, familie={fam}, bază={baza}. Top-5 decizii:</p><ul>{top}</ul>
<h2>2. Relații matriciale</h2>
<p>Înmulțirea pas cu pas: feat[{feat.shape[0]}] × W1{W1.shape} → h[96] (tanh);
h[96] × W2{W2.shape} → z[17] → softmax. Nicio matrice nu se alimentează pe sine.</p>
{harta(W1, "W1 (fuziune)")}
{harta(W2, "W2 (decizie)")}
<h3>Cele mai puternice conexiuni ascuns → poziție</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><th>De la</th><th>La poziția</th><th>Greutate</th></tr>{randuri}</table>
<h2>3. Calea de gândire (fără bucle)</h2>
<ol><li>Codare tensor 64 octeți</li><li>Poartă rol</li><li>Semn (familie+bază)</li>
<li>Context + interacțiuni</li><li>Fuziune tanh</li><li>Decizie softmax</li></ol>
<p>Comparativ, marcat ca referință: GRU/RNN = buclă recurentă pe jetoane;
Markov = tranziții cu revenire în istoric. Modelul livrat nu le folosește.</p>
</body></html>"""
    iesire = os.path.join(AICI, "vizualizare-esantion.html") if sintetic else \
        os.path.join(os.path.dirname(AICI), "vizualizare-locala.html")
    with open(iesire, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"scris {iesire} ({len(html)} octeți), greutăți {sursa}, "
          f"top1={POZITII[ordine[0]]} {probs[ordine[0]]:.3f}")


if __name__ == "__main__":
    main()

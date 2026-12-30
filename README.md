# Kratima-model — Diez Aciclic

Model de gândire **fără bucle** (DAG feed-forward) pentru Kratima, pe tensori
de antrenament de **exact 64 de octeți** per exemplu, rulat local pe CPU doar
cu numpy. Repo public, confirmat de Stefan; datele personale rămân locale.

## Formatul de 64 de octeți (KD64 v1)

Înregistrare `uint8[64]`: magic `KD64`, versiune, sarcină, split
(antrenare/test), etichetă, încredere, rol, cod bază (uint16), cod familie
semn (uint16, fără sufixe de poziție — anti-scurgere a etichetei), număr
părți, checksum XOR, 48 de octeți de trăsături cuantizate. Aceeași
înregistrare are vederi `float32[16]` și `float64[8]` — tot 64 de octeți.

## Modelul principal: Diez Aciclic

Pași de gândire în ordine fixă, fără reveniri și fără stare purtată între
exemple: codare → poartă rol → semn (familie+bază) → context+interacțiuni →
fuziune tanh (96 neuroni) → decizie softmax. Modelele cu bucle (GRU, Markov)
sunt păstrate doar ca termeni de comparație marcați.

## Ce conține repo-ul

- `tensori64.py` — formatul KD64 și construirea tensorilor din datele locale
- `diez_aciclic.py` — modelul principal fără bucle
- `modele.py` — 13 modele de gândire de comparație (reguli, Markov, Bayes,
  kNN, logistică, perceptron, MLP, CNN1D, GRU, atenție, arbore, graf) + ansamblu
- `sistem_cod_local.py` — sistem local de scriere cod și sarcini, antrenat pe
  curriculumul de programare Kratima (400 exemple, 10 limbaje); planul pe
  capitole urmează structura [The Python Tutorial](https://docs.python.org/3.15/tutorial/index.html)
  (Python 3.15.3), cu sarcini originale verificate prin rulare pe Python-ul
  local 3.12.3, în stil fără bucle (AST fără For/While)
- `vizualizare.py` — vizualizare neuroni, relații matriciale (hărți de căldură,
  forme, norme, conexiuni puternice) și tip de gândire, HTML/SVG generat în Python
- `ruleaza_tot.py` — cap-coadă: tensori, verificare, toate modelele, rezultate
- `rezultate.json`, `esantion-sintetic.json`, `sarcini-esantion.json`,
  `vizualizare-esantion.html` — metrici și eșantioane **sintetice**

## Ce NU e în repo (rămâne local)

Tensorii reali derivați din partiturile lui Stefan, greutățile antrenate pe
ele, vizualizarea pe date reale, textul cărților. Se regenerează local:
`python3 ruleaza_tot.py` (citește datele din `~/workspace/kratima-antrenare/`
și corpusul local, scrie tensorii în `../date-locale/`).

## Surse de studiu

- The Python Tutorial, Python 3.15.3 — https://docs.python.org/3.15/tutorial/index.html
  (structură pe capitole ca plan de învățare; sarcini originale, fără text copiat)
- *TensorFlow for Machine Intelligence* (Abrahams, Hafner, Erwitt, Scarpinelli,
  Bleeding Edge Press, 2016) — concepte de tensori, grafuri de calcul,
  feed-forward/CNN/RNN și antrenare, implementate original în numpy;
  TensorFlow nu e instalat local (greu pentru 7,8 GB RAM), echivalentele
  rulate sunt cele din cod. Niciun text/cod din carte nu e reprodus aici.

## Regula de aplicare

Sistemul propune și scrie local; aplicarea codului în Kratima de producție
rămâne cu acordul creatorului Stefan. Vezi `RAPORT.md` pentru rezultate și limite.

## Fereastra Kratima (tip Ollama) + Diez Cod — 31 decembrie 2026

La cererea lui Stefan („numai la modelul Kratima… să poată scrie cod și să-l
lege cu GitHub… ca o fereastră Ollama”):

- `fereastra_kratima.py` — chat local pornit cu o comandă
  (`PORNESTE-KRATIMA.bat` pe Windows), API compatibil Ollama
  (`/api/tags`, `/api/chat`, `/api/generate`) și OpenAI
  (`/v1/models`, `/v1/chat/completions`), port 11435, doar librărie standard.
  Modele: `diez-cod`, `diez-aciclic`, opțional `qwen-local` prin
  `KRATIMA_LLAMA_URL`. Buton „Propune commit GitHub”: teste+diff, commit doar
  după aprobarea creatorului. Vezi `GHID.md`.
- `diez_cod.py` + `antrenare_cod.py` — antrenare scriere cod: clasificator
  TF-IDF (cuvinte+bigrame+n-grame caractere) pe curriculumul de 400 exemple,
  regăsire TF-IDF, 56 de șabloane Python fără bucle verificate prin rulare.
  Măsurat pe test neatins de 80: limbaj 67,5% → **80,0%**, tip cerere
  **90,0%**, șabloane 56/56, generator pe cereri parafrazate 56/56.
  Modelul antrenat rămâne local (`../date-locale/model-cod.json`).
- Limite: Diez Cod nu e LLM; scrie din șabloane verificate, citează exemple
  regăsite și spune când nu știe.

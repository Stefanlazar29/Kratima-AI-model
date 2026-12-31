# Kratima-model — Diez 1.0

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
  regăsire TF-IDF, 71 de șabloane Python fără bucle verificate prin rulare.
  Măsurat pe test neatins de 80: limbaj 67,5% → **80,0%**, tip cerere
  **90,0%**, șabloane 71/71, generator pe cereri parafrazate 56/56.
  Modelul antrenat rămâne local (`../date-locale/model-cod.json`).
- Limite: Diez Cod nu e LLM; scrie din șabloane verificate, citează exemple
  regăsite și spune când nu știe.

## Diez LLM — model care gândește, local, fără GPU (31 decembrie 2026)

Stefan: „Da, vreau un model care gândește. Și vreau să-l fac foarte bun și
ușor de întreținut local.” + animații vii în fereastră + căutare pe internet
și actualizare singur.

- `diez_llm.py` — LLM mic local: llama.cpp + Qwen3 GGUF oficial, descărcate
  automat la prima pornire în `motor/` (reluabil, o singură instanță, offline
  după). Implicit **1.7b Q8_0** (1,83 GB, ~2,5–3 GB RAM): echilibru
  gândire/viteză pe CPU; `config.json` poate alege `0.6b` (rapid) sau `4b`
  Q4_K_M (cel mai bun, mai lent). Gândire vizibilă în pași scurți:
  înțelegere → plan → cod/răspuns → test → corectare (max 3) → răspuns.
  Rutare: cod → LLM + verificator (AST fără bucle + test rulat, corectare pe
  eroare); poziționare → Diez Aciclic; general → LLM + RAG local + căutare
  web, citări verificate, fără citări inventate.
- `cautare.py` — căutare pe internet fără cheie (Bing HTML implicit verificat,
  DuckDuckGo rezervă; Brave cu cheie opțională în config), citirea paginilor,
  răspuns cu linkuri-citări verificate. Comutator Online/Offline în fereastră;
  în căutare pleacă doar întrebarea, nimic personal.
- `actualizare.py` — verificare periodică + buton „Verifică actualizări” spre
  acest repo: descărcare, integritate (compilează), backup automat, aplicare
  doar cu acordul creatorului, rollback dacă sănătatea/scorul scade, jurnal
  vizibil. Configul și datele/modelul nu se suprascriu.
- `memorie_activa.py` — actualizare la fiecare cerere de scriere (implicit
  pornită, comutator în fereastră/config): verificare rapidă GitHub cu
  cache scurt înainte de răspuns, codul verificat prin test învățat ca
  exemplu local după răspuns („+1 exemplu verificat, total N” în sheet),
  eșecurile ca lecții. Datele rămân locale, în `../date-locale/`.
- `conversatii.py` — conversații multiple salvate local (listă laterală,
  nouă, redenumire, ștergere cu confirmare, reluare după repornire) în
  `../date-locale/conversatii.json`; istoricul nu pleacă nicăieri.
- `tensori_memorie.py` — tensorii KD64 cresc cu cunoștințele: fiecare
  exemplu nou verificat adaugă un rând de 64 de octeți în
  `../date-locale/tensori-memorie.kd64` (contor „N → N+1” în sheet/antet);
  reantrenare periodică aciclică pe tensorii măriți, test neatins 20%,
  promovat doar fără scădere de scor. Cresc datele locale, nu parametrii
  LLM-ului.
- `intretinere.py` + `.bat`-uri — sanatate / actualizeaza / backup / rollback /
  curata / loguri. Un singur folder, un singur ZIP: Extract All → dublu-clic.
- Fereastra vie: salut „Hello, Stefan” cu gradient animat, fundal curcubeu
  lent cu glass morphism (panouri translucide cu blur, comutator
  „🌈 Fundal”), sugestii apăsabile, orb care pulsează cât gândește cu
  pașii aprinzându-se pe rând, răspuns progresiv,
  `prefers-reduced-motion` respectat. Cererile OOP/clasă merg întâi la
  șabloanele verificate diez-cod, chiar pe diez-llm.

## Scripturi: doar Python și TypeScript (31 decembrie 2026)

Stefan a trimis 4 cărți („Astea pentru Diez, să înceapă să învețe să facă
scripturi”), apoi a restrâns: „Focusează-te să învețe Diez doar Python și
TypeScript.” Focusul de antrenare e deci DOAR:
*Python — Script Programming* (Graf/Linner/Lischewski, JSC Jülich) și
*Programming TypeScript* (Boris Cherny, O'Reilly 2019). Cărțile C++
(Margit Antal) și CUDA (NVIDIA) rămân notate ca surse pentru mai târziu,
fără exerciții/loturi în acest pachet. Material protejat: niciun text/cod
copiat, niciun PDF în repo; extrasele de studiu rămân locale.

`scripturi.py` = curriculum original adâncit: 24 de exerciții verificate
prin rulare (Python 12/12 cu assert-uri; TypeScript 12/12 cu bun, fără tsc),
inclusiv traduceri Python↔TypeScript, dataclass/generator/decorator/
argparse, interfețe/generice/uniuni discriminate/async/CLI. Loturi locale:
16 antrenare + 8 test neatins (8+4 per limbaj). Clasificator limbaj:
Python test neatins 75% → 75%, TypeScript 75% → 100%, testul vechi de 80
rămâne 80,0% → 80,0%. Vezi `rezultate-scripturi.json`.

Antrenare LoRA continuată (31 decembrie 2026, CPU, lot programare offset 160,
32 noi + 16 replay psaltic, 23 pași): perplexitate test neatins programare
6,16 → **5,96**, psaltic 9,14 → 9,17 (regresie mică), citări inventate în
eșantioane 1 → 0. Candidatul e ținut separat, nepromovat peste adaptorul
curent; adaptatorul rămâne local, neconvertit încă în GGUF.

## OOP Python pentru rulare (31 decembrie 2026)

Stefan: „https://github.com/jimdevops19/PythonOOP Ia acest file si pune-l
in codul Diez pentru rulare.” Repo-ul public (576 stele) e seria Python OOP
în 7 capitole: introducere, constructor & `__init__`, atribute de clasă,
class vs static methods, moștenire, getters/setters, principii OOP.
**Nu are fișier de licență**, deci niciun cod nu a fost copiat: Diez a
primit 14 șabloane OOP **originale**, în domeniul psaltic, câte 2 pe temă
(clasă/instanță, `__init__` cu validare, atribut de clasă, contor de
instanțe, classmethod, staticmethod, moștenire cu suprascriere,
`super().__init__`, getter, setter validat, încapsulare, polimorfism,
clasă abstractă, compoziție), toate fără bucle și rulate cu test la
generare. În fereastră, pe **diez-cod**: „scrie o clasă cu moștenire și
polimorfism”, „setter property cu validare”, „classmethod constructor
alternativ” → sheet cu cod + test rulat OK, scor 100%.

Măsurat: generator OOP pe 14 cereri de test neatins parafrazate
**1/14 → 14/14**; șabloane totale **71/71** verificate; clasificator pe
testul vechi de 80: limbaj 80,0% → **81,25%**, tip 90,0% → **91,25%**
(lot OOP de 14 exemple adăugat la antrenare). Vezi `rezultate-cod.json`.

## Diez v1.0 — gândire și progres (31 decembrie 2026)

Modelul se numește **Diez v1.0**: titlul ferestrei, antetul și
`/api/tags` îl arată ca `diez-v1.0` (primul în listă); aliasurile
`diez-llm`, `diez-cod` și `diez-aciclic` rămân funcționale.

Butonul **„🧠 Gândire și progres”** din antet deschide panoul lateral:
- relația de gândire live — nodurile Actualizare → Înțelegere → Plan →
  Cod → Test → Corectare → Răspuns, aprinse în ordine la cererea
  curentă, cu rutarea (șablon verificat / LLM + verificator / Diez
  Aciclic / RAG + căutare) și memoria folosită;
- neuron/tensori: contor KD64 și creștere (grafic din jurnalul local),
  exemple verificate și lecții din memoria activă;
- progres măsurat cu date: șabloane 71/71, clasificator limbaj
  81,25% / tip 91,25% (test neatins 80), poziționare 91,46% și
  top-3 99,11%, cadențe 91,21% / martirii 99,88% / text 98%
  (subagenți Kratima); citirea din imagine: **nemăsurat**;
- conversații locale, starea actualizării GitHub și istoricul
  commiturilor văzut local.

Datele vin din fișierele locale reale (`progres.py`, endpoint
`/api/progres`); nu se inventează puncte de grafic.

## Întreținere prin GitHub (Diez v1.0)

`întreținere: <sarcină>` în fereastră → stare GitHub citită, cod
relevant, patch cu diff în sheet, teste rulate + scor, aplicare și
commit/push doar cu aprobarea creatorului; respins = lecție în
memoria activă. Detalii în GHID.md, secțiunea „Întreținere Kratima
prin GitHub”.

## Puncte de lucru, rută liberă docs, actualizare la 10 minute

Diez v1.0 e instrument ușor pe mai multe puncte de lucru, nu doar
psaltică: Cod, Date și fișiere, Documente și text, Web și căutare,
Automatizare, Întreținere GitHub, Psaltică — un rând de butoane în
fereastră, exemple apăsabile, rutare automată după cerere, sheet cu
punctul ales. 13 șabloane generale noi (CSV→statistici, JSON→CSV,
deduplicare, grupare cu sumă, rezumat extractiv, tabel Markdown,
corectare text, plan/redenumire cu test pe folder temporar, inventar
folder, nume curat, interfață TypeScript, linkuri din HTML), total
100/100 verificate prin rulare; memoria activă + tensorii KD64 cresc ca
până acum. Un link GitHub rutează la Întreținere cu analiză din
fișierele reale și propuneri apăsabile, niciodată căutare web.
Documentația are rută liberă GitHub (doar .md/.txt rădăcină/docs,
commit + jurnal + diff după; codul cu aprobare creator), iar Diez se
actualizează singur la fiecare 10 minute cât fereastra e pornită
(config `actualizare_automata_minute`), cu jurnal în panoul de progres.
Detalii în GHID.md.

## Aplicație Windows separată, fără ZIP (31 decembrie 2026)
- Descarci **un singur fișier**: `INSTALEAZA-DIEZ.bat`, dublu-clic.
- Se instalează în `%LOCALAPPDATA%\Diez` (codul în `aplicatie\`,
  datele tale în `date-locale\`), cu **pictograma Diez** trimisă de Stefan (formă albă
  geometrică pe fundal negru, .ico multi-mărime 16–256) pe
  **Desktop**, în **Start Menu → Diez** și în fereastră (favicon + antet).
- Instalatorul descarcă singur codul din GitHub (Kratima-model);
  tu nu manevrezi niciun ZIP. Cere doar Python 3 (îl ai deja).
- **Actualizări automate din Git**: la 10 minute din fereastră, ca
  până acum — documentația liber, codul doar cu aprobarea ta de
  creator, backup + rollback; memoria, tensorii, conversațiile și
  modelul descărcat rămân păstrate.
- **Dezinstalare curată**: Setări → Aplicații → Diez v1.0 sau
  Start Menu → Diez → „Dezinstaleaza Diez”; te întreabă dacă păstrezi
  datele locale.
- Cinstit: instalatorul nu e un `.exe` semnat — e un fișier unic
  `.bat` cu PowerShell împachetat; Windows poate cere confirmarea
  „More info → Run anyway” la prima rulare. Instalarea propriu-zisă
  rămâne de confirmat pe PC-ul lui Stefan.

## Fișiere NLP — română și engleză (31 decembrie 2026)

Stefan: „Acest model nu are fisiere NLP.” + „Si cu limba engleza.”
Sursă de teme: https://github.com/susanli2016/NLP-with-Python
(curățare text, Bag-of-Words/TF-IDF, clasificare text, sentiment,
topic modeling, embeddings; repo-ul nu are fișier de licență, deci
implementările sunt originale, niciun cod copiat).

Pachetul `nlp/`, folosit real de rutarea automată din fereastră:

- `tokenizer.py` — tokenizare RO/EN, diacritice unificate,
  detectarea limbii cererii; `stopwords_ro.txt`, `stopwords_en.txt`.
- `stemmer.py` — rădăcini/lematizare simplă pe reguli, RO și EN.
- `vocabular.py` + `vocabular.json` — 627 de cuvinte din corpusul
  verificat (cereri-exemplu, enunțuri de șabloane, lecții).
- `tfidf.py` — Bag-of-Words + TF-IDF pe rădăcini și bigrame.
- `embeddings.py` + `embeddings.json` — 600 de cuvinte × 32 de
  dimensiuni, co-ocurență → PPMI → SVD, antrenate local, fără
  descărcări.
- `clasificator.py` + `model_nlp.json` — Naive Bayes de intenție/
  punct de lucru RO/EN; `sentiment.py` — sentiment pe lexicon RO/EN;
  `teme.py` — cuvinte-temă per punct de lucru.
- `date_nlp.py` + `antreneaza.py` — 206 exemple de antrenare, 64 de
  test neatins (32 RO + 32 EN), împărțire pe șablon de parafrazare,
  fără scurgere; `rezultate-nlp.json` cu scorurile.

Măsurat pe testul neatins: detectarea limbii 95,3%; punctul de lucru
înainte (reguli pe cuvinte-cheie) 50% (RO 62,5%, EN 37,5%) → după
NLP 84,4% (RO 81,3%, EN 87,5%) → hibridul din fereastră 87,5%
(RO 87,5%, EN 87,5%). Sheet-ul arată linia NLP: limbă, intenție,
încredere, sentiment. Fereastra răspunde în limba cererii (lecția
de interpretare are variantă în engleză; promptul LLM primește
limba detectată). Fiecare cod verificat adaugă un exemplu NLP nou
în memoria activă locală (`nlp-exemple.jsonl`) și tensorii KD64
cresc. În repo-ul public intră doar cod, vocabular general și
eșantion sintetic — fără date personale sau secrete.

## Licență

MIT — vezi [LICENSE](LICENSE). Copyright (c) 2026 Stefan Lazar / Ergasterionul Theoskepasti.

## Datele lui Stefan (`date-stefan/`)

La cererea explicită a lui Stefan (31 decembrie 2026), datele lui de lucru
pentru model sunt urcate aici: tensorii KD64 reali de antrenare/test
(poziționare, sintaxă, cadențe, martirii, text), greutățile Diez Aciclic,
memoria activă, exemplele NLP, modelul de cod, sarcinile, vizualizarea
locală și cele 7 fișiere Neanes cu lucrările lui. Inventarul complet, cu
mărimi și sha256, e în `date-stefan/inventar.json`; fișierele binare sunt
în base64 împărțit în părți, reconstruibile cu `date-stefan/decodeaza.py`.

Excluse, pentru că nu sunt ale lui de publicat sau sunt secrete:
PDF-urile și textul cărților protejate (Theoreticon, Konstantinou, cărți
de programare), secrete/tokenuri, date personale de identificare, baza de
date a aplicației Kratima și binarele mari de model descărcate (Qwen/llama.cpp,
se descarcă automat la prima pornire).

## Capacități noi: librării, sesiuni cod, auto-antrenare

`capacitati.py`: Diez scrie librării Python/TypeScript complete
verificate prin rulare, generează sesiuni de cod multi-fișier cu stare
reluabilă și se antrenează supervizat (sarcini generate → test rulat →
memorie/tensori, scor pe test neatins, promovat doar fără scădere).
Test: `python3 test_capacitati.py` (rezultate în
`rezultate-capacitati.json`).

## Specializări: calcule/contabilitate, gândire, agenți AI, structuri (31 dec 2026)

Stefan: model pentru calcule fără upgrade, contabilitate, sarcini de
gândire, specializat pe crearea de agenți AI, să scrie structuri.
`specializari.py`, 17 șabloane verificate prin rulare, test parafrazat
neatins 17/17 prin API (`test_specializari.py`):

- **🧮 Calcule și contabilitate:** „Calculează TVA pentru 1000 lei”
  (răspuns numeric exact + cod), „Salariu brut 5000, cât e netul?”,
  facturi, balanță debit/credit, amortizare, rată/dobândă, buget.
  Cifre exacte cu Decimal; cotele sunt parametri orientativi, nu
  înlocuiește contabilul pentru declarații.
- **🧠 Gândire:** puzzle logic cu constrângeri, matrici NumPy cu
  verificare prin reziduu, optimizare rucsac.
- **🤖 Creare agenți AI:** „Creează un agent AI cu unelte, memorie și
  verificare”, coordonator de subagenți DAG fără bucle, agent
  TypeScript — structuri complete, rulate cu test.
- **🧱 Structuri:** graf BFS/DFS, arbore binar de căutare, coadă de
  priorități, DAG topologic cu detectarea ciclului.

## HTML/CSS, JavaScript, Java (31 dec 2026)

`web_java.py` — 12 șabloane verificate: HTML/CSS (pagină, formular,
tabel, card glass morphism curcubeu, layout responsive; parsare
structură), JavaScript (funcții, clasă cu setter, DOM, fetch Diez;
rulat cu node), Java (clasă, interfață+polimorfism, colecții+stream;
parser sintactic, javac absent aici). Rutare RO/EN; test parafrazat
neatins prin API înainte 0/12 → după 12/12 (`test_web_java.py`).

## Business Analyst (31 dec 2026)

`analist_business.py` — contabilitate avansată verificată (jurnal,
balanță de verificare, bilanț, profit/pierdere, cash-flow,
indicatori), predicții cu interval de încredere și backtest cu
eroare măsurată (sintetic: MAPE 7,79%), pipeline-uri ETL
CSV/JSON reutilizabile, raport Business Analyst KPI/anomalii/
recomandări + dashboard HTML. Test parafrazat neatins 13/13 prin
API (`test_analist_business.py`).

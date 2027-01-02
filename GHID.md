# Ghid scurt — fereastra Kratima (tip Ollama)

## Pornire
- **Windows:** dublu-clic pe `PORNESTE-KRATIMA.bat` (cere doar Python 3).
- **Linux/macOS:** `python3 fereastra_kratima.py`
- Se deschide browserul la `http://127.0.0.1:11435`. Oprire: Ctrl+C în fereastra neagră.

## Folosire
- Nu alegi modelul: fereastra pornește pe **Diez v1.0 (automat)** și
  Diez gândește singur, rutând fiecare cerere (cod, lecție de glas,
  poziționare, întreținere, date, documente, web…). Selectorul de sus
  e doar opțiune avansată.
- Exemplu: „scrie frecvente(xs) fără bucle” → cod verificat prin rulare,
  buton de copiere și „Salvează codul local”.
- OOP Python (teme din jimdevops19/PythonOOP, exemple originale):
  „scrie o clasă cu moștenire și polimorfism”, „setter property cu
  validare”, „classmethod constructor alternativ”, „încapsulare atribut
  privat” → clasă generată, test rulat în sheet, scor 100%. Cererile
  OOP/clasă merg **întâi la șabloanele verificate diez-cod**, chiar pe
  modelul diez-llm; LLM-ul scrie doar dacă șablonul nu acoperă cererea,
  iar dacă LLM pică testul de 3 ori și există șablon potrivit, îl
  primești pe acela, spus cinstit în sheet.
- **Conversații multiple, locale**: lista din stânga, „Conversație nouă”,
  redenumire (✎), ștergere cu confirmare (🗑), reluare după repornire.
  Se salvează în `../date-locale/conversatii.json`, pe calculatorul tău;
  nu pleacă nicăieri.
- **Fundal curcubeu cu glass morphism**: gradient animat lent în spate,
  panouri translucide cu blur, text lizibil; butonul „🌈 Fundal” îl
  oprește/pornește, iar `prefers-reduced-motion` oprește animația.

## Ca Ollama, din alte unelte
API compatibil Ollama pe același port:
- `GET /api/tags`, `POST /api/chat`, `POST /api/generate` (cu `stream: true` = NDJSON)
- Compatibil OpenAI: `GET /v1/models`, `POST /v1/chat/completions`

Exemplu: `curl http://127.0.0.1:11435/api/chat -d '{"model":"diez-cod","stream":false,"messages":[{"role":"user","content":"scrie pare(xs) fără bucle"}]}'`

Opțional: dacă ai llama.cpp/Ollama cu Qwen pornit local, setează
`KRATIMA_LLAMA_URL=http://127.0.0.1:8080/v1` înainte de pornire și apare
modelul `qwen-local`. Nu e necesar pentru diez-cod/diez-aciclic.

## GitHub
Butonul **„Propune commit GitHub”** rulează testele și arată fișierele/diff-ul.
Commitul se dă doar după **„Aprobă (creator) și dă commit”** — dacă folderul
e clonă git a repo-ului Kratima-model, face add+commit+push local; altfel
pregătește pachetul și commitul se dă prin Muse. În repo-ul public intră
doar cod, schemă, metrici și eșantioane sintetice; datele reale rămân locale.

## Antrenare cod
`python3 antrenare_cod.py` reantrenează clasificatorul pe curriculumul local
(`~/workspace/kratima-antrenare/programare/`) și scrie scorurile în
`rezultate-cod.json`; modelul antrenat rămâne local, în `../date-locale/`.

## Limite cinstite
Diez Cod nu e un LLM: scrie cod din 71 de șabloane verificate, regăsește
exemple din curriculum și spune când nu știe. Nu inventează cod arbitrar.

## Diez LLM (modelul care gândește) — nou
- Model implicit în fereastră: **diez-llm**. La prima cerere descarcă singur
  llama.cpp + Qwen3-1.7B (1,83 GB) în folderul `motor/`, reluabil dacă se
  întrerupe; după aceea merge offline. Nu-ți trebuie GPU.
- Mărimea se schimbă în `config.json`: `"model": "0.6b"` (rapid),
  `"1.7b"` (implicit), `"4b"` (cel mai bun, mai lent). Tot acolo: porturi,
  context, pași de corectare, online/offline.
- Gândirea se vede în pași: înțelegere → plan → cod → test → corectare →
  răspuns. Codul e verificat prin rulare înainte să ți-l arate ca bun.
- **Online/Offline**: butonul din antet. Online = poate căuta pe internet
  (fără cheie; în căutare pleacă doar întrebarea) și răspunde cu surse-linkuri.
  Offline = nimic nu iese din calculator.
- **Banner de actualizare**: când există cod nou pe GitHub apare sus, imposibil de ratat, „🔔 Actualizare nouă” cu butonul **„Aplică și repornește”** — un singur apăsat: descarc, verific integritatea, aplic cu backup + rollback dacă pică și repornesc fereastra singur; pagina se reîncarcă singură. Versiunea curentă se vede în antet („versiune …”). Verificarea se face imediat la pornire și apoi la 10 minute.
- **Verifică actualizări**: compară cu GitHub, îți arată fișierele schimbate;
  aplică doar după „Aprobă (creator)”, cu backup automat și rollback dacă
  verificarea pică. Verifică și singur, periodic (config: ore).
- **Actualizare la fiecare cerere de scriere** (implicit pornită, butonul
  „↻ Actualizare/cerere” din antet; config:
  `"actualizare_la_fiecare_cerere": true`): la fiecare cerere de cod,
  sheet-ul începe cu pasul **Actualizare** — verificat la zi cu GitHub /
  actualizare disponibilă (se aplică doar cu aprobarea ta) / offline,
  continui cu ce am local. Codul verificat prin test intră în **memoria
  activă** locală (`../date-locale/memorie-activa.jsonl`, nu pleacă
  nicăieri): „actualizat: +1 exemplu verificat, total N”, iar la cereri
  asemănătoare exemplul învățat e numit în sheet. Eșecurile se notează ca
  lecții (`lectii.jsonl`), nu ca exemple. Jurnalul e în
  `loguri/actualizari.log` și în `/api/stare`.
- **Tensorii cresc cu cunoștințele**: fiecare exemplu nou verificat
  adaugă un rând KD64 de 64 de octeți în
  `../date-locale/tensori-memorie.kd64`; sheet-ul și antetul arată
  „tensori KD64: N → N+1” și ultima creștere. Periodic (la 10 rânduri
  noi), modelul aciclic se reantrenează pe tensorii măriți, evaluat pe
  test neatins (20%, niciodată în antrenare) și promovat doar dacă
  scorul nu scade. Cinstit: cresc datele/tensorii locali, nu parametrii
  LLM-ului; fără numpy local, reantrenarea se amână și se spune.
- Întreținere: `VERIFICA-SANATATE.bat`, `ACTUALIZEAZA-KRATIMA.bat`,
  `BACKUP-KRATIMA.bat`; sau `python intretinere.py rollback|curata|loguri`.
- Pachetul vine ca **un singur ZIP**: Extract All într-un folder nou, apoi
  dublu-clic pe `PORNESTE-KRATIMA.bat` din folderul extras (nu din Downloads
  singur — `.bat`-ul are nevoie de fișierele de lângă el).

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

## Întreținere Kratima prin GitHub (Diez v1.0, 31 decembrie 2026)

Cere în fereastră: **`întreținere: <sarcină>`** — exemple:
- `întreținere: teste noi`
- `întreținere: curățare cod`
- `întreținere: actualizare config`
- `întreținere: documentație GHID`
- `întreținere: verificare scoruri antrenare`
- `întreținere: defect <descrie eroarea exact>`
- pentru aplicație: `întreținere: teste noi în aplicația Kratima`

Ce vezi în sheet: repo-ul și head-ul citit de pe GitHub, fișierele
relevante citite, **diff-ul patch-ului**, verificările rulate
(compilare, JSON valid, teste de întreținere, fără secrete/PDF/date)
și scorul. Butoane: **„Aprobă (creator): aplică + commit”** și
**„Respinge”** (cu motiv — devine lecție în memoria activă).
Nimic nu se aplică și nimic nu pleacă pe GitHub fără aprobarea ta;
patch cu verificări picate e refuzat automat.

Conectarea: fără token în chat sau fișiere. Repo-ul public
Kratima-model se citește prin API fără cheie; commitul/push-ul se face
din clona git locală, cu credentialele git ale tale, sau prin Muse
(snapshot-push) după aprobare. Pentru aplicația Kratima
(Theoskepasti.ezpsaltica), Diez citește starea (head, ultimele
commituri); ca să propună patch pe codul ei, clonează repo-ul local
și pune calea în `config.json` la `repo_aplicatie_local`. Jurnalul de
întreținere și propunerile se văd în panoul „🧠 Gândire și progres”
și la `GET /api/github/stare`.

## Puncte de lucru — nu doar psaltică (Diez v1.0, 31 decembrie 2026)

Stefan: „Eu aș vrea ca el să fie un model ușor de folosit în mai multe
puncte de lucru, nu doar psaltică.” Sub antet ai un rând de puncte de
lucru, alegere dintr-un clic, fiecare cu exemple gata de apăsat:
**💻 Cod** (Python/TypeScript) · **📊 Date și fișiere** (CSV/JSON:
statistici, conversii, deduplicare, grupare) · **📝 Documente și text**
(rezumat, tabel Markdown, corectare, scrisori, traducere RO/EN) ·
**🌐 Web și căutare** (citări verificate) · **⚙️ Automatizare**
(redenumire cu plan întâi, inventar folder, nume curate) ·
**🔧 Întreținere GitHub** · **🎵 Psaltică**.

Rutarea e automată după cerere, fără să alegi modelul: sheet-ul arată
punctul ales. Șabloanele generale (13 noi, total **100/100** verificate
prin rulare) merg întâi pe date/documente/automatizare; codul verificat
intră în memoria activă și tensorii KD64 cresc, ca până acum.

**Link GitHub în cerere** → punctul Întreținere GitHub, niciodată
căutare web: Diez citește fișierele reale ale repo-ului (clonă locală,
clonare cu git-ul tău sau API GitHub) și dă analiză concretă —
structură, fișiere mari, teste/documentație, scor de sănătate,
propuneri ordonate, fiecare apăsabilă ca sarcină de întreținere cu
diff/test/aprobare. Dacă repo-ul e privat și accesul lipsește, spune
exact ce trebuie autorizat, fără „nu știu” și fără analiză inventată.

**Rută liberă docs** (Stefan: „Dă-i liber pe ruta de GitHub pentru
docs.”): documentația (.md/.txt în rădăcină sau `docs/` — README, GHID,
RAPORT, CHANGELOG) se citește liber și se scrie/actualizează fără
aprobare punctuală, cu commit, jurnal vizibil și diff arătat după.
Codul rămâne cu aprobarea creatorului. Filtrele rămân: niciodată
secrete, PDF-uri de cărți, date personale. Comutator în `config.json`:
`"github_docs_liber": true` (implicit pornit).

**Actualizare singură la 10 minute** (Stefan: „Trebuie să se
actualizeze singur la 10min.”): cât fereastra e pornită, Diez verifică
GitHub (Kratima-model + starea aplicației), actualizează documentația
pe ruta liberă, învață din exemplele noi (memorie + tensori), cu jurnal
în panoul „🧠 Gândire și progres” — ora ultimei actualizări și
următoarea. Codul nou tot doar cu aprobarea ta; offline spune cinstit
și reîncearcă la următorul interval, fără să încetinească fereastra.
Interval reglabil: `"actualizare_automata_minute": 10` în `config.json`
(0 = oprit).

## Citare strictă din Theoreticon (regula Stefan, 2 ianuarie 2027)
Diez, singurul motor AI, la orice întrebare psaltică/teoretică citează
**strict text din Theoreticon Mega** din corpusul verificat
(`theoreticon-corpus.json`, 1.664 de reguli): citat textual + `[TM-...]`
real + pagina tipărită și paragraful. Fără citare verificată nu afirmă:
dacă nu găsește răspuns în Theoreticon, folosește **funcțiile NLP**
(română+engleză), marcat cinstit „nu e citat din Theoreticon”, cu temele
verificate cele mai apropiate. Codurile TM nu vin niciodată din memoria
LLM-ului (se scot dacă modelul le generează); citarea se atașează numai
din căutarea verificată. Antrenarea Qwen: fără cod TM în răspunsul
generat. Test: `python3 test_theoreticon_strict.py`.

## Învață interpretarea — pentru psalți

Stefan: „psalții vor căuta programe partituri, dacă îi învață să
interpreteze aici este cheia.” Punctul **🎓 Învață interpretarea**:
Diez te învață să interpretezi, nu doar îți dă partitura — lecții
scurte pe glasuri (apihima, ison, scară, dominante, cadențe), fraza
citită neume cu neume, unde respiri (cadențe + stavros), martirii și
modulații explicate simplu, exerciții cu verificare: răspunzi, Diez
corectează cu sursa citată din corpusul Theoreticon verificat
(citări [TM-...] reale; ce nu știe spune cinstit). Progresul pe lecții
și exerciții se salvează local și se vede în sheet. Exemple apăsabile:
„Învață-mă glasul 2”, „Explică fraza aceasta: ison, oligon cu gorgon,
apostrofos, klasma, martirie”, „Unde respir în Heruvic?”,
„Exercițiu glasul 2”.

Și restul rămâne: modelul lucrează și altceva, nu doar psaltică —
cod, date/fișiere, documente/text, web, automatizare, întreținere
GitHub, fiecare cu exemple apăsabile și rutare automată.

## Diez v1.0 (automat) — nu alegi modelul (31 decembrie 2026)
Fereastra pornește pe **„Diez v1.0 (automat)”**, primul și implicit în
selector; selectorul rămâne doar opțiune avansată discretă. Diez LLM
gândește singur și rutează fiecare cerere: cod→șablon/LLM verificat,
poziționare→Diez Aciclic, glas/interpretare→lecție, GitHub→întreținere,
date/documente/automatizare/web/psaltică după punctele de lucru.
Sheet-ul arată gândirea: „Am înțeles: …; aleg singur: … pentru că …”.
Niciodată răspuns conservat greșit: „cum se compune glasul 2?” primește
lecția glasului 2 chiar dacă anterior era selectat diez-aciclic;
răspunsul de poziționare vine doar la cereri reale de poziționare
(ex. „Unde stă gorgonul pe oligon?”). În API, `diez-automat` e primul
în `/api/tags`; aliasurile diez-v1.0/diez-llm/diez-cod/diez-aciclic
rămân funcționale, dar rutarea după cerere câștigă.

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

## Librării, sesiuni de cod, auto-antrenare (31 dec 2026)

- **Librării:** „scrie o librărie Python pentru glasuri psaltice”,
  „scrie o librărie Python pentru statistici” sau „scrie o librărie
  TypeScript pentru statistici” → pachet complet (module,
  `__init__`/`index`, README, teste), verificat prin import+teste
  rulate, salvat local în `date-locale/librarii/`.
- **Sesiuni de cod:** „sesiune cod: scrie frecvente(xs) fără bucle, cu
  test” → plan → fișiere → teste → corecții, stare salvată local;
  „continuă sesiunea” o reia. Merge și din VS Code prin API.
- **Se antrenează:** „antrenează-te” → sarcini noi generate, rezolvate,
  verificate prin test; exemplele bune intră în memoria activă,
  tensorii KD64 cresc; scor pe test neatins înainte/după, promovat
  doar fără scădere.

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

## Imagine, ecran, mail, programare de la distanță (acces sigur)

- „Analizează imaginea aceasta” + imaginea trimisă: analiză locală
  (format, dimensiuni, culori, tip probabil). Modelul local actual
  (Qwen3 text) nu vede conținutul; descriere vizuală adevărată doar
  cu endpoint vizual configurat (`KRATIMA_VIZIUNE_URL`, Qwen-VL).
- „Aprob captura de ecran”: captură locală + analiză, jurnal vizibil
  (`date-locale/jurnal-acces.jsonl`). Fără aprobare: refuz. Diez nu
  mișcă mouse-ul/tastatura automat; acțiunile propuse intră în coadă.
- Mail/mesaje: citire/analiză doar cu cont conectat de Stefan și
  aprobare; trimiterea cere aprobare separată, întotdeauna.
- „Sarcină de la distanță: <text>”: coadă cu aprobare creator,
  maxim 5 active (`GET/POST /api/coada-distanta`, `POST /api/imagine`).
- NLP: intenții noi imagine/ecran/mail/programare de la distanță
  RO/EN; test acces 0/8 -> 8/8, hibrid total 87,5% (72 test).

## HTML/CSS, JavaScript, Java (31 dec 2026)

Stefan: „dar el nu știe să scrie Html și CSS și Java deloc.”
`web_java.py`, 12 șabloane verificate, rutare RO/EN:

- **🌐 HTML/CSS:** „fa-mi o pagină web completă în html cu css”,
  „formular de contact”, „tabel html”, „card glass morphism
  curcubeu”, „layout responsive cu grid css”. Verificate prin
  parsare: structură echilibrată + elemente cerute.
- **🟨 JavaScript:** „funcții javascript pentru frecvențe”, „clasă
  javascript cu setter validat”, „manipulare DOM”, „fetch Diez din
  javascript”. Rulate cu node (DOM/fetch cu dubluri de test).
- **☕ Java:** „clasă în java”, „interfață java cu polimorfism”,
  „colecții java cu stream”. Verificare sintactică prin parser
  (javac lipsește pe mașina de dezvoltare); cu JDK:
  `javac Main.java && java Main`.

Test parafrazat neatins prin API: înainte 0/12 → după 12/12,
regresie OK (`test_web_java.py`, `rezultate-web-java.json`).

## Business Analyst: contabilitate avansată, predicții, pipeline-uri (31 dec 2026)

Stefan: „Diez trebuie să fie extrem de bun la ceva care să satisfacă
nevoi în contabilitate, generare predicții și actualizări,
pipeline-uri, date, și să facă munca unui Business Analyst.”
`analist_business.py`, 11 șabloane verificate, punct de lucru nou
**📈 Business Analyst**:

- **📒 Contabilitate avansată:** „jurnal contabil”, „balanță de
  verificare cu rulaje și solduri finale”, „bilanț”, „cont de profit
  și pierdere”, „cash-flow și runway”, „indicatori financiari
  lichiditate și rotație stocuri”. Cifre exacte cu Decimal;
  orientativ, nu înlocuiește contabilul la declarații.
- **🔮 Predicții:** „prognoză vânzări pentru seria [1000, 1100, …]”
  răspunde pe datele tale: pantă, R², prognoză 3 pași cu interval
  de încredere + backtest cu MAPE măsurat. „Sezonalitate și medie
  mobilă” pentru indici pe perioadă.
- **🔀 Pipeline-uri:** „pipeline ETL curăță CSV și agregă datele:”
  urmat de CSV-ul lipit — rulează pe loc cu jurnal de pași;
  definiția se salvează în `date-locale/pipeline-uri/` și se
  re-rulează cap-coadă.
- **📈 Raport BA:** „raport business analyst KPI anomalii pentru
  [500, 520, …]” — KPI, tendință, anomalii z>2, recomandări;
  date puține → întrebări de clarificare, nu concluzii inventate.
  Dashboard HTML din raport.

Test parafrazat neatins prin API: 13/13 (11 cereri BA + regresie
TVA/glas 2); backtest pe serie sintetică etichetată (24 luni,
sezonalitate 12): MAPE 7,79%, MAE 98,21 pe 12 puncte
(`test_analist_business.py`, `rezultate-analist-business.json`).

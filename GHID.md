# Ghid scurt — fereastra Kratima (tip Ollama)

## Pornire
- **Windows:** dublu-clic pe `PORNESTE-KRATIMA.bat` (cere doar Python 3).
- **Linux/macOS:** `python3 fereastra_kratima.py`
- Se deschide browserul la `http://127.0.0.1:11435`. Oprire: Ctrl+C în fereastra neagră.

## Folosire
- Alege modelul sus: **diez-cod** (scrie cod și sarcini, cu sheet:
  cerere → pași → cod → teste → scor) sau **diez-aciclic** (poziționare,
  rezultate măsurate).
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

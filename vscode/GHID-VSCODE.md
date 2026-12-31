# Diez v1.0 în VS Code — corectare, scriere, autocomplete

Diez se conectează în VS Code prin API-ul local compatibil
OpenAI/Ollama. Modelul rulează pe PC-ul tău, codul nu pleacă pe internet.

## Pași (5 minute)

1. Pornește Diez din pictograma de pe Desktop (sau `PORNESTE-KRATIMA.bat`).
   Fereastra trebuie să răspundă la `http://127.0.0.1:11435`.
   Actualizarea din Git îți aduce singură codul nou; repornește fereastra
   după aplicare.
2. În VS Code, instalează extensia gratuită **Continue**
   (Extensions → caută „Continue” → Install). Alternativă: **Cline**.
3. Continue: copiază `vscode/continue-config.yaml` în
   `%USERPROFILE%\.continue\config.yaml` (sau lipește-l din panoul
   Continue → „Add model”). Configul aduce gata:
   - modelul **Diez v1.0** pentru chat/edit/apply;
   - **Diez Autocomplete** (rol autocomplete, FIM local);
   - context automat: selecția (`code`), fișierul curent
     (`currentFile`), diff-ul curent (`diff`);
   - comenzile de mai jos, ca prompturi `/…`;
   - reguli: răspuns în română, diff aplicabil + test rulat.
   - API base: `http://127.0.0.1:11435/v1`, model `diez-v1.0`,
     API key `diez-local` (nu e cheie reală, doar umple câmpul).
4. Cline: Settings → API Provider **OpenAI Compatible**, Base URL
   `http://127.0.0.1:11435/v1`, API Key `diez-local`, Model `diez-v1.0`
   (valorile sunt și în `vscode/cline-setari.json`); copiază
   `vscode/.muserules` în rădăcina proiectului.

## Comenzi pe selecție

Selectează codul în editor → Ctrl+L → scrie comanda:

| Comandă | Ce face |
|---|---|
| `/corecteaza` | Corectează selecția: diff unificat aplicabil + cod corectat + test rulat înainte/după |
| `/explica` | Explică funcțiile/clasele din selecție, fără schimbări |
| `/functie` | Scrie funcția cerută, fără bucle, cu test (șablon verificat / LLM) |
| `/test` | Adaugă test pentru selecție și îl rulează izolat |
| `/traduce` | Traduce selecția Python ↔ TypeScript |
| `/refactor` | Scoate buclele simple (append/sumă), cu diff |

În Cline sau chat liber, aceleași comenzi ca `[DIEZ:corecteaza]` etc.,
cu selecția în bloc de cod. Poți adăuga un bloc ` ```test ` cu testul
tău — Diez îl rulează înainte și după corectare și arată scorul.
Aplici tu schimbarea, cu diff vizibil — nimic nu se scrie singur în
fișiere fără apăsarea ta.

## Autocomplete

Endpoint nou în fereastră: `POST /v1/completions` (FIM prefix+suffix,
format OpenAI) și `/api/generate` cu `suffix` (format Ollama).
Continue îl folosește automat prin rolul `autocomplete` din config:
scrii `def suma(xs):` și primești `return sum(xs)`.
Măsurat local: ~2 ms pe completare. Cinstit: e completare de bază,
deterministă, pe tipare cunoscute (funcții, clase, try/except, importuri,
paranteze) — nu e Copilot și nu ghicește cod nou complex; când nu știe
sigur, nu sugerează nimic. Pentru cod nou, `/functie` în chat.

## Test cap-coadă

`python vscode/test_vscode.py` pornește fereastra pe port de test și
simulează cereri VS Code: corectare cu eroare (test pică înainte, OK
după), frecvente greșită reparată, scriere funcție, explicare, refactor
cu diff, traducere TypeScript, autocomplete FIM cu latență.
Rezultatul se scrie în `vscode/rezultate-vscode.json`.

## Ce merge bine / limite cinstite

- Bine: funcții mici Python/TypeScript, corectări punctuale cu test,
  100/100 șabloane verificate, explicarea unei selecții, clase/OOP,
  autocomplete instant pe tipare cunoscute.
- Slab față de asistenții mari: fișiere mari întregi, proiecte cu multe
  fișiere, cod foarte complex, completare creativă la fiecare tastă.
- Viteza: comenzile deterministe răspund imediat; răspunsul LLM local
  poate dura secunde–zeci de secunde.
- Confidențialitate: endpointul e `127.0.0.1`, doar calculatorul tău.
  Nu deschide portul spre internet.

## VS Code Copilot — „Custom Endpoint” / Ollama (captura lui Stefan)

Dacă în **Language Models** apare „Unable to verify Ollama server
version”, cauza era lipsa endpointului `GET /api/version` (VS Code îl
verifică întâi). Diez îl răspunde acum, împreună cu `/api/tags` (cu
digest/details) și `POST /api/show`. Actualizarea vine singură din
Git; **repornește fereastra Diez** după aplicare, apoi:

1. Diez pornit din pictograma de pe Desktop; verifică în browser
   `http://127.0.0.1:11435/api/version` — trebuie să vezi
   `{"version": "0.12.0"}` (versiunea de compatibilitate a API-ului
   Ollama; modelul rămâne Diez v1.0).
2. VS Code → Chat → **Language Models** → **Add Models** →
   **Custom Endpoint** (sau Ollama).
3. **Group Name:** scrie `Diez` (nu „Custom Endpoint”) → Enter.
4. Endpoint: pentru Ollama `http://127.0.0.1:11435`; pentru
   OpenAI-compatible `http://127.0.0.1:11435/v1`, API key
   `diez-local`.
5. Model: alege/scrie `diez-v1.0` din listă (apare primul, ca
   „Diez v1.0 (automat)” / `diez-automat`).
6. În Chat, selectează modelul Diez din selector și cere, de
   exemplu, „Corectează funcția selectată, cu test”.

Dacă tot dă eroarea de versiune, fereastra rulează încă codul vechi:
închide-o complet (fereastra neagră cu Ctrl+C), aplică actualizarea
din Git și pornește Diez din nou.

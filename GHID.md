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
- Istoricul rămâne în browser; „Conversație nouă” îl șterge.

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
Diez Cod nu e un LLM: scrie cod din 56 de șabloane verificate, regăsește
exemple din curriculum și spune când nu știe. Nu inventează cod arbitrar.

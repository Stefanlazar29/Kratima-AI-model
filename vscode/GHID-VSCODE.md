# Diez v1.0 în VS Code — corectare și scriere de cod

Da, Stefan: Diez se conectează în VS Code prin API-ul local compatibil
OpenAI/Ollama. Modelul rulează pe PC-ul tău, codul nu pleacă pe internet.

## Pași (5 minute)

1. Pornește Diez din pictograma de pe Desktop (sau `PORNESTE-KRATIMA.bat`).
   Fereastra trebuie să răspundă la `http://127.0.0.1:11435`.
2. În VS Code, instalează extensia gratuită **Continue**
   (Extensions → caută „Continue” → Install). Alternativă: **Cline**.
3. Continue: deschide panoul Continue → ⚙️ / „Add model” → alege
   provider **OpenAI-compatible** și lipește configul din
   `vscode/continue-config.yaml`, sau copiază fișierul în
   `%USERPROFILE%\.continue\config.yaml`.
   - API base: `http://127.0.0.1:11435/v1`
   - Model: `diez-v1.0`
   - API key: `diez-local` (nu e cheie reală, doar umple câmpul)
4. Cline: Settings → API Provider **OpenAI Compatible**, Base URL
   `http://127.0.0.1:11435/v1`, API Key `diez-local`, Model `diez-v1.0`
   (valorile sunt și în `vscode/cline-setari.json`).
5. Folosire: selectează codul în editor → Ctrl+L (Continue) → cere:
   - „Corectează funcția selectată, cu test”
   - „Scrie frecvente(xs) fără bucle, cu test”
   - „Explică selecția”
   Diez răspunde cu cod verificat prin test unde e cod; aplici tu
   schimbarea, cu diff vizibil — nimic nu se scrie singur în fișiere
   fără apăsarea ta.

## Ce merge bine / limite cinstite

- Bine: funcții mici Python/TypeScript, corectări punctuale, șabloane
  verificate (84/84), explicarea unei selecții, clase/OOP.
- Slab față de asistenții mari: fișiere mari întregi, proiecte cu multe
  fișiere, cod foarte complex, completare automată la fiecare tastă
  (autocomplete cere model specializat rapid; Diez e pentru chat/edit).
- Viteza depinde de PC: răspunsul LLM local poate dura secunde–zeci de
  secunde. Șabloanele verificate răspund imediat.
- Confidențialitate: endpointul e `127.0.0.1`, doar calculatorul tău.
  Nu deschide portul spre internet.

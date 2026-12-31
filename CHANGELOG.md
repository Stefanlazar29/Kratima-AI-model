# Jurnal de modificări — Diez v1.0
- 2026-12-31: specializări cerute de Stefan (calcule fără upgrade, contabilitate, gândire, creare agenți AI, structuri): specializari.py 17 șabloane verificate (TVA/salariu/factură/balanță/amortizare/rată/buget cu Decimal exact, logică/matrici/optimizare, agent+coordonator subagenți+agent TS, graf/arbore/heap/DAG), 3 puncte de lucru noi, test parafrazat neatins 17/17 prin API
- 2026-12-31: actualizarea imposibil de ratat: banner vizibil „Actualizare nouă — Aplică și repornește” (un singur apăsat: descarc, verific, aplic cu backup+rollback, repornesc singur), versiunea curentă în antet, verificare imediat la pornire și la 10 minute fără descărcarea zip-ului (compare API), rezervă Atom la limita API GitHub, repo redenumit Kratima-AI-model, date-stefan exclus din pachet; șablon verificat clasă OOP cu vector NumPy (cererea lui Stefan, NameError np reparat), șabloane 101/101
- 2026-12-31: Diez mai bun în VS Code: comenzi /corecteaza /explica /functie /test /traduce /refactor pe selecție cu diff aplicabil + test rulat înainte/după, context fișier+selecție+diff, autocomplete FIM local (/v1/completions, ~2 ms), test cap-coadă 6/6
- 2026-12-31: lot cod+gândire aprobat de Stefan: 16 sarcini grele cu gândire în pași și eșec→corecție, generator pe test neatins 1/16 -> 16/16, șabloane 100/100; NLP ținut separat (scădea 87,5->84,4%), LoRA candidat separat
- 2026-12-31: documentație puncte de lucru și rută liberă docs (Diez v1.0, rută liberă docs)
- 2026-12-31: aplicație Windows separată fără ZIP: INSTALEAZA-DIEZ.bat, pictograme Desktop/Start, actualizări automate din Git
- 2026-12-31: pictograma Diez din imaginea trimisă de Stefan (formă albă pe negru), .ico 16–256 în instalator, scurtături și fereastră
- 2026-12-31: fișiere NLP RO+EN (tokenizer, stopwords, stemmer, vocabular, TF-IDF, embeddings locale, clasificator intenție/punct, sentiment, teme); rutare hibridă 50% -> 87,5% pe test neatins; răspuns în limba cererii

## 2026-12-31 — librării, sesiuni cod, auto-antrenare
- `capacitati.py`: librării Python/TypeScript verificate, sesiuni de
  cod reluabile, auto-antrenare supervizată cu test neatins.
- Sheet-ul ajunge acum și în răspunsul OpenAI (`kratima_sheet`),
  pentru jurnalul din VS Code.
- 2026-12-31: analist de business cerut de Stefan (contabilitate avansată, predicții și actualizări, pipeline-uri, date, munca unui Business Analyst): analist_business.py 11 șabloane verificate, punct de lucru 📈 Business Analyst, calcul direct pe seria/CSV-ul din cerere, backtest sintetic MAPE 7,79%, test parafrazat neatins 13/13 prin API

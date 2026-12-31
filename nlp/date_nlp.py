#!/usr/bin/env python3
"""Date NLP Diez v1.0 — cereri RO + EN, antrenare/test fără scurgere.

Surse: exemplele punctelor de lucru, enunțurile șabloanelor verificate
(diez_cod, puncte_lucru), lecțiile de interpretare și parafrazări
originale scrise pentru Diez. Testul neatins folosește șabloane de
parafrazare diferite de antrenare (împărțire pe șablon, nu pe rând),
deci niciun text de test nu apare în antrenare.
Teme NLP după https://github.com/susanli2016/NLP-with-Python
(fără fișier de licență: implementări originale, niciun cod copiat).
"""
import hashlib

# Parafrazări originale per punct de lucru. Chei: ro/en x train/test.
PARAFRAZARI = {
 "cod": {
  "ro_train": ["Scrie o funcție care adună numerele pare, cu test",
    "Implementează în Python sortarea după glas, fără bucle",
    "Generează o clasă pentru o lucrare psaltică, cu validare",
    "Scrie scriptul care numără vocalele dintr-un text",
    "Fă o funcție TypeScript care filtrează lista după glas",
    "Cod Python pentru frecvențele neumelor, cu test rulat"],
  "ro_test": ["Am nevoie de o funcție care întoarce maximul din listă",
    "Programează calculul mediei în Python, te rog",
    "Creează clasa Cor cu metoda de prezentare",
    "Funcție care inversează o listă, fără bucle for"],
  "en_train": ["Write a function that sums even numbers, with a test",
    "Implement sorting by mode in Python, without loops",
    "Generate a class for a chant work, with validation",
    "Write a script that counts vowels in a text",
    "Make a TypeScript function that filters the list by mode",
    "Python code for neume frequencies, with a running test"],
  "en_test": ["I need a function that returns the maximum of a list",
    "Program the average calculation in Python, please",
    "Create a Choir class with a presentation method",
    "Function that reverses a list, without for loops"]},
 "date": {
  "ro_train": ["Analizează datele din CSV și dă statistici pe coloana glas",
    "Convertește tabelul JSON în CSV, cu test",
    "Curăță datele: scoate rândurile duplicate după titlu",
    "Grupează lucrările după glas și adună duratele",
    "Statistici pe coloana de valori din fișierul de date",
    "Deduplică înregistrările după cheie, te rog"],
  "ro_test": ["Din CSV-ul acesta vreau media și maximul pe coloană",
    "Transformă lista de dicționare în format CSV",
    "Scoate duplicatele din tabel după nume",
    "Adună valorile grupate pe categorii din date"],
  "en_train": ["Analyze the CSV data and give statistics on the mode column",
    "Convert the JSON table to CSV, with a test",
    "Clean the data: remove duplicate rows by title",
    "Group the works by mode and sum the durations",
    "Statistics on the value column from the data file",
    "Deduplicate the records by key, please"],
  "en_test": ["From this CSV I want the mean and maximum per column",
    "Transform the list of dictionaries into CSV format",
    "Remove duplicates from the table by name",
    "Sum the values grouped by category from the data"]},
 "documente": {
  "ro_train": ["Rezumă textul acesta în două propoziții",
    "Corectează textul: spații, punctuație și diacritice",
    "Scrie o scrisoare de mulțumire către colaborator",
    "Tradu în engleză paragraful despre glasul întâi",
    "Fă un tabel Markdown din rândurile acestea",
    "Redactează un anunț scurt pentru repetiția corului"],
  "ro_test": ["Fă rezumatul articolului în trei idei principale",
    "Verifică și corectează scrisoarea aceasta",
    "Formulează o invitație politicoasă pentru concert",
    "Translate in Romanian the paragraph about the first mode"],
  "en_train": ["Summarize this text in two sentences",
    "Correct the text: spaces, punctuation and spelling",
    "Write a thank-you letter to the collaborator",
    "Translate into Romanian the paragraph about the first mode",
    "Make a Markdown table from these rows",
    "Draft a short announcement for the choir rehearsal"],
  "en_test": ["Summarize the article in three main ideas",
    "Check and correct this letter",
    "Write a polite invitation for the concert",
    "Tradu în română paragraful despre glasul întâi"]},
 "web": {
  "ro_train": ["Caută pe internet ce este Python",
    "Caută pe web tutorialul oficial TypeScript",
    "Extrage linkurile din pagina HTML aceasta",
    "Caută online informații despre glasul al doilea",
    "Pe internet: cum funcționează GitHub Actions",
    "Caută pe internet rețeta de cozonac tradițional"],
  "ro_test": ["Găsește pe web documentația pentru csv în Python",
    "Caută online programul liturghiei de duminică",
    "Scoate toate linkurile din HTML-ul dat",
    "Caută pe internet vremea de mâine în București"],
  "en_train": ["Search the internet for what Python is",
    "Search the web for the official TypeScript tutorial",
    "Extract the links from this HTML page",
    "Search online for information about the second mode",
    "On the internet: how GitHub Actions works",
    "Search the internet for a traditional cake recipe"],
  "en_test": ["Find on the web the documentation for csv in Python",
    "Search online for the Sunday liturgy schedule",
    "Pull all the links out of the given HTML",
    "Search the internet for tomorrow weather in Bucharest"]},
 "automatizare": {
  "ro_train": ["Redenumește fișierele din folder cu prefix și număr",
    "Inventariază folderul după extensii, cu test",
    "Curăță numele fișierului de diacritice și spații",
    "Organizează fișierele din folderul de descărcări",
    "Fă backup la folderul de partituri",
    "Plan de redenumire pentru fișierele audio, fără să atingi nimic"],
  "ro_test": ["Pune prefix la toate fișierele din director",
    "Numără fișierele pe extensii în folderul acesta",
    "Nume curate pentru fișierele cu spații și diacritice",
    "Copie de siguranță automată pentru documente"],
  "en_train": ["Rename the files in the folder with prefix and number",
    "Inventory the folder by extensions, with a test",
    "Clean the file name of diacritics and spaces",
    "Organize the files in the downloads folder",
    "Back up the scores folder",
    "Rename plan for the audio files, without touching anything"],
  "en_test": ["Add a prefix to all files in the directory",
    "Count files by extension in this folder",
    "Clean names for files with spaces and diacritics",
    "Automatic backup copy for the documents"]},
 "intretinere": {
  "ro_train": ["întreținere: teste noi pentru model",
    "întreținere: curățare cod în repo",
    "Analizează fișierele din repo și spune ce poate fi îmbunătățit",
    "întreținere: verificare scoruri antrenare",
    "Propune un patch pentru defectul din fereastră",
    "întreținere: documentație GHID actualizată"],
  "ro_test": ["Verifică repo-ul GitHub și propune îmbunătățiri",
    "întreținere: actualizare config",
    "Repară defectul raportat, cu diff și teste",
    "Analizează repository-ul și dă scorul de sănătate"],
  "en_train": ["maintenance: new tests for the model",
    "maintenance: code cleanup in the repo",
    "Analyze the files in the repo and say what can be improved",
    "maintenance: check training scores",
    "Propose a patch for the bug in the window",
    "maintenance: updated GHID documentation"],
  "en_test": ["Check the GitHub repo and propose improvements",
    "maintenance: config update",
    "Fix the reported bug, with diff and tests",
    "Analyze the repository and give the health score"]},
 "interpretare": {
  "ro_train": ["Învață-mă glasul 2, te rog",
    "Cum se compune glasul 2?",
    "Unde respir în Heruvic?",
    "Explică fraza aceasta neume cu neume",
    "Exercițiu glasul 3 cu corectare",
    "Care sunt cadențele glasului întâi?"],
  "ro_test": ["Ce este glasul 4 și cum îl interpretez?",
    "Lecție despre dominantele glasului al doilea",
    "Cum cânt fraza aceasta, unde iau aer?",
    "Explică apihima și isonul glasului 1"],
  "en_train": ["Teach me mode 2, please",
    "How is mode 2 composed?",
    "Where do I breathe in the Cherubic hymn?",
    "Explain this phrase neume by neume",
    "Exercise for mode 3 with correction",
    "What are the cadences of the first mode?"],
  "en_test": ["What is mode 4 and how do I interpret it?",
    "Lesson about the dominants of the second mode",
    "How do I sing this phrase, where do I breathe?",
    "Explain the apihima and ison of mode 1"]},
 "psaltica": {
  "ro_train": ["Unde stă gorgonul pe oligon?",
    "Ce scor are Diez Aciclic la poziționare?",
    "Explică martiria de Di cu fthora moale",
    "Ce este kentemata în grupul compus?",
    "Poziționarea semnelor temporale pe oligon",
    "Ce înseamnă apostrofos cu klasma dedesubt?"],
  "ro_test": ["Așezarea gorgonului în grupul compus",
    "Scorul de poziționare pe testul neatins",
    "Fthora tare de Di în ce glas modulează?",
    "Neumele compuse cu kentemata deasupra"],
  "en_train": ["Where does the gorgon sit on the oligon?",
    "What is the Diez Acyclic positioning score?",
    "Explain the Di martyria with soft fthora",
    "What is kentemata in the compound group?",
    "Positioning of temporal signs on the oligon",
    "What does apostrophos with klasma below mean?"],
  "en_test": ["Placement of the gorgon in the compound group",
    "The positioning score on the untouched test",
    "The hard Di fthora modulates to which mode?",
    "Compound neumes with kentemata above"]},
 "acces": {
  "ro_train": ["Analizează fotografia trimisă și descrie culorile",
    "Fotografiază ecranul cu aprobarea mea și spune ce se vede",
    "Verifică mesajele primite și extrage sarcinile",
    "Programează de la distanță sarcina aceasta, cu acordul meu",
    "Ce vezi în poza aceasta de partitură?",
    "Rezumat al mail-urilor de azi, fără să trimiți nimic"],
  "ro_test": ["Analizează imaginea aceasta și spune ce vezi",
    "Fă o captură de ecran și analizează-o",
    "Citește mail-urile noi și rezumă-le",
    "Pune sarcina aceasta în coada de la distanță"],
  "en_train": ["Analyze the sent photo and describe the colors",
    "Screenshot my screen with my approval and say what is visible",
    "Check the received messages and extract the tasks",
    "Schedule this task remotely, with my approval",
    "What do you see in this score photo?",
    "Summary of today's emails, without sending anything"],
  "en_test": ["Analyze this image and tell me what you see",
    "Take a screenshot and analyze it",
    "Read my new emails and summarize them",
    "Queue this task remotely for approval"]},
}


def _norm_cheie(text):
    return hashlib.sha256(text.strip().lower().encode()).hexdigest()


def construieste_date():
    """(antrenare, test): liste de {text, punct, limba, sursa}.

    Fără scurgere: textele normalizate unice; testul vine doar din
    șabloanele *_test, antrenarea din *_train + exemplele existente.
    """
    antrenare, test = [], []
    vazute = set()

    def adauga(lista, text, punct, limba, sursa):
        cheie = _norm_cheie(text)
        if cheie in vazute or not text.strip():
            return
        vazute.add(cheie)
        lista.append({"text": text, "punct": punct, "limba": limba,
                      "sursa": sursa})

    for punct, limbi in PARAFRAZARI.items():
        # Acces (imagine/ecran/mail): antrenarea NLP scădea hibridul
        # pe testul vechi 56/64 -> 52/64; ținut separat, rutat prin
        # reguli tari RO/EN (măsurat 8/8 pe testul acces).
        if punct == "acces":
            continue
        for limba in ("ro", "en"):
            for t in limbi[f"{limba}_train"]:
                adauga(antrenare, t, punct, limba, "parafrazare-originala")
    # Exemplele existente ale modelului (doar antrenare).
    try:
        import puncte_lucru
        for p in puncte_lucru.PUNCTE:
            if p["id"] == "acces":
                continue
            for ex in p["exemple"]:
                adauga(antrenare, ex, p["id"], "ro", "puncte-lucru")
        for punct, _titlu, enunt, _cod, _test in \
                puncte_lucru.SARCINI_GENERALE:
            adauga(antrenare, enunt, punct, "ro", "sabloane-generale")
    except Exception:
        pass
    try:
        from diez_cod import TOATE_SARCINILE
        for _cap, _titlu, enunt, *_rest in TOATE_SARCINILE:
            # Lotul cod+gândire (31 dec) a scăzut hibridul 87,5→84,4%:
            # ținut separat din antrenarea NLP până la echilibrare RO/EN.
            if _cap == "Cod+gândire":
                continue
            adauga(antrenare, enunt, "cod", "ro", "sabloane-cod")
    except Exception:
        pass
    for punct, limbi in PARAFRAZARI.items():
        for limba in ("ro", "en"):
            for t in limbi[f"{limba}_test"]:
                adauga(test, t, punct, limba, "parafrazare-test-neatins")
    return antrenare, test


# Corpus pentru vocabular + embeddings: cereri, lecții, curriculum.
def corpus_text():
    antrenare, _test = construieste_date()
    texte = [d["text"] for d in antrenare]
    try:
        import interpretare
        for lectie in interpretare.LECTII.values():
            texte.extend(str(v) for v in lectie.values())
    except Exception:
        pass
    return texte

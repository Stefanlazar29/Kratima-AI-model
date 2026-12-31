#!/usr/bin/env python3
"""Puncte de lucru Diez v1.0 — instrument ușor, nu doar psaltică.

Stefan: „Eu aș vrea ca el să fie un model ușor de folosit în mai multe
puncte de lucru, nu doar psaltică.”

Șapte puncte de lucru, alegere dintr-un clic în fereastră, fiecare cu
exemple gata de apăsat în română simplă. Rutarea e automată după cerere
(`detecteaza`), fără ca Stefan să aleagă modelul: sheet-ul arată punctul
ales. Un link GitHub rutează întotdeauna la Întreținere GitHub, niciodată
la căutare web.

Șabloanele generale de mai jos (date, documente, automatizare, cod
TypeScript, web) sunt originale, fără bucle for/while, fiecare rulată cu
test la generare, ca restul șabloanelor diez-cod: codul verificat intră
în memoria activă și tensorii KD64 cresc.
Doar librărie standard Python.
"""
import re, unicodedata

PUNCTE = [
    {"id": "cod", "nume": "Cod", "icon": "💻",
     "descriere": "Python și TypeScript, cod verificat prin test",
     "exemple": [
         "Scrie frecvente(xs) fără bucle, cu test",
         "Scrie o clasă Psalt cu nume și glas, validare în setter",
         "Generează o interfață TypeScript pentru o lucrare cu titlu și glas",
         "Scrie pare(xs) fără bucle, cu test"]},
    {"id": "date", "nume": "Date și fișiere", "icon": "📊",
     "descriere": "CSV/JSON/text: curățare, grupare, statistici, conversii",
     "exemple": [
         "Analizează un CSV: scrie csv_statistici(text, coloana) cu număr, "
         "sumă, medie, minim și maxim, cu test",
         "Convertește JSON în CSV: scrie json_in_csv(randuri), cu test",
         "Deduplică rândurile după o cheie: scrie deduplica(randuri, cheie), "
         "cu test",
         "Grupează și adună pe categorii: scrie grupare_suma(randuri, cheie, "
         "valoare), cu test"]},
    {"id": "documente", "nume": "Documente și text", "icon": "📝",
     "descriere": "Rezumat, corectare, traducere RO/EN, scrisori",
     "exemple": [
         "Rezumă un text: scrie rezumat(text, 2) cu propozițiile importante, "
         "cu test",
         "Fă un tabel Markdown din rânduri: scrie tabel_markdown(randuri), "
         "cu test",
         "Corectează textul, spații și punctuație: scrie curata_text(text), "
         "cu test",
         "Scrie o scrisoare scurtă de mulțumire către un colaborator"]},
    {"id": "web", "nume": "Web și căutare", "icon": "🌐",
     "descriere": "Căutare cu citări verificate, linkuri reale",
     "exemple": [
         "Caută pe internet: what is Python programming language",
         "Caută pe internet: Python tutorial w3schools",
         "Extrage linkurile dintr-o pagină HTML: scrie linkuri_din_html(html), "
         "cu test"]},
    {"id": "automatizare", "nume": "Automatizare", "icon": "⚙️",
     "descriere": "Scripturi de folder/fișiere, redenumire, backup",
     "exemple": [
         "Redenumește fișierele dintr-un folder cu prefix și număr, întâi "
         "planul fără să atingă nimic, cu test",
         "Inventariază un folder după extensii: scrie inventar_folder(folder), "
         "cu test",
         "Curăță numele unui fișier: scrie curata_nume(nume) fără diacritice "
         "și spații, cu test"]},
    {"id": "intretinere", "nume": "Întreținere GitHub", "icon": "🔧",
     "descriere": "Analizează un repo, propune patch cu diff, teste, aprobare",
     "exemple": [
         "întreținere: teste noi",
         "întreținere: curățare cod",
         "întreținere: verificare scoruri antrenare",
         "Analizează fișierele din https://github.com/Stefanlazar29/"
         "Kratima-model și spune ce ar putea fi îmbunătățit"]},
    {"id": "interpretare", "nume": "Învață interpretarea", "icon": "🎓",
     "descriere": "Lecții pe glasuri, frază neume cu neume, respirație, "
                  "cadențe, exerciții cu corectare citată",
     "exemple": [
         "Învață-mă glasul 2",
         "Explică fraza aceasta: ison, oligon cu gorgon, apostrofos, "
         "klasma, martirie",
         "Unde respir în Heruvic?",
         "Exercițiu glasul 2"]},
    {"id": "contabilitate", "nume": "Calcule și contabilitate", "icon": "🧮",
     "descriere": "TVA, salarii, facturi, balanță, amortizare, rate, buget",
     "exemple": [
         "Calculează TVA pentru 1000 lei",
         "Salariu brut 5000, cât e netul?",
         "Scrie o factură cu linii și TVA, cu test",
         "Rată lunară pentru credit 100000, dobândă 6%, 360 luni"]},
    {"id": "business", "nume": "Business Analyst", "icon": "📈",
     "descriere": "Contabilitate avansată, predicții cu backtest, "
                  "pipeline-uri ETL, raport KPI/anomalii",
     "exemple": [
         "Fă o balanță de verificare cu rulaje și solduri finale, cu test",
         "Prognoză vânzări pentru seria [1000, 1100, 1050, 1200, "
         "1300, 1250, 1400, 1500]",
         "Pipeline ETL: curăță CSV-ul și agregă pe oraș",
         "Raport business analyst cu KPI și anomalii pentru "
         "[500, 520, 510, 540, 560, 555, 590, 610]"]},
    {"id": "agenti", "nume": "Creare agenți AI", "icon": "🤖",
     "descriere": "Agenți cu unelte, memorie, plan, coordonator de subagenți",
     "exemple": [
         "Creează un agent AI cu unelte, memorie și verificare",
         "Coordonator de subagenți cu dependențe, fără bucle",
         "Agent TypeScript cu unelte tipate"]},
    {"id": "structuri", "nume": "Structuri și gândire", "icon": "🧱",
     "descriere": "Graf, arbore, coadă de priorități, DAG, logică, matrici",
     "exemple": [
         "Scrie o structură de graf cu BFS și DFS, cu test",
         "Arbore binar de căutare cu inserare și parcurgere",
         "Sarcină de gândire: optimizare rucsac cu verificare"]},
    {"id": "acces", "nume": "Imagine, ecran, mail", "icon": "👁️",
     "descriere": "Analiză imagine, captură ecran cu aprobare, mail/mesaje, coadă de la distanță max 5",
     "exemple": [
         "Analizează imaginea aceasta",
         "Aprob captura de ecran",
         "Analizează mail-urile (exemplu sintetic)",
         "Sarcină de la distanță: scrie frecvente(xs) cu test"]},
    {"id": "psaltica", "nume": "Psaltică", "icon": "🎵",
     "descriere": "Poziționare, glasuri, neume, corpus cu citări",
     "exemple": [
         "Unde stă gorgonul pe oligon?",
         "Ce scor are Diez Aciclic?",
         "Scrie o clasă Heruvic care moștenește Cantare, cu polimorfism"]},
]

PUNCT_DUPA_ID = {p["id"]: p for p in PUNCTE}

_LINK_GITHUB = re.compile(
    r"github\.com[/:]([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?"
    r"(?=[\s\"')\]]|$|/)")


def normalizeaza(text):
    s = unicodedata.normalize("NFKD", (text or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def repo_din_link(text):
    """'owner/repo' dintr-un link GitHub din cerere, sau None."""
    m = _LINK_GITHUB.search(text or "")
    return f"{m.group(1)}/{m.group(2)}" if m else None


# Cuvinte-cheie per punct, pe text normalizat (fără diacritice).
# Ordinea contează: întreținere și psaltică înaintea genericului „scrie”.
_REGULI = [
    ("acces", ("captura de ecran", "screenshot", "analizeaza imaginea",
               "imaginea aceasta", "poza aceasta", "mail-uri", "mailuri",
               "mesajele mele", "inbox", "de la distanta",
               "coada de sarcini", "ecranul meu", "this image",
               "my new emails", "emails", "queue this task",
               "remotely", "analyze this image")),
    ("intretinere", ("intretinere:", "intretinere -", "github",
                     "analizeaza fisierele", "analizeaza repo",
                     "ce ar putea fi imbunatatit", "ce poate fi imbunatatit",
                     "imbunatatiri pentru repo", "patch", "commit")),
    ("date", ("csv", "json in csv", "deduplic", "grupare_suma",
              "grupeaza si aduna", "statistici pe", "analizeaza un csv",
              "analizeaza datele", "curata datele", "randuri duplicate",
              "convertește", "converteste")),
    ("documente", ("rezuma", "rezumat", "scrisoare", "tradu", "traducere",
                   "corecteaza textul", "tabel markdown", "corectare text",
                   "formuleaza", "redacteaza")),
    ("automatizare", ("redenumeste fisierele", "redenumire fisiere",
                      "inventariaza", "inventar_folder", "folder",
                      "backup", "curata_nume", "nume de fisier",
                      "organizeaza fisierele")),
    ("web", ("cauta pe internet", "cauta pe web", "cautare pe internet",
             "linkuri_din_html", "extrage linkurile", "pe internet:")),
    ("interpretare", ("invata-ma", "invat interpretarea", "interpretare",
                      "explica fraza", "unde respir", "lectie",
                      "exercitiu", "raspuns exercitiul", "cum interpretez",
                      "cadentele glasului", "martirii si modulatii",
                      "cum se compune glasul", "cum se compune glas",
                      "din ce se compune glasul", "compunerea glasului",
                      "cum e glasul", "cum este glasul", "ce e glasul",
                      "ce este glasul", "dominantele glasului",
                      "isonul glasului", "scara glasului",
                      "apihima glasului", "cadenta finala")),
    ("psaltica", ("gorgon", "oligon", "kentem", "martiri", "neume",
                  "psaltic", "glasul", "glasuri", "heruvic", "axion",
                  "pozitionare", "diez aciclic", "ison", "apostrofos")),
    ("contabilitate", ("tva", "salariu", "contabil", "factura",
                       "balanta", "amortizare", "dobanda", "buget",
                       "contributii", "rata lunara")),
    ("agenti", ("agent ai", "subagenti", "coordonator", "multi-agent",
                "creare agenti", "agent cu unelte")),
    ("structuri", ("structura de graf", "arbore binar", "coada de prioritati",
                   "dag", "puzzle", "optimizare rucsac", "matrici numpy")),
    ("cod", ("cod", "python", "typescript", "functi", "clasa", "clase",
             "script", "program", "algoritm", "def ", "fara bucle",
             "interfata typescript", "oop", "setter", "mostenire",
             "scrie", "genereaza", "implementeaza")),
]


_POZITIONARE = ("pozition", "asezarea", "asezare", "unde sta",
                "unde se pune", "grup compus", "grupul compus",
                "scor diez aciclic", "scorul diez aciclic",
                "ce scor are diez", "tensori kd64", "deasupra oligon",
                "sub oligon", "peste oligon")


def este_pozitionare(cerere):
    """Cerere reală de poziționare (Diez Aciclic), nu orice întrebare
    psaltică. „Cum se compune glasul 2?” NU e poziționare — e lecție
    de interpretare (defect raportat de Stefan, 31 dec 2026)."""
    t = normalizeaza(cerere)
    return any(k in t for k in _POZITIONARE)


_GLAS_LECTIE = re.compile(
    r"(cum se compune|din ce se compune|compunerea|cum e|cum este|"
    r"ce e|ce este|explica|invata|lectie|dominant|cadent|ison|scara|"
    r"apihima|finala|interpretez|interpretarea)[^.?!]{0,40}"
    r"glas(ul)?\s*[1-8]"
    r"|glas(ul)?\s*[1-8][^.?!]{0,40}"
    r"(cum|ce|care|de ce|dominant|cadent|ison|scara|apihima|finala|"
    r"compune|interpretez)")
_COD_MARKERI = ("scrie", "clasa", "functi", "python", "typescript",
                "script", "cod", "program", "setter", "interfata")


def _detecteaza_reguli(cerere, mesaje=None):
    """Punctul de lucru al cererii, automat. Întoarce dict cu id/nume/motiv.

    Un link GitHub în cerere (sau în mesajul anterior, când cererea e
    „Analizează fișierele…”) rutează la Întreținere GitHub, niciodată la
    căutare web — defectul raportat de Stefan pe 31 decembrie 2026.
    """
    repo = repo_din_link(cerere)
    if not repo and mesaje:
        anterioare = [m.get("content", "") for m in mesaje
                      if m.get("role") == "user"][:-1]
        t = normalizeaza(cerere)
        if any(k in t for k in ("analizeaza", "fisierele", "imbunatatit",
                                "repo", "el", "acesta", "acel")):
            repo = next((r for r in map(repo_din_link,
                                         reversed(anterioare)) if r), None)
    if repo:
        p = PUNCT_DUPA_ID["intretinere"]
        return {"id": p["id"], "nume": p["nume"], "icon": p["icon"],
                "repo": repo,
                "motiv": f"link GitHub în cerere ({repo}) → întreținere, "
                         "nu căutare web"}
    t = normalizeaza(cerere)
    # Întrebare de glas/interpretare -> lecție, chiar fără „învață-mă”
    # („cum se compune glasul 2?”). Cererea de cod cu glas rămâne cod.
    if _GLAS_LECTIE.search(t) and not any(k in t for k in _COD_MARKERI):
        p = PUNCT_DUPA_ID["interpretare"]
        return {"id": p["id"], "nume": p["nume"], "icon": p["icon"],
                "repo": None,
                "motiv": "întrebare despre compunerea/interpretarea "
                         "glasului → lecție, nu poziționare"}
    for punct_id, cuvinte in _REGULI:
        gasit = next((k for k in cuvinte if normalizeaza(k) in t), None)
        if gasit:
            p = PUNCT_DUPA_ID[punct_id]
            return {"id": p["id"], "nume": p["nume"], "icon": p["icon"],
                    "repo": None, "motiv": f"cererea vorbește despre "
                                           f"„{gasit}”"}
    p = PUNCT_DUPA_ID["cod"]
    return {"id": p["id"], "nume": p["nume"], "icon": p["icon"],
            "repo": None, "motiv": "cerere generală; încep cu cod/verificare, "
                                   "spune punctul de lucru dacă e altceva"}


# 12 șabloane generale originale (date/documente/automatizare/cod/web),
# fără bucle for/while, fiecare cu test rulat la generare.
# Format: (punct_id, titlu, enunț, cod, test)
SARCINI_GENERALE = [
    ("date", "Statistici CSV (date)",
     "Scrie csv_statistici(text, coloana): număr, sumă, medie, minim, maxim.",
     "import csv, io\n"
     "def csv_statistici(text, coloana):\n"
     "    randuri = list(csv.DictReader(io.StringIO(text)))\n"
     "    valori = list(map(lambda r: float(r[coloana]), randuri))\n"
     "    return {'numar': len(valori), 'suma': sum(valori),\n"
     "            'media': sum(valori) / len(valori) if valori else 0.0,\n"
     "            'minim': min(valori) if valori else None,\n"
     "            'maxim': max(valori) if valori else None}",
     "s = csv_statistici('nume,glas\\nAxion,2\\nHeruvic,4\\n', 'glas')\n"
     "assert s == {'numar': 2, 'suma': 6.0, 'media': 3.0, 'minim': 2.0, "
     "'maxim': 4.0}"),
    ("date", "JSON în CSV (date)",
     "Scrie json_in_csv(randuri): listă de dicționare -> text CSV.",
     "import csv, io\n"
     "def json_in_csv(randuri):\n"
     "    coloane = list(randuri[0]) if randuri else []\n"
     "    iesire = io.StringIO()\n"
     "    scriitor = csv.DictWriter(iesire, fieldnames=coloane)\n"
     "    scriitor.writeheader()\n"
     "    list(map(scriitor.writerow, randuri))\n"
     "    return iesire.getvalue().replace('\\r\\n', '\\n')",
     "assert json_in_csv([{'nume': 'Axion', 'glas': 2}]) == "
     "'nume,glas\\nAxion,2\\n'"),
    ("date", "Deduplicare rânduri (date)",
     "Scrie deduplica(randuri, cheie): prima apariție rămâne, restul pleacă.",
     "def deduplica(randuri, cheie):\n"
     "    vazute = {}\n"
     "    list(map(lambda r: vazute.setdefault(r[cheie], r), randuri))\n"
     "    return list(vazute.values())",
     "assert deduplica([{'id': 1, 'v': 'a'}, {'id': 1, 'v': 'b'}, "
     "{'id': 2, 'v': 'c'}], 'id') == [{'id': 1, 'v': 'a'}, {'id': 2, 'v': 'c'}]"),
    ("date", "Grupare cu sumă (date)",
     "Scrie grupare_suma(randuri, cheie, valoare): total pe categorie.",
     "def grupare_suma(randuri, cheie, valoare):\n"
     "    categorii = sorted({r[cheie] for r in randuri})\n"
     "    return {c: sum(map(lambda r: r[valoare],\n"
     "                        filter(lambda r: r[cheie] == c, randuri)))\n"
     "            for c in categorii}",
     "assert grupare_suma([{'glas': 2, 'n': 3}, {'glas': 2, 'n': 4}, "
     "{'glas': 1, 'n': 5}], 'glas', 'n') == {1: 5, 2: 7}"),
    ("documente", "Rezumat extractiv (documente)",
     "Scrie rezumat(text, n=2): cele mai importante n propoziții, în ordine.",
     "import re\nfrom collections import Counter\n"
     "def rezumat(text, n=2):\n"
     "    propozitii = list(filter(None, map(str.strip,\n"
     "                        re.split(r'(?<=[.!?])\\s+', text))))\n"
     "    frecvente = Counter(re.findall(r'[a-z]+', text.lower()))\n"
     "    scor = lambda p: sum(map(frecvente.get,\n"
     "                             re.findall(r'[a-z]+', p.lower())))\n"
     "    alese = sorted(range(len(propozitii)),\n"
     "                   key=lambda i: -scor(propozitii[i]))[:n]\n"
     "    return ' '.join(map(lambda i: propozitii[i], sorted(alese)))",
     "t = ('Diez scrie cod verificat prin test. Codul verificat intră în "
     "memorie. Vremea e rece azi.')\n"
     "r = rezumat(t, 2)\nassert 'cod' in r and 'Vremea' not in r"),
    ("documente", "Tabel Markdown (documente)",
     "Scrie tabel_markdown(randuri): listă de dicționare -> tabel Markdown.",
     "def tabel_markdown(randuri):\n"
     "    coloane = list(randuri[0]) if randuri else []\n"
     "    cap = '| ' + ' | '.join(coloane) + ' |'\n"
     "    linie = '| ' + ' | '.join(['---'] * len(coloane)) + ' |'\n"
     "    corp = list(map(lambda r: '| ' + ' | '.join(\n"
     "        map(lambda c: str(r[c]), coloane)) + ' |', randuri))\n"
     "    return '\\n'.join([cap, linie] + corp)",
     "assert tabel_markdown([{'nume': 'Axion', 'glas': 2}]) == "
     "'| nume | glas |\\n| --- | --- |\\n| Axion | 2 |'"),
    ("documente", "Corectare text (documente)",
     "Scrie curata_text(text): spații duble și punctuație așezate corect.",
     "import re\n"
     "def curata_text(text):\n"
     "    t = re.sub(r'\\s+', ' ', text.strip())\n"
     "    t = re.sub(r'\\s+([,.;:!?])', r'\\1', t)\n"
     "    return re.sub(r'([,.;:!?])(?=[A-Za-z])', r'\\1 ', t)",
     "assert curata_text('  Bună   ziua ,Stefan ! ') == 'Bună ziua, Stefan!'"),
    ("automatizare", "Plan de redenumire (automatizare)",
     "Scrie plan_renumire(nume, prefix): perechi (vechi, nou), fără atingere.",
     "import os\n"
     "def plan_renumire(nume, prefix):\n"
     "    ordonate = sorted(nume)\n"
     "    return list(map(lambda p: (p[1],\n"
     "        f'{prefix}-{p[0]:03d}{os.path.splitext(p[1])[1]}'),\n"
     "        enumerate(ordonate, 1)))",
     "assert plan_renumire(['b.mp3', 'a.mp3'], 'cantare') == "
     "[('a.mp3', 'cantare-001.mp3'), ('b.mp3', 'cantare-002.mp3')]"),
    ("automatizare", "Redenumire în folder, întâi planul (automatizare)",
     "Scrie redenumeste(folder, prefix, uscat=True): plan sau redenumire reală.",
     "import os\n"
     "def redenumeste(folder, prefix, uscat=True):\n"
     "    nume = sorted(filter(lambda n: os.path.isfile(\n"
     "        os.path.join(folder, n)), os.listdir(folder)))\n"
     "    plan = list(map(lambda p: (p[1],\n"
     "        f'{prefix}-{p[0]:03d}{os.path.splitext(p[1])[1]}'),\n"
     "        enumerate(nume, 1)))\n"
     "    if not uscat:\n"
     "        list(map(lambda p: os.rename(os.path.join(folder, p[0]),\n"
     "                                     os.path.join(folder, p[1])), plan))\n"
     "    return plan",
     "import os, tempfile\n"
     "d = tempfile.mkdtemp()\n"
     "list(map(lambda n: open(os.path.join(d, n), 'w').close(), "
     "['b.txt', 'a.txt']))\n"
     "plan = redenumeste(d, 'doc')\n"
     "assert plan[0] == ('a.txt', 'doc-001.txt')\n"
     "assert sorted(os.listdir(d)) == ['a.txt', 'b.txt']  # uscat: neatins\n"
     "redenumeste(d, 'doc', uscat=False)\n"
     "assert sorted(os.listdir(d)) == ['doc-001.txt', 'doc-002.txt']"),
    ("automatizare", "Inventar folder pe extensii (automatizare)",
     "Scrie inventar_folder(folder): extensie -> număr de fișiere.",
     "import os\nfrom collections import Counter\n"
     "def inventar_folder(folder):\n"
     "    extensii = map(lambda n: os.path.splitext(n)[1].lower() or '(fara)',\n"
     "                   filter(lambda n: os.path.isfile(\n"
     "                       os.path.join(folder, n)), os.listdir(folder)))\n"
     "    return dict(Counter(extensii))",
     "import os, tempfile\n"
     "d = tempfile.mkdtemp()\n"
     "list(map(lambda n: open(os.path.join(d, n), 'w').close(), "
     "['a.mp3', 'b.mp3', 'c.pdf']))\n"
     "assert inventar_folder(d) == {'.mp3': 2, '.pdf': 1}"),
    ("cod", "Interfață TypeScript (cod)",
     "Scrie interfata_ts(nume, campuri): textul unei interfețe TypeScript.",
     "def interfata_ts(nume, campuri):\n"
     "    linii = list(map(lambda c: f'  {c[0]}: {c[1]};', campuri))\n"
     "    return 'interface ' + nume + ' {\\n' + '\\n'.join(linii) + '\\n}'",
     "ts = interfata_ts('Lucrare', [('titlu', 'string'), ('glas', 'number')])\n"
     "assert ts == 'interface Lucrare {\\n  titlu: string;\\n  glas: number;\\n}'"),
    ("web", "Linkuri din HTML (web)",
     "Scrie linkuri_din_html(html): toate href-urile, în ordine, fără dubluri.",
     "import re\n"
     "def linkuri_din_html(html):\n"
     "    gasite = re.findall(r'href=[\"\\']([^\"\\']+)[\"\\']', html)\n"
     "    return list(dict.fromkeys(gasite))",
     "assert linkuri_din_html('<a href=\"/a\">x</a><a href=\"/b\">y</a>"
     "<a href=\"/a\">z</a>') == ['/a', '/b']"),
    ("automatizare", "Curățare nume fișier (automatizare)",
     "Scrie curata_nume(nume): fără diacritice/spații, păstrează extensia.",
     "import os, re, unicodedata\n"
     "def curata_nume(nume):\n"
     "    baza, extensie = os.path.splitext(nume)\n"
     "    fara = unicodedata.normalize('NFKD', baza)\n"
     "    ascii_baza = ''.join(filter(lambda c: not unicodedata.combining(c),\n"
     "                                fara))\n"
     "    slug = re.sub(r'[^A-Za-z0-9]+', '-', ascii_baza).strip('-').lower()\n"
     "    return slug + extensie.lower()",
     "assert curata_nume('Cântare psaltică 01.MP3') == 'cantare-psaltica-01.mp3'"),
]

# Rutare cerere -> index în SARCINI_GENERALE (cheile lungi bat genericul).
RUTARE_GENERALE = [
    ("csv_statistici", 0), ("statistici csv", 0), ("analizeaza un csv", 0),
    ("csv:", 0), ("medie minim maxim", 0),
    ("json_in_csv", 1), ("json in csv", 1), ("json->csv", 1),
    ("converteste json", 1),
    ("deduplica", 2), ("deduplic", 2), ("randuri duplicate", 2),
    ("grupare_suma", 3), ("grupeaza si aduna", 3), ("suma pe categorii", 3),
    ("total pe categorie", 3),
    ("rezumat", 4), ("rezuma un text", 4), ("rezuma textul", 4),
    ("tabel_markdown", 5), ("tabel markdown", 5),
    ("curata_text", 6), ("corecteaza textul", 6), ("corectare text", 6),
    ("plan_renumire", 7), ("plan de redenumire", 7),
    ("redenumeste", 8), ("redenumire fisiere", 8),
    ("redenumeste fisierele", 8),
    ("inventar_folder", 9), ("inventariaza", 9), ("inventar folder", 9),
    ("interfata_ts", 10), ("interfata typescript", 10),
    ("linkuri_din_html", 11), ("linkuri din html", 11),
    ("extrage linkurile", 11),
    ("curata_nume", 12), ("curata numele", 12), ("nume de fisier curat", 12),
]


def detecteaza(cerere, mesaje=None):
    """Rutare automată hibridă: reguli tari + NLP RO/EN (nlp/).

    Regulile tari (link GitHub, întrebare de glas -> lecție) câștigă
    întotdeauna. Altfel decide clasificatorul NLP când e încrezător
    (>= 0,3); sub prag rămân regulile pe cuvinte-cheie. Măsurat pe
    test neatins: reguli 50% -> NLP 84,4% -> hibrid 87,5%
    (nlp/rezultate-nlp.json). Rezultatul poartă analiza NLP pentru
    sheet: limbă, intenție, încredere, sentiment.
    """
    punct = _detecteaza_reguli(cerere, mesaje)
    try:
        from nlp.clasificator import analizeaza
        nlp = analizeaza(cerere)
    except Exception:
        return punct
    punct = dict(punct)
    punct["nlp"] = {k: nlp[k] for k in
                    ("limba", "limba_incredere", "intentie", "punct",
                     "punct_incredere", "sentiment")}
    tare = bool(punct.get("repo")) or "lecție" in punct.get("motiv", "") \
        or punct["id"] in ("contabilitate", "agenti", "structuri", "acces")
    if not tare and nlp["punct_incredere"] >= 0.3 \
            and nlp["punct"] in PUNCT_DUPA_ID \
            and nlp["punct"] != punct["id"]:
        p = PUNCT_DUPA_ID[nlp["punct"]]
        punct.update({"id": p["id"], "nume": p["nume"],
                      "icon": p["icon"],
                      "motiv": f"NLP ({nlp['limba'].upper()}, intenție "
                               f"{nlp['intentie']}, încredere "
                               f"{nlp['punct_incredere']:.0%})"})
    return punct

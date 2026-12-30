#!/usr/bin/env python3
"""Sistem local de scriere cod și sarcini, antrenat să scrie sarcini.

- Rulează local pe CPU, scrie sarcini structurate + cod pe disc.
- Curriculum: cele 400 de exemple de programare Kratima (10 limbaje) antrenează
  un clasificator de concept (naive Bayes pe cuvinte) evaluat pe testul neatins;
  planul pe capitole urmează structura The Python Tutorial
  (https://docs.python.org/3.15/tutorial/index.html, Python 3.15.3),
  cu sarcini ORIGINALE, nu text copiat. Codul generat e în stil fără bucle
  (comprehensions, map/filter, funcții de librărie), verificat AST: fără
  For/While în eșantioanele livrate, și rulat pe Python-ul local (3.12.3).
- Aplicarea în Kratima de producție rămâne cu acordul creatorului Stefan:
  sistemul propune și scrie local, nu aplică singur.
"""
import ast, json, os, re, sys
from collections import Counter, defaultdict

CAPITOLE = [
    "1. Deschiderea apetitului", "2. Folosirea interpretorului Python",
    "3. Introducere informală", "4. Instrumente de control al fluxului",
    "5. Structuri de date", "6. Module", "7. Intrare și ieșire",
    "8. Erori și excepții", "9. Clase", "10. Tur al librăriei standard I",
    "11. Tur al librăriei standard II", "12. Medii virtuale și pachete",
    "13. Ce urmează?", "14. Editare interactivă și istoric",
    "15. Aritmetică în virgulă mobilă: probleme și limite",
    "16. Anexă",
]

# Sarcini originale (câte 2 per capitol), soluții fără bucle, cu teste.
SARCINI = [
    (0, "Suma pătratelor", "Scrie suma_patrate(n): suma pătratelor 1..n, fără bucle.",
     "def suma_patrate(n):\n    return sum(map(lambda k: k * k, range(1, n + 1)))",
     "assert suma_patrate(4) == 30"),
    (0, "Note unice", "Scrie unice(note): notele distincte, în ordine alfabetică.",
     "def unice(note):\n    return sorted(set(note))",
     "assert unice(['Ni','Pa','Ni','Vu']) == ['Ni','Pa','Vu']"),
    (1, "Ultimul rezultat", "Scrie dublu(x) și verifică-l ca în interpretor.",
     "def dublu(x):\n    return x * 2",
     "assert dublu(21) == 42"),
    (1, "Argumente", "Scrie salut(nume='psalt'): întoarce salutul.",
     "def salut(nume='psalt'):\n    return f'Bucură-te, {nume}!'",
     "assert salut() == 'Bucură-te, psalt!'"),
    (2, "Text repetat", "Scrie repeta(text, n): textul repetat cu spațiu.",
     "def repeta(text, n):\n    return ' '.join([text] * n)",
     "assert repeta('amin', 3) == 'amin amin amin'"),
    (2, "Feliere", "Scrie mijloc(s): șirul fără primul și ultimul caracter.",
     "def mijloc(s):\n    return s[1:-1]",
     "assert mijloc('Kratima') == 'ratim'"),
    (3, "Semnul numărului", "Scrie semn(x): 'pozitiv'/'negativ'/'zero', fără bucle.",
     "def semn(x):\n    return 'pozitiv' if x > 0 else 'negativ' if x < 0 else 'zero'",
     "assert semn(-2) == 'negativ' and semn(0) == 'zero'"),
    (3, "Filtrare glasuri", "Scrie pare(xs): elementele pare, prin comprehension.",
     "def pare(xs):\n    return [x for x in xs if x % 2 == 0]",
     "assert pare([1,2,3,4]) == [2,4]"),
    (4, "Frecvențe", "Scrie frecvente(xs): dicționar valoare -> număr apariții.",
     "from collections import Counter\ndef frecvente(xs):\n    return dict(Counter(xs))",
     "assert frecvente(['a','b','a']) == {'a':2,'b':1}"),
    (4, "Grupare pe glas", "Scrie pe_glas(perechi): glas -> lista titlurilor.",
     "from collections import defaultdict\ndef pe_glas(perechi):\n    d = defaultdict(list)\n    list(map(lambda p: d[p[0]].append(p[1]), perechi))\n    return dict(d)",
     "assert pe_glas([(1,'A'),(1,'B'),(2,'C')]) == {1:['A','B'],2:['C']}"),
    (5, "Import selectiv", "Scrie radacina(x) folosind math.sqrt importat.",
     "from math import sqrt\ndef radacina(x):\n    return sqrt(x)",
     "assert radacina(81) == 9.0"),
    (5, "Numele modulului", "Scrie este_main(nume): True doar pentru '__main__'.",
     "def este_main(nume):\n    return nume == '__main__'",
     "assert este_main('__main__') and not este_main('kratima')"),
    (6, "Formatare", "Scrie linie(glas, titlu): 'Glas {glas}: {titlu}'.",
     "def linie(glas, titlu):\n    return f'Glas {glas}: {titlu}'",
     "assert linie(2, 'Heruvic') == 'Glas 2: Heruvic'"),
    (6, "JSON rotund", "Scrie dus_intors(d): dicționarul trecut prin JSON.",
     "import json\ndef dus_intors(d):\n    return json.loads(json.dumps(d))",
     "assert dus_intors({'a':[1,2]}) == {'a':[1,2]}"),
    (7, "Împărțire sigură", "Scrie imparte(a,b): a/b sau None la b=0, cu try.",
     "def imparte(a, b):\n    try:\n        return a / b\n    except ZeroDivisionError:\n        return None",
     "assert imparte(6,3) == 2.0 and imparte(1,0) is None"),
    (7, "Validare", "Scrie verifica_glas(g): ridică ValueError în afara 1..8.",
     "def verifica_glas(g):\n    if not 1 <= g <= 8:\n        raise ValueError('glas invalid')\n    return g",
     "assert verifica_glas(8) == 8"),
    (8, "Clasă Neumă", "Scrie clasa Neuma cu nume și treaptă, repr scurt.",
     "class Neuma:\n    def __init__(self, nume, treapta):\n        self.nume, self.treapta = nume, treapta\n    def __repr__(self):\n        return f'{self.nume}({self.treapta})'",
     "assert repr(Neuma('oligon',1)) == 'oligon(1)'"),
    (8, "Moștenire", "Scrie clasa Martirie(Neuma) cu notă.",
     "class Neuma:\n    def __init__(self, nume):\n        self.nume = nume\nclass Martirie(Neuma):\n    def __init__(self, nota):\n        super().__init__('martirie')\n        self.nota = nota",
     "assert Martirie('Ni').nume == 'martirie'"),
    (9, "Căi", "Scrie extensia(cale): sufixul fișierului, cu pathlib.",
     "from pathlib import PurePath\ndef extensia(cale):\n    return PurePath(cale).suffix",
     "assert extensia('axion.byzx') == '.byzx'"),
    (9, "Aleatoriu fix", "Scrie alege(xs, samanta): element determinist.",
     "import random\ndef alege(xs, samanta):\n    return random.Random(samanta).choice(xs)",
     "assert alege([10,20,30], 7) in (10,20,30)"),
    (10, "Cozi", "Scrie rotit(xs): lista rotită cu o poziție, cu deque.",
     "from collections import deque\ndef rotit(xs):\n    d = deque(xs); d.rotate(1); return list(d)",
     "assert rotit([1,2,3]) == [3,1,2]"),
    (10, "Statistici", "Scrie media(xs) cu statistics.fmean.",
     "from statistics import fmean\ndef media(xs):\n    return fmean(xs)",
     "assert media([2,4]) == 3.0"),
    (11, "Versiune", "Scrie versiune_majora(): majorul Python-ului curent.",
     "import sys\ndef versiune_majora():\n    return sys.version_info.major",
     "assert versiune_majora() == 3"),
    (11, "Mediu", "Scrie in_venv(prefix, baza): True dacă diferă.",
     "def in_venv(prefix, baza):\n    return prefix != baza",
     "assert in_venv('/v','/usr') and not in_venv('/usr','/usr')"),
    (12, "Compunere", "Scrie compune(f,g): funcția f∘g.",
     "def compune(f, g):\n    return lambda x: f(g(x))",
     "assert compune(lambda x: x+1, lambda x: x*2)(3) == 7"),
    (12, "Memoizare", "Scrie patrat_memo(n) cu functools.lru_cache.",
     "from functools import lru_cache\n@lru_cache(maxsize=None)\ndef patrat_memo(n):\n    return n * n",
     "assert patrat_memo(9) == 81"),
    (13, "Istoric", "Scrie ultimele(xs, n): ultimele n elemente.",
     "def ultimele(xs, n):\n    return xs[-n:] if n else []",
     "assert ultimele([1,2,3], 2) == [2,3]"),
    (13, "Completare", "Scrie completeaza(prefix, optiuni): potrivirile.",
     "def completeaza(prefix, optiuni):\n    return [o for o in optiuni if o.startswith(prefix)]",
     "assert completeaza('ol', ['oligon','ison']) == ['oligon']"),
    (14, "Rotunjire", "Scrie aproape(a,b): egalitate aproximativă.",
     "from math import isclose\ndef aproape(a, b):\n    return isclose(a, b, rel_tol=1e-9)",
     "assert aproape(0.1+0.2, 0.3)"),
    (14, "Zecimale", "Scrie suma_exacta(): Decimal('0.1')+Decimal('0.2').",
     "from decimal import Decimal\ndef suma_exacta():\n    return Decimal('0.1') + Decimal('0.2')",
     "assert str(suma_exacta()) == '0.3'"),
    (15, "Tipuri", "Scrie tipul(x): numele tipului.",
     "def tipul(x):\n    return type(x).__name__",
     "assert tipul(64) == 'int'"),
    (15, "Octeți", "Scrie lungime64(b): True dacă exact 64 de octeți.",
     "def lungime64(b):\n    return len(b) == 64",
     "assert lungime64(bytes(64)) and not lungime64(bytes(63))"),
]


def fara_bucle(cod: str) -> bool:
    arbore = ast.parse(cod)
    return not any(isinstance(n, (ast.For, ast.While, ast.AsyncFor))
                   for n in ast.walk(arbore))


def ruleaza_sarcina(cod: str, test: str) -> bool:
    spatiu = {}
    exec(compile(cod, "<sarcina>", "exec"), spatiu)
    exec(compile(test, "<test>", "exec"), spatiu)
    return True


def antreneaza_clasificator(cale_antrenare, cale_test):
    """Naive Bayes pe cuvinte: prezice categoria/limbajul din cerere."""
    def incarca(cale):
        date = []
        for linie in open(cale, encoding="utf-8"):
            d = json.loads(linie)
            text = " ".join(m["content"] for m in d["messages"] if m["role"] == "user")
            date.append((re.findall(r"[a-zA-Z_][a-zA-Z0-9_]{2,}", text.lower()),
                         d["meta"]["categorie"]))
        return date
    antrenare, test = incarca(cale_antrenare), incarca(cale_test)
    clase = sorted({c for _, c in antrenare})
    contor = {c: Counter() for c in clase}; total = Counter()
    for cuvinte, c in antrenare:
        contor[c].update(cuvinte); total[c] += len(cuvinte)
    vocabular = len({w for c in clase for w in contor[c]})
    prior = {c: sum(1 for _, cc in antrenare if cc == c) / len(antrenare) for c in clase}
    corecte = 0
    for cuvinte, c in test:
        scoruri = {}
        for cl in clase:
            import math
            scoruri[cl] = math.log(prior[cl]) + sum(
                math.log((contor[cl][w] + 1) / (total[cl] + vocabular))
                for w in cuvinte)
        corecte += max(scoruri, key=scoruri.get) == c
    return {"antrenare": len(antrenare), "test": len(test), "clase": clase,
            "acuratete_categorie": round(corecte / max(len(test), 1), 4)}


def main():
    aici = os.path.dirname(os.path.abspath(__file__))
    iesire_locala = os.path.join(os.path.dirname(aici), "sarcini-locale")
    os.makedirs(iesire_locala, exist_ok=True)
    rezultate = []
    for i, (cap, titlu, enunt, cod, test) in enumerate(SARCINI):
        ok_bucle = fara_bucle(cod)
        try:
            ok_rulare = ruleaza_sarcina(cod, test)
            eroare = None
        except Exception as e:  # raportat cinstit, nu ascuns
            ok_rulare, eroare = False, repr(e)
        sarcina = {"id": f"sarcina-{i+1:02d}", "capitol": CAPITOLE[cap],
                   "titlu": titlu, "enunt": enunt, "cod": cod, "test": test,
                   "fara_bucle_ast": ok_bucle, "rulat_ok": ok_rulare,
                   "eroare": eroare, "python_local": sys.version.split()[0],
                   "sursa_plan": "https://docs.python.org/3.15/tutorial/index.html"}
        rezultate.append(sarcina)
        with open(os.path.join(iesire_locala, f"sarcina-{i+1:02d}.json"),
                  "w", encoding="utf-8") as f:
            json.dump(sarcina, f, ensure_ascii=False, indent=1)
    baza = os.path.expanduser("~/workspace/kratima-antrenare/programare")
    clasif = None
    if os.path.exists(os.path.join(baza, "antrenare-programare.jsonl")):
        clasif = antreneaza_clasificator(
            os.path.join(baza, "antrenare-programare.jsonl"),
            os.path.join(baza, "test-programare.jsonl"))
    raport = {
        "sarcini_generate": len(rezultate),
        "fara_bucle": sum(r["fara_bucle_ast"] for r in rezultate),
        "rulate_ok": sum(r["rulat_ok"] for r in rezultate),
        "python_local": sys.version.split()[0],
        "documentatie_tinta": "Python 3.15.3 (tutorial); codul e testat pe local",
        "clasificator_curriculum": clasif,
        "capitole": CAPITOLE,
    }
    with open(os.path.join(aici, "sarcini-esantion.json"), "w", encoding="utf-8") as f:
        json.dump({"raport": raport, "sarcini": rezultate}, f,
                  ensure_ascii=False, indent=1)
    print(json.dumps(raport, ensure_ascii=False, indent=1))
    return raport


if __name__ == "__main__":
    main()

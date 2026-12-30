#!/usr/bin/env python3
"""Diez Cod — sistemul local antrenat să scrie cod și sarcini.

Trei părți, toate locale, fără descărcări:
1. Clasificator TF-IDF + naive Bayes (cuvinte, bigrame, n-grame de caractere)
   antrenat pe curriculumul de programare Kratima: prezice limbajul/categoria
   și tipul cererii (scrie/explică/corectează/exercițiu/traduce).
2. Regăsire (retrieval) TF-IDF cosinus peste exemplele de antrenare: răspunsul
   cel mai apropiat, citat ca exemplu, nu prezentat ca gândire nouă.
3. Generator de cod pe șabloane verificate: 56 de sarcini originale Python
   fără bucle (AST fără For/While), fiecare rulată cu test la generare;
   sheet de sarcină: cerere → pași → cod → teste → scor.

Limite cinstite: nu e un LLM. Nu inventează cod arbitrar; scrie cod din
șabloanele învățate, adaptează numele funcției cerut și spune când nu știe.
Aplicarea în producție rămâne cu acordul creatorului Stefan.
"""
import ast, json, math, os, re, unicodedata
from collections import Counter

from sistem_cod_local import SARCINI, CAPITOLE, fara_bucle, ruleaza_sarcina

# 24 de sarcini noi (originale, fără bucle), peste cele 32 existente.
SARCINI_NOI = [
    (3, "Numără vocale", "Scrie vocale(s): numărul vocalelor din șir.",
     "def vocale(s):\n    return sum(map(s.lower().count, 'aeiou'))",
     "assert vocale('Kratima') == 3"),
    (3, "Inversează lista", "Scrie invers(xs): lista inversată, fără bucle.",
     "def invers(xs):\n    return xs[::-1]",
     "assert invers([1,2,3]) == [3,2,1]"),
    (4, "Maxim cu cheie", "Scrie cel_mai_lung(cuvinte): cuvântul cel mai lung.",
     "def cel_mai_lung(cuvinte):\n    return max(cuvinte, key=len)",
     "assert cel_mai_lung(['pa','oligon','ni']) == 'oligon'"),
    (4, "Sortează pe glas", "Scrie ordonat(lucrari): sortate după glas, apoi titlu.",
     "def ordonat(lucrari):\n    return sorted(lucrari, key=lambda l: (l[0], l[1]))",
     "assert ordonat([(2,'B'),(1,'A')]) == [(1,'A'),(2,'B')]"),
    (4, "Împerechere", "Scrie perechi(note, trepte): listă de perechi zip.",
     "def perechi(note, trepte):\n    return list(zip(note, trepte))",
     "assert perechi(['Pa','Vu'],[0,9]) == [('Pa',0),('Vu',9)]"),
    (4, "Enumerare", "Scrie numerotate(xs): [(1,x),...] cu enumerate.",
     "def numerotate(xs):\n    return list(enumerate(xs, 1))",
     "assert numerotate(['a','b']) == [(1,'a'),(2,'b')]"),
    (5, "Aplatizare", "Scrie aplatizeaza(xss): o singură listă, cu chain.",
     "from itertools import chain\ndef aplatizeaza(xss):\n    return list(chain.from_iterable(xss))",
     "assert aplatizeaza([[1,2],[3]]) == [1,2,3]"),
    (9, "Produs cartezian mic", "Scrie combinatii(a,b): toate perechile.",
     "from itertools import product\ndef combinatii(a, b):\n    return list(product(a, b))",
     "assert combinatii([1],[2,3]) == [(1,2),(1,3)]"),
    (3, "Toate pozitive", "Scrie toate_pozitive(xs): all peste generator.",
     "def toate_pozitive(xs):\n    return all(map(lambda x: x > 0, xs))",
     "assert toate_pozitive([1,2]) and not toate_pozitive([1,-1])"),
    (3, "Există glas", "Scrie exista(xs, g): any peste egalitate.",
     "def exista(xs, g):\n    return any(map(lambda x: x == g, xs))",
     "assert exista([1,2,3], 2) and not exista([1], 8)"),
    (2, "Inițiale", "Scrie initiale(nume): inițialele cu punct.",
     "def initiale(nume):\n    return '.'.join(map(lambda c: c[0], nume.split())) + '.'",
     "assert initiale('Stefan Lazar') == 'S.L.'"),
    (2, "Curăță spații", "Scrie curata(s): spații multiple reduse la unul.",
     "def curata(s):\n    return ' '.join(s.split())",
     "assert curata('  a   b ') == 'a b'"),
    (6, "Tabel text", "Scrie randuri(perechi): linii 'nume: valoare'.",
     "def randuri(perechi):\n    return '\\n'.join(map(lambda p: f'{p[0]}: {p[1]}', perechi))",
     "assert randuri([('glas',2)]) == 'glas: 2'"),
    (7, "Primul valid", "Scrie primul(xs, implicit=None): primul element sau implicit.",
     "def primul(xs, implicit=None):\n    return next(iter(xs), implicit)",
     "assert primul([5,6]) == 5 and primul([]) is None"),
    (8, "Dataclass glas", "Scrie dataclass Lucrare(titlu, glas) cu repr automat.",
     "from dataclasses import dataclass\n@dataclass\nclass Lucrare:\n    titlu: str\n    glas: int",
     "assert Lucrare('Axion',2).glas == 2"),
    (9, "Hash scurt", "Scrie amprenta(text): primele 8 hex din sha256.",
     "import hashlib\ndef amprenta(text):\n    return hashlib.sha256(text.encode()).hexdigest()[:8]",
     "assert len(amprenta('kratima')) == 8"),
    (10, "Mediana", "Scrie mediana(xs) cu statistics.median.",
     "from statistics import median\ndef mediana(xs):\n    return median(xs)",
     "assert mediana([1,3,2]) == 2"),
    (10, "Suma cumulată", "Scrie cumulat(xs): sume parțiale, accumulate.",
     "from itertools import accumulate\ndef cumulat(xs):\n    return list(accumulate(xs))",
     "assert cumulat([1,2,3]) == [1,3,6]"),
    (12, "Curry mic", "Scrie aduna_la(n): funcție care adaugă n.",
     "def aduna_la(n):\n    return lambda x: x + n",
     "assert aduna_la(5)(2) == 7"),
    (12, "Filtrare cu predicat", "Scrie pastreaza(xs, pred): filter ca listă.",
     "def pastreaza(xs, pred):\n    return list(filter(pred, xs))",
     "assert pastreaza([1,2,3], lambda x: x>1) == [2,3]"),
    (14, "Procent", "Scrie procent(parte, total): procent cu o zecimală.",
     "def procent(parte, total):\n    return round(100 * parte / total, 1) if total else 0.0",
     "assert procent(1,4) == 25.0 and procent(1,0) == 0.0"),
    (15, "Împărțire în loturi", "Scrie loturi(xs, n): liste de câte n, fără bucle.",
     "def loturi(xs, n):\n    return list(map(lambda i: xs[i:i+n], range(0, len(xs), n)))",
     "assert loturi([1,2,3,4,5],2) == [[1,2],[3,4],[5]]"),
    (4, "Diferență mulțimi", "Scrie lipsa(a,b): elementele din a care nu sunt în b.",
     "def lipsa(a, b):\n    return sorted(set(a) - set(b))",
     "assert lipsa(['Pa','Vu','Ga'],['Vu']) == ['Ga','Pa']"),
    (6, "Citire linii sigure", "Scrie linii(text): liniile nevide, fără spații la capete.",
     "def linii(text):\n    return list(filter(None, map(str.strip, text.splitlines())))",
     "assert linii(' a \\n\\nb') == ['a','b']"),
]
TOATE_SARCINILE = SARCINI + SARCINI_NOI

# Cuvinte-cheie de rutare cerere -> sarcină (index în TOATE_SARCINILE).
RUTARE = [
    ("suma patrat", 0), ("patrate", 0), ("unice", 1), ("distinct", 1),
    ("dublu", 2), ("salut", 3), ("repeta", 4), ("mijloc", 5), ("felier", 5),
    ("semn", 6), ("pare", 7), ("frecvent", 8), ("grup", 9), ("pe glas", 9),
    ("radacina", 10), ("sqrt", 10), ("main", 11), ("format", 12),
    ("json", 13), ("imparte", 14), ("impartire sigura", 14), ("valid", 15),
    ("clasa neuma", 16), ("mostenire", 17), ("martirie", 17),
    ("extensi", 18), ("sufix", 18), ("aleator", 19), ("rotit", 20),
    ("deque", 20), ("media", 21), ("versiune", 22), ("venv", 23),
    ("compune", 24), ("memo", 25), ("ultimele", 26), ("complet", 27),
    ("aproape", 28), ("isclose", 28), ("zecimal", 29), ("decimal", 29),
    ("tipul", 30), ("64 de octeti", 31), ("lungime64", 31),
    ("vocal", 32), ("invers", 33), ("cel mai lung", 34), ("sort", 35),
    ("ordon", 35), ("zip", 36), ("imperech", 36), ("enumerate", 37),
    ("numerot", 37), ("aplatiz", 38), ("chain", 38), ("cartezian", 39),
    ("combinati", 39), ("toate pozitive", 40), ("exista", 41),
    ("initiale", 42), ("curata", 43), ("spatii", 43), ("tabel", 44),
    ("primul", 45), ("dataclass", 46), ("hash", 47), ("amprenta", 47),
    ("mediana", 48), ("cumulat", 49), ("accumulate", 49), ("curry", 50),
    ("aduna la", 50), ("predicat", 51), ("filter", 51), ("procent", 52),
    ("loturi", 53), ("diferenta", 54), ("lipsa", 54), ("linii", 55),
]


def normalizeaza(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def trasaturi(text):
    s = normalizeaza(text)
    cuvinte = re.findall(r"[a-z_][a-z0-9_]{1,}", s)
    f = Counter(cuvinte)
    f.update(a + " " + b for a, b in zip(cuvinte, cuvinte[1:]))
    t = re.sub(r"\s+", " ", s)
    f.update("c" + t[i:i + n] for n in (3, 4, 5)
             for i in range(len(t) - n + 1))
    return f


class Clasificator:
    """TF-IDF + naive Bayes multinomial, alpha=1 (ales prin CV pe antrenare)."""

    def __init__(self):
        self.clase, self.contor, self.total, self.idf, self.prior = [], {}, {}, {}, {}

    def antreneaza(self, documente):  # documente: [(text, eticheta)]
        self.clase = sorted({c for _, c in documente})
        self.contor = {c: Counter() for c in self.clase}
        self.total = Counter(); df = Counter()
        docs = [(trasaturi(t), c) for t, c in documente]
        list(map(lambda fc: (self.contor[fc[1]].update(fc[0]),
                             df.update(fc[0].keys())), docs))
        self.total = {c: sum(self.contor[c].values()) for c in self.clase}
        n = len(docs)
        self.idf = {k: math.log((n + 1) / (v + 1)) + 1 for k, v in df.items()}
        self.prior = {c: sum(1 for _, cc in documente if cc == c) / n
                      for c in self.clase}
        return self

    def scoruri(self, text):
        f = trasaturi(text); vocab = len(self.idf)
        return {cl: math.log(self.prior[cl]) + sum(
            v * self.idf[k] * math.log((self.contor[cl][k] + 1) /
                                       (self.total[cl] + vocab))
            for k, v in f.items() if k in self.idf) for cl in self.clase}

    def prezice(self, text):
        s = self.scoruri(text)
        return max(s, key=s.get) if s else None

    def salveaza(self):
        return {"clase": self.clase,
                "contor": {c: dict(self.contor[c]) for c in self.clase},
                "total": self.total, "idf": self.idf, "prior": self.prior}

    @classmethod
    def incarca(cls, d):
        o = cls(); o.clase = d["clase"]
        o.contor = {c: Counter(d["contor"][c]) for c in o.clase}
        o.total, o.idf, o.prior = d["total"], d["idf"], d["prior"]
        return o


class DiezCod:
    def __init__(self, cale_model=None):
        self.clasif_limbaj = self.clasif_tip = None
        self.exemple = []  # regăsire: [{cerere, raspuns, categorie, tip, vector}]
        if cale_model and os.path.exists(cale_model):
            d = json.load(open(cale_model, encoding="utf-8"))
            self.clasif_limbaj = Clasificator.incarca(d["limbaj"])
            self.clasif_tip = Clasificator.incarca(d["tip"])
            self.exemple = d["exemple"]
            list(map(lambda e: e.update(vector=self._vector(e["cerere"])),
                     self.exemple))

    def _vector(self, text):
        f = trasaturi(text)
        idf = self.clasif_limbaj.idf if self.clasif_limbaj else {}
        v = {k: (1 + math.log(c)) * idf.get(k, 1.0) for k, c in f.items()}
        norma = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {k: x / norma for k, x in v.items()}

    def regaseste(self, cerere, k=1):
        if not self.exemple:
            return []
        q = self._vector(cerere)
        punctate = sorted(
            ((sum(q.get(t, 0) * w for t, w in e["vector"].items()), e)
             for e in self.exemple), key=lambda p: -p[0])
        return [{"scor": round(s, 3), "categorie": e["categorie"],
                 "tip": e["tip"], "raspuns": e["raspuns"]}
                for s, e in punctate[:k] if s > 0.05]

    def genereaza(self, cerere):
        """Sheet de sarcină din șablonul potrivit, verificat prin rulare."""
        c = normalizeaza(cerere)
        potriviri = [(len(kw), idx) for kw, idx in RUTARE if kw in c]
        if not potriviri:
            return None
        idx = max(potriviri)[1]
        cap, titlu, enunt, cod, test = TOATE_SARCINILE[idx]
        # Adaptează numele funcției dacă cererea îl numește explicit.
        m = re.search(r"\b([a-z_][a-z0-9_]{2,})\s*\(", cerere)
        nume_vechi = re.search(r"def ([a-z_][a-z0-9_]*)", cod)
        if m and nume_vechi and m.group(1) != nume_vechi.group(1):
            cod = cod.replace(nume_vechi.group(1), m.group(1))
            test = test.replace(nume_vechi.group(1), m.group(1))
        ok_bucle = fara_bucle(cod)
        try:
            ok_test = ruleaza_sarcina(cod, test); eroare = None
        except Exception as e:
            ok_test, eroare = False, repr(e)
        return {"titlu": titlu, "capitol": CAPITOLE[cap], "enunt": enunt,
                "cod": cod, "test": test, "fara_bucle_ast": ok_bucle,
                "test_rulat_ok": ok_test, "eroare": eroare,
                "scor": 100 if (ok_bucle and ok_test) else 0}

    def raspunde(self, cerere):
        limbaj = self.clasif_limbaj.prezice(cerere) if self.clasif_limbaj else None
        tip = self.clasif_tip.prezice(cerere) if self.clasif_tip else None
        sheet = self.genereaza(cerere)
        apropiate = self.regaseste(cerere, k=1)
        pasi = [f"Înțeleg cererea: limbaj probabil {limbaj or 'necunoscut'}, "
                f"tip {tip or 'necunoscut'} (clasificator antrenat pe curriculum)."]
        if sheet:
            pasi += [f"Aleg șablonul învățat „{sheet['titlu']}” "
                     f"({sheet['capitol']}).",
                     "Scriu codul fără bucle (comprehensions/map/filter).",
                     f"Verific AST fără For/While: {sheet['fara_bucle_ast']}; "
                     f"rulez testul: {sheet['test_rulat_ok']}.",
                     "Propun; aplicarea în producție cere acordul creatorului."]
            text = (f"Sheet de sarcină — {sheet['titlu']}\n\n"
                    f"Pași:\n" + "\n".join(f"{i+1}. {p}" for i, p in enumerate(pasi)) +
                    f"\n\n```python\n{sheet['cod']}\n```\n\n"
                    f"Test rulat: `{sheet['test']}` → "
                    f"{'OK' if sheet['test_rulat_ok'] else 'EȘUAT: ' + str(sheet['eroare'])}"
                    f" · fără bucle: {sheet['fara_bucle_ast']} · scor {sheet['scor']}%")
        elif apropiate:
            pasi.append("Nu am șablon exact; regăsesc cel mai apropiat exemplu "
                        "din antrenare și îl citez ca atare.")
            a = apropiate[0]
            text = (f"Nu am un șablon verificat pentru asta. Cel mai apropiat "
                    f"exemplu din curriculum ({a['categorie']}, {a['tip']}, "
                    f"asemănare {a['scor']}):\n\n{a['raspuns']}\n\n"
                    f"Cinstit: e un exemplu regăsit, nu cod nou gândit. "
                    f"Formulează ca sarcină Python concretă (ex. „scrie "
                    f"frecvente(xs) fără bucle”) și generez cod testat.")
        else:
            text = ("Nu știu încă asta — nu am șablon și nici exemplu apropiat "
                    "în curriculum. Pot scrie cod Python fără bucle pentru "
                    "sarcini concrete (sumă, filtrare, frecvențe, grupare, "
                    "sortare, JSON, clase, statistici…) și explica/corecta "
                    "pe baza curriculumului. Nu inventez răspunsuri.")
        return {"text": text, "limbaj": limbaj, "tip": tip,
                "sheet": sheet, "pasi": pasi, "regasit": apropiate}

#!/usr/bin/env python3
"""Diez Cod — sistemul local antrenat să scrie cod și sarcini.

Trei părți, toate locale, fără descărcări:
1. Clasificator TF-IDF + naive Bayes (cuvinte, bigrame, n-grame de caractere)
   antrenat pe curriculumul de programare Kratima: prezice limbajul/categoria
   și tipul cererii (scrie/explică/corectează/exercițiu/traduce).
2. Regăsire (retrieval) TF-IDF cosinus peste exemplele de antrenare: răspunsul
   cel mai apropiat, citat ca exemplu, nu prezentat ca gândire nouă.
3. Generator de cod pe șabloane verificate: 101 sarcini originale Python
   fără bucle (AST fără For/While), fiecare rulată cu test la generare;
   sheet de sarcină: cerere → pași → cod → teste → scor. Ultimele 15 sunt
   OOP (clase, __init__, atribute de clasă, classmethod/staticmethod,
   moștenire, getters/setters, încapsulare, polimorfism, abstracte,
   compoziție), scrise original pe temele seriei publice
   jimdevops19/PythonOOP (fără licență clară în repo, deci niciun cod
   copiat; repo-ul e citat doar ca sursă de teme).

Limite cinstite: nu e un LLM. Nu inventează cod arbitrar; scrie cod din
șabloanele învățate, adaptează numele funcției cerut și spune când nu știe.
Aplicarea în producție rămâne cu acordul creatorului Stefan.
"""
import ast, json, math, os, re, unicodedata
from collections import Counter

from sistem_cod_local import SARCINI, CAPITOLE, fara_bucle, ruleaza_sarcina
from puncte_lucru import (PUNCT_DUPA_ID, RUTARE_GENERALE, SARCINI_GENERALE,
                          detecteaza as detecteaza_punct)
from gandire_cod import RUTARE_GANDIRE, SARCINI_GANDIRE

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
# 14 sarcini OOP originale (capitolul 9. Clase), pe temele celor 7 capitole
# din jimdevops19/PythonOOP: introducere, constructor & __init__, atribute
# de clasă, class vs static methods, moștenire, getters/setters, principii
# OOP. Repo-ul nu are fișier de licență, deci codul de aici e scris de la
# zero, în domeniul psaltic; sursa e citată doar pentru teme.
SARCINI_OOP = [
    (8, "Clasă și instanță (OOP)",
     "Scrie clasa Psalt(nume, glas) cu metoda prezentare().",
     "class Psalt:\n    def __init__(self, nume, glas):\n"
     "        self.nume = nume\n        self.glas = glas\n"
     "    def prezentare(self):\n"
     "        return f'{self.nume}, glas {self.glas}'",
     "p = Psalt('Stefan', 2)\nassert p.prezentare() == 'Stefan, glas 2'"),
    (8, "Constructor __init__ cu validare (OOP)",
     "Scrie clasa Lucrare(titlu, glas); glasul trebuie să fie 1..8.",
     "class Lucrare:\n    def __init__(self, titlu, glas):\n"
     "        if not 1 <= glas <= 8:\n"
     "            raise ValueError('glasul trebuie sa fie 1..8')\n"
     "        self.titlu = titlu\n        self.glas = glas",
     "assert Lucrare('Axion', 2).glas == 2\n"
     "try:\n    Lucrare('Axion', 9)\n    raise AssertionError('trebuia ValueError')\n"
     "except ValueError:\n    pass"),
    (8, "Atribut de clasă (OOP)",
     "Scrie clasa Neuma cu atributul de clasă sistem='bizantin'.",
     "class Neuma:\n    sistem = 'bizantin'\n"
     "    def __init__(self, nume):\n        self.nume = nume",
     "a, b = Neuma('oligon'), Neuma('ison')\n"
     "assert a.sistem == b.sistem == Neuma.sistem == 'bizantin'"),
    (8, "Contor de instanțe (OOP)",
     "Scrie clasa Partitura care numără câte instanțe s-au creat.",
     "class Partitura:\n    create = 0\n"
     "    def __init__(self, titlu):\n        self.titlu = titlu\n"
     "        Partitura.create += 1",
     "Partitura('Heruvic'); Partitura('Axion')\nassert Partitura.create == 2"),
    (8, "Classmethod, constructor alternativ (OOP)",
     "Scrie Lucrare.din_text('Axion:2') ca classmethod.",
     "class Lucrare:\n    def __init__(self, titlu, glas):\n"
     "        self.titlu = titlu\n        self.glas = glas\n"
     "    @classmethod\n    def din_text(cls, text):\n"
     "        titlu, glas = text.rsplit(':', 1)\n"
     "        return cls(titlu, int(glas))",
     "l = Lucrare.din_text('Axion:2')\nassert (l.titlu, l.glas) == ('Axion', 2)"),
    (8, "Staticmethod (OOP)",
     "Scrie Lucrare.glas_valid(glas) ca staticmethod, fără instanță.",
     "class Lucrare:\n    @staticmethod\n    def glas_valid(glas):\n"
     "        return 1 <= glas <= 8",
     "assert Lucrare.glas_valid(8) and not Lucrare.glas_valid(9)"),
    (8, "Moștenire cu suprascriere (OOP)",
     "Scrie Semn și Gorgon(Semn), cu descriere() suprascrisă.",
     "class Semn:\n    def descriere(self):\n        return 'semn psaltic'\n"
     "class Gorgon(Semn):\n    def descriere(self):\n"
     "        return 'gorgon: injumatateste timpul'",
     "assert Gorgon().descriere().startswith('gorgon')\n"
     "assert isinstance(Gorgon(), Semn)"),
    (8, "super().__init__ (OOP)",
     "Scrie Psalt(Persoana) care cheamă super().__init__(nume).",
     "class Persoana:\n    def __init__(self, nume):\n        self.nume = nume\n"
     "class Psalt(Persoana):\n    def __init__(self, nume, glas):\n"
     "        super().__init__(nume)\n        self.glas = glas",
     "p = Psalt('Stefan', 2)\nassert (p.nume, p.glas) == ('Stefan', 2)"),
    (8, "Getter cu property (OOP)",
     "Scrie clasa Tempo(bpm) cu property secunde_pe_bataie.",
     "class Tempo:\n    def __init__(self, bpm):\n        self.bpm = bpm\n"
     "    @property\n    def secunde_pe_bataie(self):\n"
     "        return 60 / self.bpm",
     "assert Tempo(120).secunde_pe_bataie == 0.5"),
    (8, "Setter cu validare (OOP)",
     "Scrie clasa Volum cu property nivel, setter validat 0..100.",
     "class Volum:\n    def __init__(self, nivel=50):\n        self.nivel = nivel\n"
     "    @property\n    def nivel(self):\n        return self._nivel\n"
     "    @nivel.setter\n    def nivel(self, valoare):\n"
     "        if not 0 <= valoare <= 100:\n"
     "            raise ValueError('nivelul trebuie sa fie 0..100')\n"
     "        self._nivel = valoare",
     "v = Volum(); v.nivel = 80\nassert v.nivel == 80\n"
     "try:\n    v.nivel = 101\n    raise AssertionError('trebuia ValueError')\n"
     "except ValueError:\n    pass"),
    (8, "Încapsulare (OOP)",
     "Scrie clasa Contor cu atribut privat și acces controlat.",
     "class Contor:\n    def __init__(self):\n        self.__valoare = 0\n"
     "    def adauga(self, n=1):\n        self.__valoare += n\n"
     "    @property\n    def valoare(self):\n        return self.__valoare",
     "c = Contor(); c.adauga(3); c.adauga()\nassert c.valoare == 4"),
    (8, "Polimorfism (OOP)",
     "Scrie Gorgon și Argon cu aceeași metodă durata(), folosite uniform.",
     "class Gorgon:\n    def durata(self):\n        return 0.5\n"
     "class Argon:\n    def durata(self):\n        return 2.0\n"
     "def total(semne):\n    return sum(map(lambda s: s.durata(), semne))",
     "assert total([Gorgon(), Argon(), Gorgon()]) == 3.0"),
    (8, "Clasă abstractă (OOP)",
     "Scrie SemnAbstract(ABC) cu metoda abstractă nume().",
     "from abc import ABC, abstractmethod\n"
     "class SemnAbstract(ABC):\n    @abstractmethod\n"
     "    def nume(self):\n        ...\n"
     "class Ison(SemnAbstract):\n    def nume(self):\n        return 'ison'",
     "assert Ison().nume() == 'ison'"),
    (8, "Compoziție (OOP)",
     "Scrie clasa Cor care conține psalți și numără glasurile.",
     "class Psalt:\n    def __init__(self, nume, glas):\n"
     "        self.nume = nume\n        self.glas = glas\n"
     "class Cor:\n    def __init__(self, psalti):\n        self.psalti = psalti\n"
     "    def pe_glas(self, glas):\n"
     "        return sum(map(lambda p: p.glas == glas, self.psalti))",
     "cor = Cor([Psalt('A', 2), Psalt('B', 2), Psalt('C', 1)])\n"
     "assert cor.pe_glas(2) == 2"),
    # Cererea exactă a lui Stefan (31 dec 2026), picată de 3 ori pe LLM
    # cu NameError: name 'e' is not defined; șablon verificat, rutat întâi.
    (8, "Clasă Psalt cu setter validat (OOP)",
     "Scrie clasa Psalt(nume, glas); glasul se validează în setter, 1..8.",
     "class Psalt:\n    def __init__(self, nume, glas):\n"
     "        self.nume = nume\n        self.glas = glas\n"
     "    @property\n    def glas(self):\n        return self._glas\n"
     "    @glas.setter\n    def glas(self, valoare):\n"
     "        if not 1 <= valoare <= 8:\n"
     "            raise ValueError('glasul trebuie sa fie 1..8')\n"
     "        self._glas = valoare",
     "p = Psalt('Stefan', 2)\nassert (p.nume, p.glas) == ('Stefan', 2)\n"
     "p.glas = 5\nassert p.glas == 5\n"
     "try:\n    p.glas = 9\n    raise AssertionError('trebuia ValueError')\n"
     "except ValueError as e:\n    assert '1..8' in str(e)"),
    # Cererea exactă a lui Stefan (31 dec 2026): „Cum scrii o clasa OOP
    # si sa poti calcula in NumPy un vector.” LLM a picat cu
    # NameError: name 'np' is not defined (lipsea importul).
    (8, "Clasă OOP cu vector NumPy",
     "Scrie clasa Vector cu calcul NumPy: sumă, produs scalar, normă, "
     "scalare; import numpy as np la început.",
     "import numpy as np\n"
     "class Vector:\n"
     "    def __init__(self, valori):\n"
     "        self.v = np.array(valori, dtype=float)\n"
     "    def suma(self):\n"
     "        return float(np.sum(self.v))\n"
     "    def produs_scalar(self, altul):\n"
     "        return float(np.dot(self.v, altul.v))\n"
     "    def norma(self):\n"
     "        return float(np.linalg.norm(self.v))\n"
     "    def scalat(self, factor):\n"
     "        return Vector(self.v * factor)",
     "a = Vector([3, 4])\n"
     "assert a.suma() == 7.0 and a.norma() == 5.0\n"
     "assert a.produs_scalar(Vector([1, 2])) == 11.0\n"
     "assert a.scalat(2).v.tolist() == [6.0, 8.0]"),
]
# Șabloane generale pe puncte de lucru (date/documente/automatizare/cod/
# web), originale și verificate ca restul; capitolul sheet-ului e punctul.
SARCINI_PUNCTE = [(f"Punct de lucru: {PUNCT_DUPA_ID[p]['nume']}",
                   titlu, enunt, cod, test)
                  for p, titlu, enunt, cod, test in SARCINI_GENERALE]
SARCINI_GANDIRE_T = [("Cod+gândire", t, e, c, test)
                     for t, e, c, test, _g, _ec in SARCINI_GANDIRE]
TOATE_SARCINILE = (SARCINI + SARCINI_NOI + SARCINI_OOP + SARCINI_PUNCTE
                   + SARCINI_GANDIRE_T)

# Cuvinte-cheie de rutare cerere -> sarcină (index în TOATE_SARCINILE).
RUTARE = [
    ("suma patrat", 0), ("patrate", 0), ("unice", 1), ("distinct", 1),
    ("dublu", 2), ("salut", 3), ("repeta", 4), ("mijloc", 5), ("felier", 5),
    ("semn", 6), ("pare", 7), ("frecvent", 8), ("apariti", 8), ("numara aparitiile", 8), ("grup", 9), ("pe glas", 9),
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
    # OOP (56-69), teme din jimdevops19/PythonOOP, exemple originale.
    ("clasa simpla", 56), ("instanta si metoda", 56),
    ("clase si obiecte", 56), ("oop", 56),
    ("constructor", 57), ("__init__", 57), ("init cu validare", 57),
    ("atribut de clasa", 58), ("atribute de clasa", 58),
    ("contor de instante", 59), ("contor instante", 59), ("contor", 59),
    ("classmethod", 60), ("constructor alternativ", 60),
    ("metoda de clasa", 60),
    ("staticmethod", 61), ("metoda statica", 61),
    ("suprascriere", 62), ("override", 62),
    ("super()", 63), ("super().__init__", 63), ("clasa derivata", 63),
    ("getter", 64), ("property pentru", 64),
    ("setter", 65),
    ("incapsulare", 66), ("atribut privat", 66),
    ("polimorfism", 67),
    ("abstracta", 68), ("metoda abstracta", 68),
    ("compozitie", 69),
    # Psalt + setter: cheile lungi bat genericul ("setter", 65) Volum.
    ("clasa psalt", 70), ("psalt cu nume", 70), ("psalt(nume", 70),
    ("nume si glas", 70), ("nume și glas", 70),
    # NumPy/vector: cheile lungi bat genericul ("oop", 56).
    ("numpy", 71), ("vector", 71), ("produs scalar", 71),
]

_OFFSET_GENERALE = len(SARCINI) + len(SARCINI_NOI) + len(SARCINI_OOP)
RUTARE = RUTARE + [(kw, _OFFSET_GENERALE + i) for kw, i in RUTARE_GENERALE]
_OFFSET_GANDIRE = _OFFSET_GENERALE + len(SARCINI_PUNCTE)
RUTARE = RUTARE + [(kw, _OFFSET_GANDIRE + i) for kw, i in RUTARE_GANDIRE]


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
        if not potriviri and "clasa" in c:
            potriviri = [(5, 56)]  # cerere generică de clasă -> OOP intro
        if not potriviri:
            return None
        idx = max(potriviri)[1]
        cap, titlu, enunt, cod, test = TOATE_SARCINILE[idx]
        # Adaptează numele funcției dacă cererea îl numește explicit.
        m = re.search(r"\b([a-z_][a-z0-9_]{2,})\s*\(", cerere)
        nume_vechi = re.search(r"def ([a-z_][a-z0-9_]*)", cod)
        # Nu redenumi metode (__init__ etc.) și nu lua drept nume nou
        # cuvinte ca super()/print() din cerere.
        if (m and nume_vechi and m.group(1) != nume_vechi.group(1)
                and not nume_vechi.group(1).startswith("_")
                and m.group(1) not in ("super", "print", "len", "range")):
            cod = cod.replace(nume_vechi.group(1), m.group(1))
            test = test.replace(nume_vechi.group(1), m.group(1))
        ok_bucle = fara_bucle(cod)
        try:
            ok_test = ruleaza_sarcina(cod, test); eroare = None
        except Exception as e:
            ok_test, eroare = False, repr(e)
        punct = detecteaza_punct(cerere)
        return {"titlu": titlu,
                "capitol": cap if isinstance(cap, str) else CAPITOLE[cap],
                "punct_lucru": punct, "enunt": enunt,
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

#!/usr/bin/env python3
"""Curriculum de scripturi pentru Diez — exerciții ORIGINALE, verificate.

Surse de studiu (structură/concepte, fără text sau cod copiat):
- Python — Script Programming (Graf, Linner, Lischewski, JSC Jülich, 188 pp.):
  tipuri de date, control, funcții, I/O, excepții, OOP, module, regex.
- Programming TypeScript (Boris Cherny, O'Reilly 2019, 433 pp.): tipuri,
  funcții, clase/interfețe, tipuri avansate, async, design patterns.
FOCUS (corecție Stefan): DOAR Python și TypeScript acum. Cărțile C++
(Margit Antal) și CUDA (NVIDIA) rămân notate ca surse pentru mai târziu,
fără exerciții/loturi în acest pachet.
Extrasele de studiu rămân locale; aici sunt doar exerciții originale.

Verificare: Python rulat cu assert-uri, TypeScript rulat cu bun/node
(fără tsc = fără verificare de tipuri, spus cinstit). Include traduceri
Python↔TypeScript ale aceleiași sarcini, verificate în ambele limbaje.
"""
import json, os, re, shutil, subprocess, sys, tempfile

# (limbaj, temă, cerere, cod original, test/verificare)
EXERCITII = [
    # ---- Python: scripturi (tipuri, funcții, I/O, excepții, OOP, regex)
    ("python", "funcții", "Scrie media(xs) fără bucle.",
     "def media(xs):\n    return sum(xs) / len(xs) if xs else 0.0",
     "assert media([2,4,6]) == 4.0 and media([]) == 0.0"),
    ("python", "dicționare", "Scrie index_glas(lucrari): {glas: [titluri]}.",
     "from collections import defaultdict\ndef index_glas(lucrari):\n"
     "    d = defaultdict(list)\n"
     "    list(map(lambda l: d[l[0]].append(l[1]), lucrari))\n"
     "    return dict(d)",
     "assert index_glas([(2,'A'),(2,'B'),(1,'C')]) == {2:['A','B'],1:['C']}"),
    ("python", "excepții", "Scrie imparte(a,b): None la împărțire la zero.",
     "def imparte(a, b):\n    try:\n        return a / b\n"
     "    except ZeroDivisionError:\n        return None",
     "assert imparte(6,3) == 2.0 and imparte(1,0) is None"),
    ("python", "regex", "Scrie glasuri(text): numerele după cuvântul glas.",
     "import re\ndef glasuri(text):\n"
     "    return list(map(int, re.findall(r'glas\\s*(\\d)', text)))",
     "assert glasuri('glas 2, glas5') == [2,5]"),
    ("python", "OOP", "Clasă Ison cu frecvență și pornire idempotentă.",
     "class Ison:\n    def __init__(self, frecventa):\n"
     "        self.frecventa = frecventa\n        self.pornit = False\n"
     "    def porneste(self):\n        self.pornit = True\n"
     "        return self.frecventa",
     "i = Ison(196); assert i.porneste() == 196 and i.pornit"),
    ("python", "I/O JSON", "Scrie salveaza(d, cale) și incarca(cale) JSON.",
     "import json\ndef salveaza(d, cale):\n"
     "    json.dump(d, open(cale, 'w', encoding='utf-8'))\n"
     "def incarca(cale):\n    return json.load(open(cale, encoding='utf-8'))",
     "import tempfile, os\nc = os.path.join(tempfile.mkdtemp(), 'x.json')\n"
     "salveaza({'glas': 2}, c); assert incarca(c) == {'glas': 2}"),

    ("python", "traducere din TS", "Tradu în Python: frecvente(xs) cu Map.",
     "from collections import Counter\ndef frecvente(xs):\n"
     "    return dict(Counter(xs))",
     "assert frecvente(['a','b','a']) == {'a':2,'b':1}"),
    ("python", "dataclass", "Dataclass Lucrare cu glas implicit 1.",
     "from dataclasses import dataclass\n@dataclass\nclass Lucrare:\n"
     "    titlu: str\n    glas: int = 1",
     "assert Lucrare('Axion', 2).glas == 2 and Lucrare('X').glas == 1"),
    ("python", "generator", "Generator trepte(n): 0,2,4,... fără listă.",
     "def trepte(n):\n    yield from range(0, 2*n, 2)",
     "assert list(trepte(3)) == [0,2,4]"),
    ("python", "decorator", "Decorator dublu care dublează rezultatul.",
     "def dublu(f):\n    return lambda *a: 2 * f(*a)\n"
     "@dublu\ndef suma(a, b):\n    return a + b",
     "assert suma(2, 3) == 10"),
    ("python", "pathlib", "Scrie extensia(cale) cu pathlib.",
     "from pathlib import Path\ndef extensia(cale):\n"
     "    return Path(cale).suffix",
     "assert extensia('axion.byzx') == '.byzx'"),
    ("python", "argparse-script", "Script: parsează --glas cu argparse.",
     "import argparse\ndef parseaza(argv):\n"
     "    p = argparse.ArgumentParser()\n"
     "    p.add_argument('--glas', type=int, default=1)\n"
     "    return p.parse_args(argv).glas",
     "assert parseaza(['--glas','3']) == 3 and parseaza([]) == 1"),
    # ---- TypeScript: tipuri, interfețe, generice, async
    ("typescript", "tipuri", "Funcție medie(xs: number[]): number.",
     "function medie(xs: number[]): number {\n"
     "  return xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : 0;\n}\n"
     "console.log(medie([2, 4, 6]));",
     "4"),
    ("typescript", "interfețe", "Interfață Lucrare + sortează după glas.",
     "interface Lucrare { glas: number; titlu: string }\n"
     "const ordonate = (ls: Lucrare[]): Lucrare[] =>\n"
     "  [...ls].sort((a, b) => a.glas - b.glas || a.titlu.localeCompare(b.titlu));\n"
     "console.log(ordonate([{glas:2,titlu:'B'},{glas:1,titlu:'A'}])"
     ".map(l => l.titlu).join(','));",
     "A,B"),
    ("typescript", "generice", "Funcție generică primul<T>(xs: T[]): T | undefined.",
     "function primul<T>(xs: T[]): T | undefined { return xs[0]; }\n"
     "console.log(primul(['Pa', 'Vu']));",
     "Pa"),
    ("typescript", "uniuni", "Tip Glas = 1|2|3... și etichetă.",
     "type Glas = 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8;\n"
     "const eticheta = (g: Glas): string => `glas ${g}`;\n"
     "console.log(eticheta(2));",
     "glas 2"),
    ("typescript", "async", "Funcție async care așteaptă și întoarce suma.",
     "async function suma(xs: number[]): Promise<number> {\n"
     "  return xs.reduce((a, b) => a + b, 0);\n}\n"
     "suma([1, 2, 3]).then(v => console.log(v));",
     "6"),
    ("typescript", "clase", "Clasă Ison cu stare pornită/oprită.",
     "class Ison {\n  pornit = false;\n"
     "  constructor(public frecventa: number) {}\n"
     "  porneste(): number { this.pornit = true; return this.frecventa; }\n}\n"
     "console.log(new Ison(196).porneste());",
     "196"),
    ("typescript", "traducere din Python", "Tradu în TS: frecvente cu Map.",
     "function frecvente(xs: string[]): Map<string, number> {\n"
     "  const m = new Map<string, number>();\n"
     "  xs.forEach(x => m.set(x, (m.get(x) ?? 0) + 1));\n  return m;\n}\n"
     "console.log(frecvente(['a','b','a']).get('a'));",
     "2"),
    ("typescript", "Record", "Record<string, number> pentru glasuri.",
     "const glasuri: Record<string, number> = { Axion: 2, Heruvic: 3 };\n"
     "console.log(glasuri.Axion);",
     "2"),
    ("typescript", "discriminated union", "Uniune discriminată pe tip de semn.",
     "type Semn = { tip: 'oligon' } | { tip: 'gorgon'; punct: boolean };\n"
     "const descrie = (s: Semn): string => s.tip === 'gorgon' && s.punct\n"
     "  ? 'gorgon punctat' : s.tip;\n"
     "console.log(descrie({ tip: 'gorgon', punct: true }));",
     "gorgon punctat"),
    ("typescript", "readonly", "Interfață readonly + as const.",
     "interface Neuma { readonly nume: string; treapta: number }\n"
     "const n: Neuma = { nume: 'oligon', treapta: 1 };\n"
     "console.log(n.nume);",
     "oligon"),
    ("typescript", "Promise.all", "Promise.all peste sume async.",
     "const suma = async (xs: number[]) => xs.reduce((a, b) => a + b, 0);\n"
     "Promise.all([suma([1, 2]), suma([3])]).then(v => console.log(v.join(',')));",
     "3,3"),
    ("typescript", "script CLI", "Script: citește argumentul --glas din argv.",
     "const i = process.argv.indexOf('--glas');\n"
     "const glas = i >= 0 ? Number(process.argv[i + 1]) : 1;\n"
     "console.log(glas);",
     "1"),
]

def verifica(ex):
    limbaj, tema, cerere, cod, test = ex
    try:
        if limbaj == "python":
            r = subprocess.run([sys.executable, "-c", cod + "\n" + test],
                               capture_output=True, text=True, timeout=15)
            return r.returncode == 0, "rulat"
        if limbaj == "typescript":
            motor = shutil.which("bun") or shutil.which("node")
            if not motor:
                return False, "fără bun/node"
            with tempfile.NamedTemporaryFile("w", suffix=".ts",
                                             delete=False) as f:
                f.write(cod); cale = f.name
            r = subprocess.run([motor, cale], capture_output=True, text=True,
                               timeout=15)
            os.unlink(cale)
            return r.stdout.strip() == test, f"rulat cu {os.path.basename(motor)} (fără tsc)"
    except Exception as e:
        return False, repr(e)
    return False, "limbaj necunoscut"


def loturi():
    """Lot antrenare (primele 8/limbaj) + test neatins (ultimele 4/limbaj)."""
    antrenare, test = [], []
    for limbaj in ("python", "typescript"):
        ex = [e for e in EXERCITII if e[0] == limbaj]
        antrenare += ex[:8]; test += ex[8:]
    return antrenare, test


def scrie_loturi_local():
    folder = os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "date-locale")
    os.makedirs(folder, exist_ok=True)
    antrenare, test = loturi()
    for nume, lot in (("scripturi-antrenare.jsonl", antrenare),
                      ("scripturi-test.jsonl", test)):
        with open(os.path.join(folder, nume), "w", encoding="utf-8") as f:
            for limbaj, tema, cerere, cod, verificare in lot:
                f.write(json.dumps({"messages": [
                    {"role": "user", "content": cerere},
                    {"role": "assistant", "content": f"```{limbaj}\n{cod}\n```"}],
                    "meta": {"categorie": limbaj, "tema": tema,
                             "sursa": "curriculum original scripturi"}},
                    ensure_ascii=False) + "\n")
    return len(antrenare), len(test)


if __name__ == "__main__":
    rezultate = {}
    for ex in EXERCITII:
        ok, cum = verifica(ex)
        rezultate.setdefault(ex[0], []).append(ok)
        print(f"{'OK ' if ok else 'PICAT'} {ex[0]:10} {ex[1]:20} ({cum})")
    print({k: f"{sum(v)}/{len(v)}" for k, v in rezultate.items()})
    print("loturi locale:", scrie_loturi_local())

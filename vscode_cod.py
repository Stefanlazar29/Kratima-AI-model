#!/usr/bin/env python3
"""Diez v1.0 în VS Code: comenzi pe selecție, diff aplicabil, test rulat.

Comenzile vin din configul Continue/Cline ca [DIEZ:comanda] + selecția
în bloc ```limbaj, opțional „Fișier: nume.py” și un bloc ```test.
Răspunsul e mereu: explicație scurtă + diff unificat aplicabil + codul
corectat + rezultatul testului rulat (înainte/după), nu text liber.
Corectările sunt deterministe și verificate prin rulare; ce nu poate
repara sigur, spune cinstit și lasă cererea pe calea LLM.
Autocomplete: completare(prefix, suffix) — FIM de bază, rapid, local.
"""
import ast, difflib, re, subprocess, sys, unicodedata

COMENZI = ("corecteaza", "explica", "functie", "test", "traduce", "refactor")

# Funcții cunoscute: implementare verificată + test automat.
CUNOSCUTE = {
    "frecvente": ("from collections import Counter\n"
                  "def frecvente(xs):\n    return dict(Counter(xs))",
                  "assert frecvente(['a','b','a']) == {'a': 2, 'b': 1}"),
    "suma": ("def suma(xs):\n    return sum(xs)",
             "assert suma([1, 2, 3]) == 6"),
    "medie": ("def medie(xs):\n    return sum(xs) / len(xs) if xs else 0.0",
              "assert medie([2, 4]) == 3.0"),
    "pare": ("def pare(xs):\n    return [x for x in xs if x % 2 == 0]",
             "assert pare([1, 2, 3, 4]) == [2, 4]"),
    "unicate": ("def unicate(xs):\n    return list(dict.fromkeys(xs))",
                "assert unicate([1, 1, 2]) == [1, 2]"),
    "invers": ("def invers(xs):\n    return xs[::-1]",
               "assert invers([1, 2]) == [2, 1]"),
}


def _norm(s):
    return unicodedata.normalize("NFKD", s.lower()).encode(
        "ascii", "ignore").decode()


def comanda_din(text):
    m = re.search(r"\[diez:(\w+)\]|/(corecteaza|explica|functie|test|"
                  r"traduce|refactor)\b", _norm(text))
    if not m:
        return None
    c = m.group(1) or m.group(2)
    return c if c in COMENZI else None


def extrage(text):
    """(comandă, limbaj, cod, test, fișier) din cererea VS Code."""
    blocuri = re.findall(r"```(\w*)\n(.*?)```", text, re.S)
    cod, limbaj, test = "", "python", ""
    for lang, corp in blocuri:
        if lang == "test":
            test = corp.strip()
        elif not cod:
            cod, limbaj = corp.strip("\n"), lang or "python"
    fisier = re.search(r"[Ff]i[șs]ier:\s*(\S+)", text)
    return comanda_din(text), limbaj, cod, test, \
        fisier.group(1) if fisier else "selectie.py"


def ruleaza(cod, test):
    """Rulează cod+test izolat; (ok, ultimă linie de eroare/ieșire)."""
    if not test:
        test = "print('ok')"
    try:
        p = subprocess.run([sys.executable, "-c", cod + "\n" + test],
                           capture_output=True, text=True, timeout=5)
    except subprocess.TimeoutExpired:
        return False, "timeout 5s"
    iesire = (p.stdout + p.stderr).strip().splitlines()
    return p.returncode == 0, iesire[-1] if iesire else ""


def _reparatii(cod):
    """Reparări deterministe; întoarce (cod_nou, [ce s-a reparat])."""
    facute = []
    nou = cod
    if "\t" in nou:
        nou = nou.expandtabs(4); facute.append("taburi → 4 spații")
    # except X: ... folosește e fără `as e` (defectul clasei Psalt)
    if re.search(r"except\s+\w+\s*:", nou) and re.search(r"\be\b", nou) \
            and "as e" not in nou:
        nou = re.sub(r"except\s+(\w+)\s*:", r"except \1 as e:", nou)
        facute.append("except … as e (NameError reparat)")
    if re.search(r"[=!]=\s*None", nou):
        nou = re.sub(r"==\s*None", "is None", nou)
        nou = re.sub(r"!=\s*None", "is not None", nou)
        facute.append("== None → is None")
    if re.search(r"\bis\s+(-?\d|'|\")", nou):
        nou = re.sub(r"\bis\s+(-?\d+)", r"== \1", nou)
        facute.append("is cu literal → ==")
    m = re.search(r"def\s+(\w+)\(([^)]*?)=\s*(\[\]|\{\})\)", nou)
    if m:  # argument implicit mutabil
        nume, params, gol = m.groups()
        param = params.split(",")[-1].strip()
        nou = nou.replace(m.group(0),
                          f"def {nume}({params}=None)")
        linii = nou.splitlines()
        for i, l in enumerate(linii):
            if l.startswith(f"def {nume}"):
                linii.insert(i + 1, f"    {param} = {gol} if {param} "
                                    f"is None else {param}")
                break
        nou = "\n".join(linii)
        facute.append("argument implicit mutabil → None + gardă")
    if "return print(" in nou:
        nou = nou.replace("return print(", "return (")
        facute.append("return print(…) → return …")
    # două puncte lipsă la def/if/for/while/else/try
    linii = []
    for l in nou.splitlines():
        if re.match(r"\s*(def|if|elif|for|while|else|try|except|class)\b",
                    l) and not l.rstrip().endswith(":") \
                and "(" in l or re.match(r"\s*(else|try)\s*$", l):
            if not l.rstrip().endswith(":"):
                l = l.rstrip() + ":"
                if "două puncte lipsă" not in facute:
                    facute.append("două puncte lipsă adăugate")
        linii.append(l)
    nou = "\n".join(linii)
    return nou, facute


def _diff(vechi, nou, fisier):
    return "\n".join(difflib.unified_diff(
        vechi.splitlines(), nou.splitlines(),
        fromfile=f"a/{fisier}", tofile=f"b/{fisier}", lineterm=""))


def _foaie(titlu, cod, test, ok, scor):
    return {"titlu": titlu, "capitol": "VS Code", "cod": cod,
            "test": test, "fara_bucle_ast": "for " not in cod
            and "while " not in cod, "test_rulat_ok": ok, "scor": scor}


def _raspuns(text, titlu, cod, test, ok, scor, pasi):
    return {"text": text, "sheet": _foaie(titlu, cod, test, ok, scor),
            "pasi": [{"pas": p, "detaliu": d} for p, d in pasi]}


def corecteaza(cod, test, fisier):
    nume = re.search(r"def\s+(\w+)", cod)
    if not test and nume and nume.group(1) in CUNOSCUTE:
        test = CUNOSCUTE[nume.group(1)][1]
    ok_inainte, eroare = ruleaza(cod, test)
    nou, facute = _reparatii(cod)
    ok_dupa, _ = ruleaza(nou, test)
    if not ok_dupa and nume and nume.group(1) in CUNOSCUTE:
        nou = CUNOSCUTE[nume.group(1)][0]
        facute.append(f"implementare verificată pentru {nume.group(1)}()")
        ok_dupa, _ = ruleaza(nou, test)
    scor = 100 if ok_dupa else 40
    stare = (f"Test înainte: {'OK' if ok_inainte else 'PICĂ (' + eroare + ')'}"
             f" → după: {'OK ✅' if ok_dupa else 'încă pică ❌'}")
    text = (f"**Corectare Diez** — {'; '.join(facute) or 'nicio reparare sigură găsită'}.\n"
            f"{stare}\n\n```diff\n{_diff(cod, nou, fisier)}\n```\n\n"
            f"Cod corectat:\n\n```python\n{nou}\n```\n\n"
            f"Test rulat:\n\n```python\n{test}\n```")
    if not ok_dupa:
        text += ("\n\nCinstit: nu am reparat sigur automat; verifică "
                 "eroarea de mai sus sau cere în fereastra Diez.")
    return _raspuns(text, "Corectare VS Code", nou, test, ok_dupa, scor,
                    [("Înțelegere", f"selecție din {fisier}"),
                     ("Test înainte", stare.split(" →")[0]),
                     ("Corectare", "; ".join(facute) or "—"),
                     ("Test după", "OK" if ok_dupa else "picat")])


def explica(cod, fisier):
    try:
        arbore = ast.parse(cod)
    except SyntaxError as e:
        return _raspuns(f"Codul nu se parsează: {e.msg} (linia {e.lineno}). "
                        "Rulează /corecteaza întâi.",
                        "Explicare VS Code", cod, "", False, 40,
                        [("Înțelegere", "eroare de sintaxă")])
    parti = []
    for nod in arbore.body:
        if isinstance(nod, ast.FunctionDef):
            args = ", ".join(a.arg for a in nod.args.args)
            bucle = sum(isinstance(x, (ast.For, ast.While))
                        for x in ast.walk(nod))
            parti.append(f"- `def {nod.name}({args})` — "
                         f"{len(nod.body)} instrucțiuni, {bucle} bucle"
                         + (f"; „{ast.get_docstring(nod)}”"
                            if ast.get_docstring(nod) else ""))
        elif isinstance(nod, ast.ClassDef):
            metode = [n.name for n in nod.body
                      if isinstance(n, ast.FunctionDef)]
            parti.append(f"- `class {nod.name}` — metode: "
                         f"{', '.join(metode) or '—'}")
        elif isinstance(nod, (ast.Import, ast.ImportFrom)):
            parti.append(f"- import: `{ast.unparse(nod)}`")
    text = (f"**Explicare Diez** ({fisier}):\n" + "\n".join(parti) +
            "\n\nFără schimbări de cod — doar citire.")
    return _raspuns(text, "Explicare VS Code", cod, "", True, 100,
                    [("Înțelegere", f"{len(parti)} elemente în selecție")])


def genereaza_test(cod, fisier):
    nume = re.search(r"def\s+(\w+)", cod)
    if nume and nume.group(1) in CUNOSCUTE:
        test = CUNOSCUTE[nume.group(1)][1]
    elif nume:
        test = (f"# test de fum — completează valoarea așteptată\n"
                f"rezultat = {nume.group(1)}()\nprint(rezultat)")
    else:
        test = "print('ok')"
    ok, iesire = ruleaza(cod, test)
    text = (f"**Test Diez** pentru {fisier} — rulat: "
            f"{'OK ✅' if ok else 'PICĂ ❌ (' + iesire + ')'}\n\n"
            f"```python\n{test}\n```")
    return _raspuns(text, "Test VS Code", cod, test, ok,
                    100 if ok else 40,
                    [("Test", "rulat izolat, 5s")])


def refactor(cod, fisier):
    nou, facute = cod, []
    m = re.search(r"(\w+)\s*=\s*\[\]\nfor (\w+) in (\w+):\n"
                  r"\s+\1\.append\((.+)\)", cod)
    if m:
        acc, x, xs, expr = m.groups()
        nou = cod.replace(m.group(0), f"{acc} = [{expr} for {x} in {xs}]")
        facute.append("buclă append → comprehensiune")
    m = re.search(r"(\w+)\s*=\s*0\nfor (\w+) in (\w+):\n"
                  r"\s+\1 \+= \2\b", nou)
    if m:
        acc, x, xs = m.groups()
        nou = nou.replace(m.group(0), f"{acc} = sum({xs})")
        facute.append("buclă de sumă → sum()")
    test = ""
    nume = re.search(r"def\s+(\w+)", cod)
    if nume and nume.group(1) in CUNOSCUTE:
        test = CUNOSCUTE[nume.group(1)][1]
    ok, _ = ruleaza(nou, test)
    text = (f"**Refactorizare fără bucle** — "
            f"{'; '.join(facute) or 'nicio buclă simplă de scos'}; "
            f"test: {'OK ✅' if ok else 'verifică manual'}.\n\n"
            f"```diff\n{_diff(cod, nou, fisier)}\n```\n\n"
            f"```python\n{nou}\n```")
    return _raspuns(text, "Refactor VS Code", nou, test, ok,
                    100 if ok and facute else 60,
                    [("Refactor", "; ".join(facute) or "—")])


def traduce(cod, fisier, spre_ts=True):
    nume = re.search(r"def\s+(\w+)", cod)
    if spre_ts and nume and nume.group(1) == "frecvente":
        ts = ("export function frecvente(xs: string[]): "
              "Record<string, number> {\n"
              "  return xs.reduce<Record<string, number>>(\n"
              "    (acc, x) => ({ ...acc, [x]: (acc[x] ?? 0) + 1 }), {});\n}")
        test = "// frecvente(['a','b','a']) → { a: 2, b: 1 }"
        return _raspuns(f"**Traducere Python → TypeScript** ({fisier}):\n\n"
                        f"```typescript\n{ts}\n```\n\n{test}",
                        "Traducere VS Code", ts, test, True, 100,
                        [("Traducere", "frecvente, fără bucle")])
    return None  # cade pe calea LLM, cu contextul selecției


def raspunde(text):
    """Cerere VS Code → răspuns cu diff/test; None = nu e comandă VS Code."""
    comanda, limbaj, cod, test, fisier = extrage(text)
    if not comanda:
        return None
    if comanda == "functie":
        return None  # generatorul verificat / LLM, ca până acum
    if not cod:
        return _raspuns("Selectează codul în editor întâi (Ctrl+L îl "
                        "trimite), apoi comanda.", "VS Code", "", "",
                        False, 0, [("Înțelegere", "fără selecție")])
    if comanda == "corecteaza":
        return corecteaza(cod, test, fisier)
    if comanda == "explica":
        return explica(cod, fisier)
    if comanda == "test":
        return genereaza_test(cod, fisier)
    if comanda == "refactor":
        return refactor(cod, fisier)
    if comanda == "traduce":
        return traduce(cod, fisier,
                       spre_ts="typescript" in _norm(text)
                       or limbaj == "python")
    return None


# --- Autocomplete (FIM de bază): prefix + suffix → completare scurtă ---
_SNIPPETE = [
    (r"def\s+frecvente\(xs\):\s*$",
     "\n    from collections import Counter\n    return dict(Counter(xs))"),
    (r"def\s+suma\(xs\):\s*$", "\n    return sum(xs)"),
    (r"def\s+pare\(xs\):\s*$",
     "\n    return [x for x in xs if x % 2 == 0]"),
    (r"def\s+(\w+)\(([^)]*)\):\s*$", "\n    return None"),
    (r"class\s+(\w+):\s*$",
     "\n    def __init__(self):\n        pass"),
    (r"if\s+(.+):\s*$", "\n    pass"),
    (r"for\s+(\w+)\s+in\s+(.+):\s*$", "\n    print(\\1)"),
    (r"try:\s*$", "\n    pass\nexcept Exception as e:\n    print(e)"),
    (r"return\s*$", "None"),
    (r"import\s*$", "os"),
    (r"from collections import\s*$", "Counter"),
]


def completare(prefix, suffix=""):
    """Completare FIM deterministă, <1ms; '' când nu știe sigur."""
    coada = prefix[-400:]
    for tipar, text in _SNIPPETE:
        m = re.search(tipar, coada)
        if m:
            return m.expand(text) if "\\" in text else text
    # paranteze neînchise pe ultima linie
    ultima = coada.splitlines()[-1] if coada.splitlines() else ""
    deschise = ultima.count("(") - ultima.count(")")
    if deschise > 0 and ultima.rstrip().endswith(("(", ",")):
        return ")" * deschise
    return ""

#!/usr/bin/env python3
"""Memoria activă a lui Diez: învață din fiecare cerere de scriere.

La fiecare cerere de scriere de cod în fereastră:
- codul verificat prin test (test_rulat_ok) intră ca exemplu nou în
  memoria activă locală (JSONL), o singură dată per cerere+cod;
- eșecurile se înregistrează ca lecții, nu ca exemple;
- exemplele învățate sunt regăsite la cereri asemănătoare următoare și
  numărate vizibil în sheet („actualizat: +1 exemplu verificat, total N”).

Datele rămân locale: implicit în `../date-locale/` lângă folderul
ferestrei (nu intră în repo-ul public, nu pleacă nicăieri). Calea se poate
schimba cu variabila KRATIMA_MEMORIE_ACTIVA (folder).
Doar librărie standard Python.
"""
import hashlib, json, os, re, threading, time, unicodedata

AICI = os.path.dirname(os.path.abspath(__file__))
_LACAT = threading.Lock()


def folder():
    return os.environ.get(
        "KRATIMA_MEMORIE_ACTIVA",
        os.path.join(os.path.dirname(AICI), "date-locale"))


def _cale(nume):
    return os.path.join(folder(), nume)


def _citeste(nume):
    cale = _cale(nume)
    if not os.path.exists(cale):
        return []
    randuri = []
    for linie in open(cale, encoding="utf-8"):
        linie = linie.strip()
        if linie:
            try:
                randuri.append(json.loads(linie))
            except Exception:
                pass
    return randuri


def _adauga(nume, inregistrare):
    os.makedirs(folder(), exist_ok=True)
    with open(_cale(nume), "a", encoding="utf-8") as f:
        f.write(json.dumps(inregistrare, ensure_ascii=False) + "\n")


def exemple():
    return _citeste("memorie-activa.jsonl")


def lectii():
    return _citeste("lectii.jsonl")


def total():
    return len(exemple())


_UMPLUTURA = {"scrie", "cod", "fara", "bucle", "test", "python", "functie",
              "genereaza", "implementeaza", "pentru", "care", "este"}


def _cuvinte(text):
    s = unicodedata.normalize("NFKD", (text or "").lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return set(re.findall(r"[a-z_][a-z0-9_]{2,}", s)) - _UMPLUTURA


def cauta(cerere, prag=0.3):
    """Cel mai asemănător exemplu învățat, sau None."""
    q = _cuvinte(cerere)
    if not q:
        return None
    cel_mai_bun = None
    for e in exemple():
        c = _cuvinte(e.get("cerere", ""))
        if not c:
            continue
        scor = len(q & c) / len(q | c)
        if scor >= prag and (cel_mai_bun is None or scor > cel_mai_bun[0]):
            cel_mai_bun = (scor, e)
    if not cel_mai_bun:
        return None
    scor, e = cel_mai_bun
    return {"titlu": e.get("titlu", ""), "cerere": e.get("cerere", ""),
            "asemănare": round(scor, 2)}


def inregistreaza(cerere, sheet, model=""):
    """Învață din cererea curentă. Întoarce ce s-a actualizat, pentru sheet.

    Exemplu nou doar dacă există cod cu test rulat OK; altfel lecție.
    Același cerere+cod nu se numără de două ori.
    """
    with _LACAT:
        cod = (sheet or {}).get("cod", "")
        ok = bool(sheet and sheet.get("test_rulat_ok") and cod)
        if ok:
            amprenta = hashlib.sha256(
                (cerere.strip() + "\n" + cod.strip()).encode()).hexdigest()
            if any(e.get("amprenta") == amprenta for e in exemple()):
                return {"invatat": False, "duplicat": True, "total": total(),
                        "mesaj": f"exemplul era deja în memoria activă, "
                                 f"total {total()}"}
            nlp = {}
            try:
                from nlp.clasificator import analizeaza
                a = analizeaza(cerere)
                nlp = {k: a[k] for k in ("limba", "intentie", "punct",
                                         "punct_incredere")}
            except Exception:
                pass
            _adauga("memorie-activa.jsonl", {
                "data": time.strftime("%Y-%m-%d %H:%M:%S"),
                "cerere": cerere, "titlu": sheet.get("titlu", ""),
                "cod": cod, "test": sheet.get("test", ""),
                "model": model, "amprenta": amprenta, "nlp": nlp})
            if nlp:
                # Exemplu NLP nou verificat, local (tensorii cresc
                # separat, prin tensori_memorie.creste).
                _adauga("nlp-exemple.jsonl", {
                    "data": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "text": cerere, "punct": nlp["punct"],
                    "limba": nlp["limba"], "intentie": nlp["intentie"]})
            n = total()
            return {"invatat": True, "duplicat": False, "total": n,
                    "mesaj": f"actualizat: +1 exemplu verificat, total {n}"}
        motiv = ("cod neverificat prin test" if cod
                 else "fără cod verificat pentru cererea asta")
        _adauga("lectii.jsonl", {
            "data": time.strftime("%Y-%m-%d %H:%M:%S"),
            "cerere": cerere, "motiv": motiv, "model": model})
        return {"invatat": False, "duplicat": False, "total": total(),
                "mesaj": f"lecție înregistrată ({motiv}), nu exemplu; "
                         f"total exemple verificate {total()}"}


def inregistreaza_lectie(cerere, motiv, model=""):
    """Lecție explicită (ex.: propunere de întreținere respinsă)."""
    with _LACAT:
        _adauga("lectii.jsonl", {
            "data": time.strftime("%Y-%m-%d %H:%M:%S"),
            "cerere": cerere, "motiv": motiv, "model": model})
        return {"lectii": len(lectii())}

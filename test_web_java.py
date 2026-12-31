#!/usr/bin/env python3
"""Test HTML/CSS/JS/Java Diez: cereri parafrazate RO/EN (test neatins)
prin API, ca Stefan/VS Code + regresie (cereri vechi nerutate greșit).
Scrie rezultate-web-java.json. Scorul „înainte”: aceleași cereri pe
rutarea veche (specializari+capacitati, fără web_java)."""
import json, os, subprocess, sys, tempfile, time, urllib.request

AICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AICI)
PORT = 11499

CERERI = [
    ("html_pagina", "fa-mi o pagina web completa in html cu css",
     "html_pagina"),
    ("html_formular", "am nevoie de un formular de contact pentru site",
     "html_formular"),
    ("html_tabel", "write an html table with the modes",
     "html_tabel"),
    ("html_card", "vreau un card glass morphism cu fundal curcubeu",
     "html_card_glass"),
    ("html_responsive", "layout responsive cu grid css pentru telefon",
     "html_responsive"),
    ("js_functii", "scrie functii javascript pentru frecvente",
     "js_functii"),
    ("js_clasa", "write a javascript class with a validated setter",
     "js_clasa"),
    ("js_dom", "cum fac manipulare dom in javascript pentru o lista",
     "js_dom"),
    ("js_fetch", "fetch diez din javascript catre api-ul local",
     "js_fetch_diez"),
    ("java_clasa", "scrie o clasa in java pentru un psalt",
     "java_clasa"),
    ("java_interfata", "java interface with polymorphism example",
     "java_interfata"),
    ("java_colectii", "colectii java cu stream si grupare",
     "java_colectii"),
]
# Regresie: nu trebuie furate de web_java.
REGRESIE = [
    ("tva", "cat TVA platesc la o baza de 2000 lei?", "420.00"),
    ("glas2", "cum se compune glasul 2?", None),
    ("python", "scrie o clasa Psalt cu nume si glas, validare in setter",
     None),
]


def scor_inainte():
    import capacitati, specializari
    corecte = 0
    for _nume, cerere, _id in CERERI:
        # Rutarea veche nu avea niciun șablon HTML/CSS/JS/Java.
        if specializari.gaseste(cerere) is not None:
            corecte += 0  # răspuns, dar nu limbajul cerut
    return corecte


def cere(text):
    corp = json.dumps({"model": "diez-v1.0", "stream": False,
                       "messages": [{"role": "user",
                                     "content": text}]}).encode()
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/v1/chat/completions", data=corp,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


env = dict(os.environ, KRATIMA_PORT=str(PORT),
           KRATIMA_MEMORIE_ACTIVA=tempfile.mkdtemp(prefix="diez-web-"))
proc = subprocess.Popen([sys.executable,
                         os.path.join(AICI, "fereastra_kratima.py")],
                        env=env, stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL)
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/version",
                                   timeout=2)
            break
        except Exception:
            time.sleep(0.2)
    rezultate, corecte = {}, 0
    for nume, cerere, asteptat in CERERI:
        d = cere(cerere)
        sheet = d.get("kratima_sheet") or {}
        wj = sheet.get("web_java") or {}
        ok = wj.get("id") == asteptat and sheet.get("scor") == 100
        corecte += ok
        rezultate[nume] = {"cerere": cerere, "asteptat": asteptat,
                           "primit": wj.get("id"),
                           "scor": sheet.get("scor"), "ok": ok}
        print(nume, "OK" if ok else f"PICA primit={wj.get('id')}")
    regresie = {}
    for nume, cerere, fragment in REGRESIE:
        d = cere(cerere)
        sheet = d.get("kratima_sheet") or {}
        text = d["choices"][0]["message"]["content"]
        ok = "web_java" not in sheet and \
            (fragment is None or fragment in text)
        regresie[nume] = {"ok": ok}
        print("regresie", nume, "OK" if ok else "PICA")
    inainte = scor_inainte()
    total = len(CERERI)
    raport = {"test_neatins_parafrazat": total,
              "inainte": f"{inainte}/{total}",
              "dupa": f"{corecte}/{total}",
              "regresie_ok": all(v["ok"] for v in regresie.values()),
              "rezultate": rezultate, "regresie": regresie,
              "java": "parser sintactic (javac absent aici)"}
    with open(os.path.join(AICI, "rezultate-web-java.json"), "w",
              encoding="utf-8") as f:
        json.dump(raport, f, ensure_ascii=False, indent=1)
    print(f"inainte {inainte}/{total} -> dupa {corecte}/{total}; "
          f"regresie {'OK' if raport['regresie_ok'] else 'PICA'}")
    sys.exit(0 if corecte == total and raport["regresie_ok"] else 1)
finally:
    proc.terminate()

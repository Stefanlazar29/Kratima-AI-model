#!/usr/bin/env python3
"""Test specializări Diez: cereri parafrazate (test neatins, nu cele
din exemple) prin API, ca Stefan/VS Code. Scrie rezultate-specializari.json."""
import json, os, subprocess, sys, tempfile, time, urllib.request

AICI = os.path.dirname(os.path.abspath(__file__))
PORT = 11498
env = dict(os.environ, KRATIMA_PORT=str(PORT),
           KRATIMA_MEMORIE_ACTIVA=tempfile.mkdtemp(prefix="diez-spec-"))
proc = subprocess.Popen([sys.executable, os.path.join(AICI, "fereastra_kratima.py")],
                        env=env, stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL)

# Parafrazări neatins: (nume, cerere, id așteptat, fragment în răspuns)
CERERI = [
    ("tva_cifre", "cat TVA platesc la o baza de 2000 lei?", "tva", "420.00"),
    ("salariu_cifre", "daca brutul e 8000, cat ramane net?", "salariu", "4680.00"),
    ("factura", "fa-mi cod pentru facturi cu linii si total", "factura", None),
    ("balanta", "verifica o balanta debit credit pe conturi", "balanta", None),
    ("amortizare_cifre", "amortizare pentru 24000 pe 5 ani", "amortizare", "4800.00"),
    ("rata_cifre", "credit 50000 dobanda 5 pe 120 luni, rata?", "rata", None),
    ("buget", "buget lunar venituri si cheltuieli pe categorii", "buget", None),
    ("puzzle", "rezolva un puzzle de logica cu constrangeri", "logica", None),
    ("matrice", "sarcina de gandire cu matrici numpy si sistem", "matrice", None),
    ("rucsac", "optimizare tip rucsac, valoare maxima", "optimizare", None),
    ("agent", "vreau sa creez un agent AI cu memorie si unelte", "agent", None),
    ("coordonator", "echipa de subagenti cu coordonator si dependente",
     "coordonator", None),
    ("agent_ts", "agent typescript cu verificare", "agent_ts", None),
    ("graf", "structura graf cu parcurgere bfs", "graf", None),
    ("arbore", "arbore binar de cautare inserare", "arbore", None),
    ("heap", "coada de prioritati pentru sarcini", "heap", None),
    ("dag", "dag fara bucle cu dependente topologic", "dag", None),
]


def cere(text):
    corp = json.dumps({"model": "diez-v1.0", "stream": False,
                       "messages": [{"role": "user", "content": text}]}).encode()
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/v1/chat/completions", data=corp,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


try:
    for _ in range(50):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/version",
                                   timeout=2)
            break
        except Exception:
            time.sleep(0.2)
    rezultate, corecte = {}, 0
    for nume, cerere, asteptat, fragment in CERERI:
        d = cere(cerere)
        sheet = d.get("kratima_sheet") or {}
        spec = sheet.get("specializare") or {}
        text = d["choices"][0]["message"]["content"]
        ok = (spec.get("id") == asteptat and sheet.get("test_rulat_ok")
              and (fragment is None or fragment in text))
        corecte += ok
        rezultate[nume] = {"asteptat": asteptat, "primit": spec.get("id"),
                           "scor": sheet.get("scor"), "ok": bool(ok)}
        print(nume, rezultate[nume])
    rezultate["total"] = {"corecte": corecte, "din": len(CERERI),
                          "procent": round(100 * corecte / len(CERERI), 1)}
    with open(os.path.join(AICI, "rezultate-specializari.json"), "w",
              encoding="utf-8") as f:
        json.dump(rezultate, f, ensure_ascii=False, indent=1)
    print("TOATE OK" if corecte == len(CERERI) else "EȘEC")
    sys.exit(0 if corecte == len(CERERI) else 1)
finally:
    proc.terminate()

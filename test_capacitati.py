#!/usr/bin/env python3
"""Test cap-coadă capacități Diez: librării, sesiuni cod, antrenare.
Rulează serverul pe port liber, cere prin API ca Stefan/VS Code."""
import json, os, subprocess, sys, tempfile, time, urllib.request

AICI = os.path.dirname(os.path.abspath(__file__))
PORT = 11499
env = dict(os.environ, KRATIMA_PORT=str(PORT),
           KRATIMA_MEMORIE_ACTIVA=tempfile.mkdtemp(prefix="diez-cap-"))
proc = subprocess.Popen([sys.executable, os.path.join(AICI, "fereastra_kratima.py")],
                        env=env, stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL)


def cere(text):
    corp = json.dumps({"model": "diez-v1.0", "stream": False,
                       "messages": [{"role": "user", "content": text}]}).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}/v1/chat/completions",
                                 data=corp,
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
    rezultate = {}
    for nume, cerere in [
            ("librarie_psaltica", "scrie o librărie Python pentru glasuri psaltice"),
            ("librarie_generala", "scrie o librărie Python pentru statistici"),
            ("librarie_ts", "scrie o librărie TypeScript pentru statistici"),
            ("sesiune", "sesiune cod: scrie frecvente(xs) fără bucle, cu test"),
            ("sesiune_reluata", "continuă sesiunea"),
            ("antrenare", "antrenează-te")]:
        d = cere(cerere)
        sheet = d.get("kratima_sheet") or {}
        rezultate[nume] = {"scor": sheet.get("scor"),
                           "test_ok": sheet.get("test_rulat_ok"),
                           "titlu": sheet.get("titlu")}
        print(nume, rezultate[nume])
    ok = all(v["test_ok"] for v in rezultate.values())
    rezultate["toate_ok"] = ok
    with open(os.path.join(AICI, "rezultate-capacitati.json"), "w",
              encoding="utf-8") as f:
        json.dump(rezultate, f, ensure_ascii=False, indent=1)
    print("TOATE OK" if ok else "EȘEC")
    sys.exit(0 if ok else 1)
finally:
    proc.terminate()

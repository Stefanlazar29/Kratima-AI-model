#!/usr/bin/env python3
"""Test cap-coadă VS Code: cereri simulate Continue/Cline prin API.

Pornește fereastra pe port de test, trimite comenzi pe selecție și
autocomplete FIM, verifică diff/test/scor, scrie rezultate-vscode.json.
"""
import json, os, subprocess, sys, time, urllib.request

AICI = os.path.dirname(os.path.abspath(__file__))
RADACINA = os.path.dirname(AICI)
PORT = 11499
BAZA = f"http://127.0.0.1:{PORT}"


def post(cale, corp):
    cerere = urllib.request.Request(
        BAZA + cale, data=json.dumps(corp).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(cerere, timeout=60) as r:
        return json.load(r)


def chat(text):
    d = post("/v1/chat/completions",
             {"model": "diez-v1.0",
              "messages": [{"role": "user", "content": text}]})
    return d["choices"][0]["message"]["content"]


def main():
    env = dict(os.environ, KRATIMA_PORT=str(PORT))
    proc = subprocess.Popen(
        [sys.executable, os.path.join(RADACINA, "fereastra_kratima.py"),
         "--fara-browser"], env=env, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL)
    rezultate = {}
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BAZA + "/v1/models", timeout=2)
                break
            except Exception:
                time.sleep(0.2)
        # 0. Verificarea VS Code/Copilot: /api/version + /api/tags + /api/show
        with urllib.request.urlopen(BAZA + "/api/version", timeout=5) as r:
            versiune = json.load(r)
        with urllib.request.urlopen(BAZA + "/api/tags", timeout=5) as r:
            tags = json.load(r)
        show = post("/api/show", {"model": "diez-v1.0"})
        rezultate["ollama_vscode"] = {
            "version": bool(versiune.get("version")),
            "tags_diez": any(m["name"] == "diez-v1.0" and m.get("digest")
                             for m in tags.get("models", [])),
            "show": "capabilities" in show and "details" in show}
        # 1. Corectare funcție cu eroare (except fără as e + == None)
        cod_bug = ("def imparte(a, b):\n    try:\n"
                   "        return a / b\n    except ZeroDivisionError:\n"
                   "        print(e)\n        return None")
        test = "assert imparte(6, 2) == 3.0\nassert imparte(1, 0) is None"
        r = chat(f"[DIEZ:corecteaza] Fișier: calcul.py\n"
                 f"```python\n{cod_bug}\n```\n```test\n{test}\n```")
        rezultate["corectare"] = {
            "diff": "```diff" in r, "as_e": "as e" in r,
            "test_inainte_pica": "PICĂ" in r, "test_dupa_ok": "după: OK" in r}
        # 2. Corectare frecvente greșită → implementare verificată
        r = chat("[DIEZ:corecteaza] Fișier: note.py\n```python\n"
                 "def frecvente(xs):\n    return len(xs)\n```")
        rezultate["frecvente"] = {"counter": "Counter" in r,
                                  "test_ok": "după: OK" in r}
        # 3. Scriere funcție
        r = chat("Scrie frecvente(xs) fără bucle, cu test")
        rezultate["functie"] = {"cod": "Counter" in r or "frecvente" in r}
        # 4. Explicare
        r = chat("[DIEZ:explica] Fișier: note.py\n```python\n"
                 "def suma(xs):\n    return sum(xs)\n```")
        rezultate["explica"] = {"functie": "def suma(xs)" in r}
        # 5. Refactor fără bucle
        r = chat("[DIEZ:refactor] Fișier: note.py\n```python\n"
                 "def pare(xs):\n    rezultat = []\n"
                 "    for x in xs:\n        rezultat.append(x)\n"
                 "    return rezultat\n```")
        rezultate["refactor"] = {"diff": "```diff" in r}
        # 6. Traducere Python → TypeScript
        r = chat("[DIEZ:traduce] în TypeScript\n```python\n"
                 "def frecvente(xs):\n    return {}\n```")
        rezultate["traduce"] = {"ts": "Record<string, number>" in r}
        # 7. Autocomplete FIM /v1/completions + latență
        t0 = time.time()
        d = post("/v1/completions",
                 {"model": "diez-v1.0", "prompt": "def suma(xs):",
                  "suffix": "\n\nprint(suma([1,2]))"})
        ms = round((time.time() - t0) * 1000, 1)
        rezultate["autocomplete"] = {
            "completare": d["choices"][0]["text"].strip(),
            "latenta_ms": ms}
        d = post("/api/generate",
                 {"model": "diez-v1.0", "prompt": "def pare(xs):",
                  "suffix": ""})
        rezultate["autocomplete_ollama_fim"] = d["response"].strip()
    finally:
        proc.terminate()
    trecute = sum(1 for k, v in rezultate.items()
                  if k != "autocomplete" and isinstance(v, dict) and all(
                      x for x in v.values() if isinstance(x, bool)))
    rezultate["scor"] = f"{trecute}/6 comenzi verificate"
    json.dump(rezultate, open(os.path.join(AICI, "rezultate-vscode.json"),
                              "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps(rezultate, ensure_ascii=False, indent=1))
    assert rezultate["corectare"]["test_dupa_ok"]
    assert rezultate["autocomplete"]["completare"] == "return sum(xs)"


if __name__ == "__main__":
    main()

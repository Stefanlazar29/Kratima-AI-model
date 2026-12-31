#!/usr/bin/env python3
"""Teste de întreținere Diez v1.0 — rulate înainte de orice aprobare.

Verifică: tot codul Python compilează, config.json e valid și are
cheile de bază, șabloanele diez-cod trec prin rulare, scorurile
înregistrate sunt citibile. Fără rețea, fără model descărcat.
"""
import json, os, py_compile, sys

AICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AICI)


def test_compileaza():
    for nume in sorted(os.listdir(AICI)):
        if nume.endswith(".py"):
            py_compile.compile(os.path.join(AICI, nume), doraise=True)
    return "tot codul Python compilează"


def test_config():
    cfg = json.load(open(os.path.join(AICI, "config.json"),
                         encoding="utf-8"))
    for cheie in ("model", "port_fereastra", "online",
                  "actualizare_la_fiecare_cerere"):
        assert cheie in cfg, f"lipsește {cheie} din config.json"
    return "config.json valid, cheile de bază prezente"


def test_sabloane():
    from diez_cod import TOATE_SARCINILE
    from sistem_cod_local import fara_bucle, ruleaza_sarcina
    ok = sum(1 for s in TOATE_SARCINILE
             if fara_bucle(s[3]) and ruleaza_sarcina(s[3], s[4]))
    assert ok == len(TOATE_SARCINILE), f"{ok}/{len(TOATE_SARCINILE)}"
    return f"{ok}/{len(TOATE_SARCINILE)} șabloane verificate prin rulare"


def test_scoruri():
    for nume in ("rezultate.json", "rezultate-cod.json",
                 "rezultate-llm.json"):
        cale = os.path.join(AICI, nume)
        if os.path.exists(cale):
            json.load(open(cale, encoding="utf-8"))
    return "fișierele de scoruri sunt JSON valid"


TESTE = [test_compileaza, test_config, test_sabloane, test_scoruri]

if __name__ == "__main__":
    for test in TESTE:
        print("OK", test.__name__, "-", test())
    print(f"{len(TESTE)}/{len(TESTE)} teste de întreținere trecute")

#!/usr/bin/env python3
"""Test: citare strictă Theoreticon, apoi NLP marcat (Stefan, 2 ian 2027)."""
import json, os
import theoreticon_strict as ts

ACOPERITE = [
    "Ce este gorgonul și unde se pune?",
    "Cum se compune glasul 2?",
    "Ce spune Theoreticon despre martirii?",
    "What is the ison of mode 2?",
    "Unde stă gorgonul pe oligon?",
    "Ce este fthora?",
    "Cadențele glasului 1",
    "Ce este trohosul?",
    "Definiția muzicii în Theoreticon",
    "Scara glasului 3",
]
NEACOPERITE = [
    "Care e rețeta de sarmale în glasul 2?",
    "Ce părere are Theoreticon despre inteligența artificială în psaltică?",
    "What does the Theoreticon say about martyriae?",
]


def main():
    rezultate = {"acoperite": [], "neacoperite": [], "inventate_total": 0}
    for q in ACOPERITE:
        r = ts.raspunde(q)
        ok, det = ts.verifica_raspuns(r["text"])
        rezultate["inventate_total"] += len(det["inventate"])
        assert r["cale"] == "theoreticon-strict", (q, r)
        assert r["citari"] and ok, (q, det)
        assert "> " in r["text"] and "p. tip." in r["text"], q
        rezultate["acoperite"].append(
            {"intrebare": q, "citari": r["citari"], "scoruri": r["scoruri"]})
    for q in NEACOPERITE:
        r = ts.raspunde(q)
        assert r["cale"] == "nlp", (q, r)
        assert not r["citari"] and "[TM-" not in r["text"], q
        assert ("nu e citat din Theoreticon" in r["text"]
                or "not a Theoreticon quotation" in r["text"]), q
        rezultate["neacoperite"].append(
            {"intrebare": q, "limba": r["nlp"]["limba"],
             "teme": r["nlp"]["teme"]})
    # LLM nu inventează citări: codurile TM generate se scot.
    curat, n = ts.scoate_citari_tm("Glasul 2 e cromatic [TM-999-99].")
    assert n == 1 and "[TM-" not in curat
    # Antrenare Qwen: fără cod TM în răspunsul generat.
    assert "[TM-" not in ts.curata_exemplu_antrenare(
        "Isonul e βου [TM-326-02].")
    # Verificatorul prinde citarea inventată și citatul neconform.
    ok, det = ts.verifica_raspuns("> text inventat [TM-999-99]")
    assert not ok and det["inventate"] == ["TM-999-99"]
    # Cererea de cod cu glas în nume nu e întrebare psaltică.
    assert not ts.este_intrebare_psaltica(
        "Scrie o clasă Psalt cu nume și glas, validare în setter")
    assert ts.este_intrebare_psaltica("Ce este gorgonul?")
    rezultate["reguli_corpus"] = len(ts.corpus().reguli)
    cale = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "rezultate-theoreticon-strict.json")
    json.dump(rezultate, open(cale, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"OK: {len(ACOPERITE)} acoperite strict, "
          f"{len(NEACOPERITE)} pe calea NLP marcată, "
          f"{rezultate['inventate_total']} citări inventate, "
          f"corpus {rezultate['reguli_corpus']} reguli")


if __name__ == "__main__":
    main()

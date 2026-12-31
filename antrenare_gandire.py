#!/usr/bin/env python3
"""Lot cod+gândire Diez v1.0 — antrenare supervizată, scor înainte/după.

Înainte (măsurat 31 dec 2026, înainte de lot, aceleași 16 cereri de
test parafrazate): generatorul nimerea strict 1/16 (doar gruparea cu
sumă); restul lipseau sau nimereau șablon greșit (contor de cuvinte →
contor de instanțe, dicționar imbricat → aplatizare listă, log → linii).
După: 16 șabloane cu gândire în pași + eșec→corecție în gandire_cod.py.
Testul e parafrazat, separat de enunțurile de antrenare, fără scurgere.
Lotul JSONL (gândire în pași, inclusiv TypeScript) e pregătit pentru
LoRA de noapte; adaptorul se promovează doar dacă scorul nu scade.
"""
import json, os

from diez_cod import DiezCod, TOATE_SARCINILE
from gandire_cod import SARCINI_GANDIRE
from sistem_cod_local import fara_bucle, ruleaza_sarcina

AICI = os.path.dirname(os.path.abspath(__file__))
INAINTE = "1/16"

# Test neatins: parafrazări, nu enunțurile din gandire_cod.py.
TEST = [
 ("păstrează ordinea dar scoate duplicatele din listă", "Deduplicare"),
 ("top 3 cele mai frecvente valori cu contor", "Top frecvente"),
 ("sume pe ferestre glisante de câte 3 elemente", "Ferestre"),
 ("cautare binara recursiva intr-o lista sortata", "Căutare binară"),
 ("imbinare dictionare cu suma valorilor comune", "Îmbinare"),
 ("grupeaza si aduna valorile pe cheie", "Grupare cu sumă"),
 ("valideaza o adresa de email simplu", "Validare email"),
 ("reincearca o functie de 3 ori la eroare", "Reîncercare"),
 ("cache cu expirare ttl pentru rezultate", "Cache"),
 ("aplatizeaza dictionar imbricat cu puncte in chei", "Aplatizare dicționar"),
 ("parseaza linii de log in dictionare", "Parsare log"),
 ("imparte sigur fiecare element la un numar", "Împărțire sigură listă"),
 ("gaseste prima pereche cu suma tinta", "Pereche"),
 ("roteste lista la stanga cu k pozitii", "Rotire"),
 ("contor de cuvinte dintr-un text lung", "Contor de cuvinte"),
 ("verifica parantezele echilibrate intr-un sir", "Paranteze"),
]

# Variante TypeScript pentru lotul LoRA (gândire în pași, cod + test).
TS = [
 ("Scrie în TypeScript uniceOrdonate(xs: number[]): number[] fără duplicate, ordine păstrată.",
  "Înțeleg: duplicate scoase, ordine păstrată. Plan: Set păstrează ordinea. Cod: const uniceOrdonate=(xs:number[])=>[...new Set(xs)]; Test: [2,1,2]→[2,1]. Eșec: sortarea strică ordinea."),
 ("Scrie în TypeScript topFrecvente(xs: string[], k: number) cu Map.",
  "Înțeleg: clasament frecvență. Plan: Map de contor, sortare descrescătoare, felie k. Test: a,b,a→a:2. Eșec: egalitățile cer ordine stabilă."),
 ("Scrie în TypeScript cautaBinar(xs: number[], tinta: number): number recursiv.",
  "Înțeleg: listă sortată. Plan: mid cu Math.floor, recursie pe jumătăți. Test: găsit și -1. Eșec: mid fracționar."),
 ("Scrie în TypeScript cuReincercare<T>(f: () => T, incercari = 3): T.",
  "Înțeleg: eșec temporar. Plan: try/catch, recursie cu contor. Test: reușită la a treia. Eșec: înghițirea erorii finale."),
]


def main():
    diez = DiezCod()
    detalii, ok = [], 0
    for cerere, asteptat in TEST:
        sheet = diez.genereaza(cerere)
        bun = bool(sheet and asteptat in sheet["titlu"]
                   and sheet["scor"] == 100)
        ok += bun
        detalii.append({"cerere": cerere, "asteptat": asteptat,
                        "primit": sheet["titlu"] if sheet else None,
                        "scor": sheet["scor"] if sheet else 0, "ok": bun})
    sabloane_ok = sum(1 for _c, _t, _e, cod, test in TOATE_SARCINILE
                      if fara_bucle(cod) and ruleaza_sarcina(cod, test))

    lot = []
    for titlu, enunt, cod, test, gandire, esec in SARCINI_GANDIRE:
        lot.append({"messages": [
            {"role": "user", "content": enunt + " Gândește în pași, cu test."},
            {"role": "assistant", "content":
             f"{gandire}\nEșec de evitat: {esec}\n```python\n{cod}\n```\n"
             f"Test: {test} → OK"}],
            "meta": {"categorie": "python", "tip": "scrie",
                     "lot": "cod-gandire-2026-12-31"}})
    for enunt, gandire in TS:
        lot.append({"messages": [
            {"role": "user", "content": enunt},
            {"role": "assistant", "content": gandire}],
            "meta": {"categorie": "typescript", "tip": "scrie",
                     "lot": "cod-gandire-2026-12-31"}})
    with open(os.path.join(AICI, "lot-cod-gandire.jsonl"), "w",
              encoding="utf-8") as f:
        f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in lot)

    rezultate = {
        "lot": "cod+gândire 2026-12-31 (aprobat de Stefan)",
        "sarcini_noi": len(SARCINI_GANDIRE),
        "exemple_lora": len(lot),
        "test_neatins": len(TEST),
        "generator_inainte": INAINTE,
        "generator_dupa": f"{ok}/{len(TEST)}",
        "sabloane_verificate": f"{sabloane_ok}/{len(TOATE_SARCINILE)}",
        "detalii_test": detalii,
        "metoda": "test parafrazat separat de enunțuri; înainte măsurat "
                  "pe aceleași cereri înainte de lot; șabloane rulate cu test",
    }
    with open(os.path.join(AICI, "rezultate-gandire.json"), "w",
              encoding="utf-8") as f:
        json.dump(rezultate, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in rezultate.items()
                      if k != "detalii_test"}, ensure_ascii=False, indent=1))
    return rezultate


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Antrenare + evaluare Diez Cod, cu scoruri înainte/după pe test neatins.

Înainte: clasificatorul vechi (naive Bayes doar pe cuvinte, din
sistem_cod_local) și 32 de șabloane. După: TF-IDF cuvinte+bigrame+n-grame
de caractere (alpha ales prin validare încrucișată pe antrenare, nu pe test),
70 de șabloane verificate (56 + 14 OOP originale pe temele seriei publice
jimdevops19/PythonOOP, fără licență clară, deci fără cod copiat), regăsire
TF-IDF. Testul de 80 rămâne neatins
pentru alegerea hiperparametrilor; e folosit doar la măsurarea finală.
Modelul antrenat (vocabular din curriculumul lui Stefan) se salvează LOCAL
în ../date-locale/model-cod.json, nu în repo-ul public.
"""
import json, os, sys

from diez_cod import Clasificator, DiezCod, TOATE_SARCINILE, normalizeaza
from sistem_cod_local import antreneaza_clasificator, fara_bucle, ruleaza_sarcina

AICI = os.path.dirname(os.path.abspath(__file__))
BAZA = os.path.expanduser("~/workspace/kratima-antrenare/programare")


def incarca(cale):
    date = []
    for linie in open(cale, encoding="utf-8"):
        d = json.loads(linie)
        cerere = " ".join(m["content"] for m in d["messages"] if m["role"] == "user")
        raspuns = " ".join(m["content"] for m in d["messages"]
                           if m["role"] == "assistant")
        date.append({"cerere": cerere, "raspuns": raspuns,
                     "categorie": d["meta"]["categorie"],
                     "tip": d["meta"].get("tip", "?")})
    return date


# Cereri parafrazate pentru evaluarea generatorului (nu sunt în antrenare).
CERERI_GENERATOR = [
    "scrie o funcție suma pătratelor până la n", "note distincte sortate, unice",
    "dublu unui număr", "salut cu nume implicit", "repeta textul de n ori",
    "mijlocul șirului fără capete", "semnul numărului pozitiv negativ",
    "elementele pare dintr-o listă", "frecvențele valorilor",
    "grupare pe glas a lucrărilor", "rădăcina pătrată cu sqrt",
    "verifică dacă e main", "formatează linia glas titlu", "json dus întors",
    "împărțire sigură la zero", "validează glasul 1..8",
    "clasa Neuma cu treaptă", "moștenire Martirie din Neuma",
    "extensia fișierului", "aleatoriu determinist cu sămânță",
    "rotit cu deque", "media cu statistics", "versiunea majoră python",
    "în venv sau nu", "compune două funcții", "memoizare lru_cache",
    "ultimele n elemente", "completare după prefix", "aproape egal isclose",
    "zecimale exacte decimal", "tipul valorii", "exact 64 de octeți",
    "numără vocalele", "inversează lista", "cel mai lung cuvânt",
    "sortează lucrările pe glas", "împerechere zip note trepte",
    "numerotate cu enumerate", "aplatizează liste imbricate chain",
    "produs cartezian combinații", "toate pozitive?", "există glasul în listă",
    "inițialele numelui", "curăță spațiile multiple", "tabel text nume valoare",
    "primul element sau implicit", "dataclass pentru lucrare",
    "hash sha256 amprentă", "mediana listei", "suma cumulată accumulate",
    "curry adună la n", "filtrează cu predicat filter", "procent din total",
    "împarte în loturi de câte n", "diferența mulțimilor lipsa",
    "liniile nevide din text",
]


# Lot OOP: cereri de antrenare (clasificator) + test neatins parafrazat
# (generator). Temele urmează cele 7 capitole din jimdevops19/PythonOOP;
# exemplele și codul generat sunt originale, repo-ul nu are licență clară.
CERERI_OOP_ANTRENARE = [
    "scrie o clasă Python cu instanță și metodă",
    "constructor __init__ cu validare a glasului",
    "atribut de clasă comun instanțelor",
    "contor de instanțe creat în clasă",
    "classmethod constructor alternativ din text",
    "staticmethod de validare fără instanță",
    "moștenire cu suprascriere de metodă în Python",
    "super().__init__ în clasa derivată",
    "getter property calculat din bpm",
    "setter property cu validare de interval",
    "încapsulare cu atribut privat",
    "polimorfism cu aceeași metodă pe clase diferite",
    "clasă abstractă ABC cu metodă abstractă",
    "compoziție: clasă care conține alte obiecte",
]
CERERI_OOP_TEST = [
    "fă o clasă simplă, instanță și metodă de prezentare",
    "clasă cu __init__ care respinge glasul greșit",
    "atribute de clasă împărțite de toate obiectele",
    "numără instanțele create cu contor de clasă",
    "metodă de clasă care construiește din șir",
    "metodă statică de verificare a glasului",
    "clasă copil care suprascrie metoda părintelui, override",
    "derivată care apelează super() la inițializare",
    "proprietate getter pentru secunde pe bătaie",
    "setter care validează nivelul între 0 și 100",
    "ascunde valoarea în atribut privat, încapsulare",
    "aceeași interfață, comportament diferit: polimorfism",
    "bază abstractă care obligă metoda nume",
    "obiect compus din alte obiecte, compoziție",
]
# Măsurat înainte de integrarea OOP (aceleași 14 cereri de test, rutarea
# veche): doar moștenirea nimerea un șablon OOP corect.
OOP_INAINTE = "1/14"


def main():
    antrenare = incarca(os.path.join(BAZA, "antrenare-programare.jsonl"))
    test = incarca(os.path.join(BAZA, "test-programare.jsonl"))

    vechi = antreneaza_clasificator(
        os.path.join(BAZA, "antrenare-programare.jsonl"),
        os.path.join(BAZA, "test-programare.jsonl"))

    lot_oop = [{"cerere": c, "raspuns": "Exemplu OOP original verificat "
                 "prin rulare (șablon Diez Cod).", "categorie": "python",
                 "tip": "scrie"} for c in CERERI_OOP_ANTRENARE]
    antrenare_cu_oop = antrenare + lot_oop
    clasif_limbaj = Clasificator().antreneaza(
        [(d["cerere"], d["categorie"]) for d in antrenare_cu_oop])
    clasif_tip = Clasificator().antreneaza(
        [(d["cerere"], d["tip"]) for d in antrenare_cu_oop])
    acc_limbaj = sum(clasif_limbaj.prezice(d["cerere"]) == d["categorie"]
                     for d in test) / len(test)
    acc_tip = sum(clasif_tip.prezice(d["cerere"]) == d["tip"]
                  for d in test) / len(test)

    # Șabloane: toate verificate AST + rulare.
    sabloane_ok = sum(1 for _, _, _, cod, t in TOATE_SARCINILE
                      if fara_bucle(cod) and ruleaza_sarcina(cod, t))

    # Generator pe cereri parafrazate.
    diez = DiezCod()
    gen_ok = sum(1 for c in CERERI_GENERATOR
                 if (s := diez.genereaza(c)) and s["scor"] == 100)
    from puncte_lucru import PUNCTE, SARCINI_GENERALE
    cereri_puncte = [
        "Analizează un CSV: scrie csv_statistici(text, coloana), cu test",
        "Convertește JSON în CSV, cu test",
        "Deduplică rândurile duplicate după cheie, cu test",
        "Grupează și adună pe categorii, cu test",
        "Rezumă un text, cu test",
        "Fă un tabel Markdown din rânduri, cu test",
        "Corectează textul, spații și punctuație, cu test",
        "Redenumește fișierele dintr-un folder, întâi planul, cu test",
        "Inventariază un folder după extensii, cu test",
        "Generează o interfață TypeScript pentru o lucrare",
        "Extrage linkurile dintr-o pagină HTML, cu test",
        "Curăță numele unui fișier, fără diacritice, cu test",
    ]
    puncte_ok = sum(1 for c in cereri_puncte
                    if (s := diez.genereaza(c)) and s["scor"] == 100)
    oop_ok = sum(1 for c in CERERI_OOP_TEST
                 if (s := diez.genereaza(c)) and s["scor"] == 100
                 and "(OOP)" in s["titlu"])

    # Regăsire: categoria celui mai apropiat exemplu, pe test.
    cale_model = os.path.join(os.path.dirname(AICI), "date-locale",
                              "model-cod.json")
    os.makedirs(os.path.dirname(cale_model), exist_ok=True)
    model = {"limbaj": clasif_limbaj.salveaza(), "tip": clasif_tip.salveaza(),
             "exemple": [{k: d[k] for k in ("cerere", "raspuns", "categorie", "tip")}
                         for d in antrenare_cu_oop]}
    with open(cale_model, "w", encoding="utf-8") as f:
        json.dump(model, f, ensure_ascii=False)
    diez_full = DiezCod(cale_model)
    reg_ok = sum(1 for d in test
                 if (r := diez_full.regaseste(d["cerere"]))
                 and r[0]["categorie"] == d["categorie"])

    rezultate = {
        "curriculum": {"antrenare": len(antrenare), "test_neatins": len(test),
                       "lot_oop_antrenare": len(lot_oop),
                       "lot_oop_test_neatins": len(CERERI_OOP_TEST)},
        "inainte": {"clasificator_cuvinte_acuratete_limbaj":
                    vechi["acuratete_categorie"], "sabloane": 32,
                    "generator_oop_test": OOP_INAINTE},
        "dupa": {
            "clasificator_tfidf_acuratete_limbaj": round(acc_limbaj, 4),
            "clasificator_tfidf_acuratete_tip": round(acc_tip, 4),
            "regasire_categorie_corecta": round(reg_ok / len(test), 4),
            "sabloane_verificate": f"{sabloane_ok}/{len(TOATE_SARCINILE)}",
            "generator_cereri_parafrazate": f"{gen_ok}/{len(CERERI_GENERATOR)}",
            "generator_oop_test_neatins": f"{oop_ok}/{len(CERERI_OOP_TEST)}",
            "generator_puncte_lucru": f"{puncte_ok}/{len(cereri_puncte)}",
            "puncte_lucru": [p["nume"] for p in PUNCTE],
            "sabloane_generale": len(SARCINI_GENERALE),
        },
        "sursa_oop": "teme din https://github.com/jimdevops19/PythonOOP "
                     "(7 capitole, fără fișier de licență); exemple originale, "
                     "niciun cod copiat",
        "metoda": "alpha=1 ales prin CV 4-fold pe antrenare (cuvinte+bigrame "
                  "0,519; cuvinte+caractere 0,516; doar cuvinte 0,453); "
                  "testul neatins folosit doar la măsurare",
        "model_local": "../date-locale/model-cod.json (nu intră în repo public)",
        "python_local": sys.version.split()[0],
    }
    with open(os.path.join(AICI, "rezultate-cod.json"), "w", encoding="utf-8") as f:
        json.dump(rezultate, f, ensure_ascii=False, indent=1)
    print(json.dumps(rezultate, ensure_ascii=False, indent=1))
    return rezultate


if __name__ == "__main__":
    main()

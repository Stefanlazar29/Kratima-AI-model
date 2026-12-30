#!/usr/bin/env python3
"""Antrenare + evaluare Diez Cod, cu scoruri înainte/după pe test neatins.

Înainte: clasificatorul vechi (naive Bayes doar pe cuvinte, din
sistem_cod_local) și 32 de șabloane. După: TF-IDF cuvinte+bigrame+n-grame
de caractere (alpha ales prin validare încrucișată pe antrenare, nu pe test),
56 de șabloane verificate, regăsire TF-IDF. Testul de 80 rămâne neatins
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


def main():
    antrenare = incarca(os.path.join(BAZA, "antrenare-programare.jsonl"))
    test = incarca(os.path.join(BAZA, "test-programare.jsonl"))

    vechi = antreneaza_clasificator(
        os.path.join(BAZA, "antrenare-programare.jsonl"),
        os.path.join(BAZA, "test-programare.jsonl"))

    clasif_limbaj = Clasificator().antreneaza(
        [(d["cerere"], d["categorie"]) for d in antrenare])
    clasif_tip = Clasificator().antreneaza(
        [(d["cerere"], d["tip"]) for d in antrenare])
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

    # Regăsire: categoria celui mai apropiat exemplu, pe test.
    cale_model = os.path.join(os.path.dirname(AICI), "date-locale",
                              "model-cod.json")
    os.makedirs(os.path.dirname(cale_model), exist_ok=True)
    model = {"limbaj": clasif_limbaj.salveaza(), "tip": clasif_tip.salveaza(),
             "exemple": [{k: d[k] for k in ("cerere", "raspuns", "categorie", "tip")}
                         for d in antrenare]}
    with open(cale_model, "w", encoding="utf-8") as f:
        json.dump(model, f, ensure_ascii=False)
    diez_full = DiezCod(cale_model)
    reg_ok = sum(1 for d in test
                 if (r := diez_full.regaseste(d["cerere"]))
                 and r[0]["categorie"] == d["categorie"])

    rezultate = {
        "curriculum": {"antrenare": len(antrenare), "test_neatins": len(test)},
        "inainte": {"clasificator_cuvinte_acuratete_limbaj":
                    vechi["acuratete_categorie"], "sabloane": 32},
        "dupa": {
            "clasificator_tfidf_acuratete_limbaj": round(acc_limbaj, 4),
            "clasificator_tfidf_acuratete_tip": round(acc_tip, 4),
            "regasire_categorie_corecta": round(reg_ok / len(test), 4),
            "sabloane_verificate": f"{sabloane_ok}/{len(TOATE_SARCINILE)}",
            "generator_cereri_parafrazate": f"{gen_ok}/{len(CERERI_GENERATOR)}",
        },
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

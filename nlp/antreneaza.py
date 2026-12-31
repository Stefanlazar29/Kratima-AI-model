#!/usr/bin/env python3
"""Antrenează fișierele NLP Diez (RO+EN) și măsoară înainte/după.

Rulează: python3 -m nlp.antreneaza  (din folderul repo-ului)
Scrie: vocabular.json, embeddings.json, model_nlp.json,
rezultate-nlp.json, esantion-sintetic.json.
Test neatins: parafrazări diferite de antrenare, scoruri separate
RO/EN. Înainte = regulile pe cuvinte-cheie (puncte_lucru.detecteaza);
după = clasificatorul NLP; hibrid = ce folosește fereastra.
"""
import json, os, sys

AICI = os.path.dirname(os.path.abspath(__file__))
RADACINA = os.path.dirname(AICI)
sys.path.insert(0, RADACINA)

from nlp import embeddings, teme, vocabular  # noqa: E402
from nlp.clasificator import ClasificatorNLP  # noqa: E402
from nlp.date_nlp import construieste_date, corpus_text  # noqa: E402
from nlp.tokenizer import detecteaza_limba  # noqa: E402


def _acuratete(test, prezice):
    pe_limba = {}
    for limba in ("ro", "en"):
        subset = [d for d in test if d["limba"] == limba]
        corecte = sum(1 for d in subset if prezice(d) == d["punct"])
        pe_limba[limba] = {"corecte": corecte, "total": len(subset),
                           "acuratete": round(corecte / len(subset), 4)
                           if subset else None}
    corecte = sum(v["corecte"] for v in pe_limba.values())
    return {"corecte": corecte, "total": len(test),
            "acuratete": round(corecte / len(test), 4) if test else None,
            "pe_limba": pe_limba}


def main():
    antrenare, test = construieste_date()
    clf = ClasificatorNLP().invata(antrenare)
    clf.salveaza()

    texte_corpus = corpus_text()
    limbi_corpus = [detecteaza_limba(t)["limba"] for t in texte_corpus]
    vocab = vocabular.construieste(texte_corpus, limbi_corpus)
    vocabular.salveaza(vocab)
    emb = embeddings.antreneaza(texte_corpus, limbi_corpus)
    embeddings.salveaza(emb)

    import puncte_lucru

    def inainte(d):
        return puncte_lucru._detecteaza_reguli(d["text"])["id"]

    def dupa(d):
        return clf.prezice(d["text"], d["limba"])["punct"]

    def hibrid(d):
        # Exact rutarea din fereastră: reguli tari + NLP (prag 0,3).
        return puncte_lucru.detecteaza(d["text"])["id"]

    limba_corecte = sum(1 for d in test
                        if detecteaza_limba(d["text"])["limba"]
                        == d["limba"])
    rezultate = {
        "model": "Diez v1.0 NLP (RO+EN)",
        "sursa_teme": "https://github.com/susanli2016/NLP-with-Python "
                      "(fără fișier de licență; implementări originale, "
                      "niciun cod copiat)",
        "date": {"antrenare": len(antrenare), "test_neatins": len(test),
                 "test_ro": sum(1 for d in test if d["limba"] == "ro"),
                 "test_en": sum(1 for d in test if d["limba"] == "en"),
                 "impartire": "pe sablon de parafrazare, fara scurgere"},
        "vocabular": {"cuvinte": len(vocab["cuvinte"]),
                      "texte_corpus": vocab["total_texte"]},
        "embeddings": {"cuvinte": len(emb["cuvinte"]), "dim": emb["dim"],
                       "metoda": emb["metoda"]},
        "detectare_limba_test": {
            "corecte": limba_corecte, "total": len(test),
            "acuratete": round(limba_corecte / len(test), 4)},
        "punct_lucru_inainte_reguli": _acuratete(test, inainte),
        "punct_lucru_dupa_nlp": _acuratete(test, dupa),
        "punct_lucru_hibrid_fereastra": _acuratete(test, hibrid),
        "teme": teme.teme_din_date(antrenare),
        "vecini_exemplu": {c: embeddings.vecini(emb, c, 3)
                           for c in ("glas", "cod", "fisier", "mode")
                           if c in emb["vectori"]},
    }
    with open(os.path.join(AICI, "rezultate-nlp.json"), "w",
              encoding="utf-8") as f:
        json.dump(rezultate, f, ensure_ascii=False, indent=1,
                  sort_keys=True)
    esantion = {"nota": "eșantion sintetic, fără date personale",
                "exemple": antrenare[:4] + test[:4]}
    with open(os.path.join(AICI, "esantion-sintetic.json"), "w",
              encoding="utf-8") as f:
        json.dump(esantion, f, ensure_ascii=False, indent=1)
    print(json.dumps(rezultate, ensure_ascii=False, indent=1))
    return rezultate


if __name__ == "__main__":
    main()

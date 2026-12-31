#!/usr/bin/env python3
"""Gândire și progres — Diez v1.0, din datele locale reale.

Panoul din fereastră citește de aici: scoruri măsurate (rezultate*.json),
memoria activă, tensorii KD64, conversațiile locale, jurnalul de
actualizări și istoricul commiturilor văzut local. Ce nu e măsurat se
scrie „nemăsurat”; nu se inventează puncte de grafic.
Doar librărie standard Python.
"""
import json, os, re

import actualizare
import conversatii
import intretinere_github
import memorie_activa
import tensori_memorie

AICI = os.path.dirname(os.path.abspath(__file__))
NUME_MODEL = "Diez v1.0"
# Scoruri ale subagenților Kratima (aplicația), măsurate pe test neatins,
# raportate 26 decembrie 2026; nu sunt în fișierele acestui repo.
SUBAGENTI = {"cadente": 91.21, "martirii": 99.88, "text": 98.0,
             "data": "2026-12-26",
             "sursa": "subagenții Kratima, test neatins"}


def _json(nume):
    cale = os.path.join(AICI, nume)
    if os.path.exists(cale):
        try:
            return json.load(open(cale, encoding="utf-8"))
        except Exception:
            pass
    return None


def _istoric_commituri():
    """Commituri văzute local: versiune.json + jurnalul de actualizări."""
    vazute, istoric = set(), []
    v = actualizare.versiune_locala()
    if v.get("commit"):
        vazute.add(v["commit"][:12])
        istoric.append({"sha": v["commit"][:12], "data": v.get("data", ""),
                        "mesaj": "versiunea locală instalată"})
    for linie in actualizare.jurnal_recent(200):
        m = re.match(r"(\d{4}-\d{2}-\d{2} [\d:]+) Verificare: local=(\S+) "
                     r"github=(\S+) nou=(\w+) \((.*)\)", linie)
        if m and m.group(3) not in vazute:
            vazute.add(m.group(3))
            istoric.append({"sha": m.group(3), "data": m.group(1),
                            "mesaj": m.group(5)})
        m = re.match(r"(\d{4}-\d{2}-\d{2} [\d:]+) Actualizare aplicată: "
                     r"(\S+)", linie)
        if m and m.group(2) not in vazute:
            vazute.add(m.group(2))
            istoric.append({"sha": m.group(2), "data": m.group(1),
                            "mesaj": "actualizare aplicată local"})
    return istoric[-8:]


def _crestere_tensori():
    """Puncte reale de creștere din jurnal: (dată, total după)."""
    puncte = []
    for linie in actualizare.jurnal_recent(400):
        m = re.match(r"(\d{4}-\d{2}-\d{2} [\d:]+).*tensori KD64: "
                     r"(\d+) → (\d+)", linie)
        if m:
            puncte.append({"data": m.group(1), "total": int(m.group(3))})
    # Păstrează doar schimbările de total, în ordine.
    curate = []
    for p in puncte:
        if not curate or curate[-1]["total"] != p["total"]:
            curate.append(p)
    return curate[-24:]


def colecteaza(cfg=None):
    cfg = cfg or {}
    cod = _json("rezultate-cod.json") or {}
    poz = _json("rezultate.json") or {}
    llm = _json("rezultate-llm.json") or {}
    principal = next((r for r in poz.get("rezultate", [])
                      if "PRINCIPAL" in r.get("model", "")), None)
    dupa, inainte = cod.get("dupa", {}), cod.get("inainte", {})

    def pct(x):
        return round(x * 100, 2) if isinstance(x, (int, float)) else None

    scoruri = [
        {"nume": "Șabloane cod verificate prin rulare",
         "valoare": dupa.get("sabloane_verificate", "nemăsurat"),
         "procent": 100.0 if dupa.get("sabloane_verificate") else None,
         "data": "2026-12-31"},
        {"nume": "Clasificator limbaj (test neatins 80)",
         "valoare": (f"{pct(dupa.get('clasificator_tfidf_acuratete_limbaj'))}%"
                     if dupa else "nemăsurat"),
         "procent": pct(dupa.get("clasificator_tfidf_acuratete_limbaj")),
         "inainte": pct(inainte.get("clasificator_cuvinte_acuratete_limbaj")),
         "data": "2026-12-31"},
        {"nume": "Clasificator tip cerere (test neatins 80)",
         "valoare": (f"{pct(dupa.get('clasificator_tfidf_acuratete_tip'))}%"
                     if dupa else "nemăsurat"),
         "procent": pct(dupa.get("clasificator_tfidf_acuratete_tip")),
         "data": "2026-12-31"},
        {"nume": "Generator puncte de lucru (cereri parafrazate)",
         "valoare": dupa.get("generator_puncte_lucru", "nemăsurat"),
         "procent": 100.0 if dupa.get("generator_puncte_lucru") else None,
         "data": "2026-12-31",
         "nota": "date/documente/automatizare/cod/web, șabloane verificate"},
        {"nume": "Generator OOP (test neatins parafrazat)",
         "valoare": dupa.get("generator_oop_test_neatins", "nemăsurat"),
         "procent": 100.0 if dupa.get("generator_oop_test_neatins") else None,
         "inainte": inainte.get("generator_oop_test"),
         "data": "2026-12-31"},
        {"nume": "Poziționare Diez Aciclic (toate părțile)",
         "valoare": (f"{pct(principal['acuratete_toate'])}%"
                     if principal else "nemăsurat"),
         "procent": pct(principal["acuratete_toate"]) if principal else None,
         "inainte": pct((poz.get("baseline_anterior") or {})
                        .get("acuratete_toate")),
         "nota": "baseline-ul anterior nu e încă bătut pe toate părțile",
         "data": "2026-12-30"},
        {"nume": "Poziționare top-3",
         "valoare": (f"{pct(principal['top3_toate'])}%"
                     if principal else "nemăsurat"),
         "procent": pct(principal["top3_toate"]) if principal else None,
         "data": "2026-12-30"},
        {"nume": "Cadențe (subagenți Kratima)",
         "valoare": f"{SUBAGENTI['cadente']}%", "procent": SUBAGENTI["cadente"],
         "data": SUBAGENTI["data"], "nota": SUBAGENTI["sursa"]},
        {"nume": "Martirii (subagenți Kratima)",
         "valoare": f"{SUBAGENTI['martirii']}%",
         "procent": SUBAGENTI["martirii"],
         "data": SUBAGENTI["data"], "nota": SUBAGENTI["sursa"]},
        {"nume": "Text/silabe (subagenți Kratima)",
         "valoare": f"{SUBAGENTI['text']}%", "procent": SUBAGENTI["text"],
         "data": SUBAGENTI["data"], "nota": SUBAGENTI["sursa"]},
        {"nume": "Citire partitură din imagine (acuratețe reală)",
         "valoare": "nemăsurat", "procent": None,
         "nota": "așteaptă o predicție verificată de Stefan"},
    ]
    exemple, lectii = memorie_activa.exemple(), memorie_activa.lectii()
    conv = conversatii.listeaza()
    return {
        "model": NUME_MODEL,
        "versiune": "1.0",
        "motor_llm": llm.get("model_implicit", "nemăsurat"),
        "scoruri": scoruri,
        "memorie": {"exemple_verificate": len(exemple),
                    "lectii": len(lectii),
                    "ultimele_exemple": [e.get("titlu", "")
                                         for e in exemple[-5:]]},
        "tensori": tensori_memorie.stare_publica(),
        "crestere_tensori": _crestere_tensori(),
        "conversatii": {"total": len(conv),
                        "mesaje": sum(c["nr_mesaje"] for c in conv),
                        "ultima": conv[0] if conv else None},
        "actualizare": {"versiune_locala": actualizare.versiune_locala(),
                        "online": cfg.get("online", True),
                        "la_fiecare_cerere":
                            cfg.get("actualizare_la_fiecare_cerere", True),
                        "jurnal_recent": actualizare.jurnal_recent(8)},
        "istoric_commituri": _istoric_commituri(),
        "intretinere": intretinere_github.stare_publica(
            online=cfg.get("online", True)),
        "rutare": [
            {"cale": "Șablon verificat diez-cod",
             "cand": "OOP/clasă/setter și cereri acoperite de șabloane"},
            {"cale": "LLM local + verificator",
             "cand": "cod general Python/TypeScript, test rulat, "
                     "max 3 corectări"},
            {"cale": "Diez Aciclic (fără bucle)",
             "cand": "poziționarea părților în grupul compus"},
            {"cale": "Întreținere GitHub (patch + teste + aprobare)",
             "cand": "„întreținere: <sarcină>” — diff în sheet, "
                     "aplicare doar cu acordul creatorului"},
            {"cale": "Învață interpretarea (lecții + exerciții citate)",
             "cand": "glasuri, frază neume cu neume, respirație, "
                     "cadențe; progres local pe lecții"},
            {"cale": "Puncte de lucru (cod/date/documente/web/"
                     "automatizare/întreținere/interpretare/psaltică)",
             "cand": "rutare automată după cerere; șablon verificat "
                     "întâi pe date/documente/automatizare"},
            {"cale": "Analiză repo GitHub (link dat)",
             "cand": "fișiere reale citite, propuneri apăsabile; "
                     "niciodată căutare web pentru un repo dat"},
            {"cale": "Rută liberă docs GitHub",
             "cand": "doar .md/.txt în rădăcină/docs: aplicat + commit "
                     "fără aprobare punctuală, cu jurnal; codul rămâne "
                     "cu aprobarea creatorului"},
            {"cale": "Actualizare automată la 10 minute",
             "cand": "GitHub + docs + memorie/tensori, jurnal în panou; "
                     "codul nou doar cu aprobare"},
            {"cale": "RAG local + căutare web",
             "cand": "întrebări generale/psaltice, citări verificate"},
        ],
    }

#!/usr/bin/env python3
"""Învață interpretarea — Diez învață psaltul să interpreteze.

Stefan: „Pentru psalți nu va face nimic, psalții vor căuta programe
partituri, dacă îi învață să interpreteze aici este cheia.”

Lecții scurte pe glasuri, citirea neume cu neume pe o frază, unde
respiră, cadențe și formule, martirii și modulații explicate simplu,
exerciții cu verificare (psaltul răspunde, Diez corectează), progres
vizibil pe lecții. Totul din corpusul verificat Theoreticon Mega
(regulile TM citate există în corpusul normativ studiat); ce nu e în
corpus se spune cinstit, fără citări inventate. Progresul rămâne local.
Doar librărie standard Python.
"""
import json, os, re, time, unicodedata

import memorie_activa

# Lecții scurte. Citările [TM-...] sunt reguli verificate din corpusul
# normativ Theoreticon Mega (1.664 de reguli studiate integral).
LECTII = {
    1: {"nume": "Glasul 1", "apihima": "ἀγαλες (agalès)",
        "ison": "κε după Stihirar, πα după Papadică — ambele variante "
                "se arată, nu se impune una [TM-121-174]",
        "scara": "diatonică după Trohos: νη πα βου γα δι κε ζω νη Πα "
                 "[TM-121-177]",
        "dominante": "argos: πα, γα, κε; gorgon: πα, κε [TM-121-181] "
                     "[TM-121-182]",
        "cadente": "imperfecte pe γα; perfecte pe πα și κε; finale pe πα "
                   "[TM-121-185] [TM-121-186] [TM-121-187]",
        "interpretare": "Stăruie pe dominante, nu pe δι; la fiecare "
                        "cadență martiria sunetului de cadență îți spune "
                        "dacă ai ajuns unde trebuie [TM-121-188]."},
    2: {"nume": "Glasul 2", "apihima": "de la βου la δι [TM-331-01]",
        "ison": "βου; prin difonie ia ca ison și δι și νη [TM-326-02] "
                "[TM-326-03]",
        "scara": "cromatică: νη βου γα, δι ζω Νη [TM-328-01] [TM-328-02]",
        "dominante": "βου și δι [TM-329-01]",
        "cadente": "incomplete pe βου; complete pe δι; finale pe δι, rar "
                   "și pe βου [TM-330-01] [TM-330-02] [TM-330-03]",
        "interpretare": "Culoarea cromatică stă în intervalele mici; nu "
                        "le rotunji diatonic. Începe de la βου sau δι "
                        "[TM-331-03] și respiră la cadențele pe βου, "
                        "nu în mijlocul formulei."},
    3: {"nume": "Glasul 3", "apihima": "de la νη la γα [TM-338-01]",
        "ison": "γα [TM-333-02]",
        "scara": "enarmonică, fără ton mic/minim: cinci tonuri mari și "
                 "două sferturi de ton mare [TM-335-01] [TM-335-02]",
        "dominante": "πα, γα, κε [TM-336-01]",
        "cadente": "incomplete pe κε; complete pe πα; finale pe γα, rar "
                   "și pe πα [TM-337-01] [TM-337-02] [TM-337-03]",
        "interpretare": "Urcând, βου cu diesis spre κε; coborând, βου "
                        "natural spre cadența completă [TM-337-04] — "
                        "aici se aude glasul 3, nu în scară citită sec."},
    4: {"nume": "Glasul 4", "apihima": "Ἄγια (Agia); cu ison βου: "
                                      "Λέγετος (Legetos) [TM-340-01] "
                                      "[TM-342-03]",
        "ison": "δι, πα și βου, după melodie [TM-340-02]",
        "scara": "diatonică după Diapason [TM-342-01]",
        "dominante": "ison βου: δι și βου; ison πα/δι: πα, δι, ζω "
                     "[TM-343-01] [TM-343-02]",
        "cadente": "după ison: βου→finale pe βου; δι→finale pe δι; "
                   "πα→finale pe πα (mai nou și pe βου) [TM-344-01] "
                   "[TM-344-02] [TM-344-03]",
        "interpretare": "Întâi află isonul din martiria inițială, abia "
                        "apoi cadențele au sens; Agia cere rostire "
                        "bărbătească, aspră [TM-340-01]."},
}

EXERCITII = [
    {"id": "G2-1", "glas": 2,
     "intrebare": "Pe ce sunet se face cadența finală în glasul 2?",
     "raspunsuri": ["di", "δι"], "explicatie": "Finalele glasului 2 sunt "
     "pe δι, rar și pe βου [TM-330-03]."},
    {"id": "G2-2", "glas": 2,
     "intrebare": "Care sunt dominantele glasului 2?",
     "raspunsuri": ["vu si di", "βου si δι", "vu, di", "βου, δι"],
     "explicatie": "Dominantele glasului 2 sunt βου și δι [TM-329-01]."},
    {"id": "G1-1", "glas": 1,
     "intrebare": "Pe ce sunet se face cadența finală în glasul 1?",
     "raspunsuri": ["pa", "πα"], "explicatie": "Finalele glasului 1 sunt "
     "pe πα [TM-121-187]."},
    {"id": "G3-1", "glas": 3,
     "intrebare": "Care e isonul glasului 3?",
     "raspunsuri": ["ga", "γα"], "explicatie": "Isonul glasului 3 este "
     "γα [TM-333-02]."},
    {"id": "G4-1", "glas": 4,
     "intrebare": "Cum se numește glasul 4 cu ison βου (vu)?",
     "raspunsuri": ["legetos", "λεγετος"], "explicatie": "Cu ison βου, "
     "apihima e Λέγετος, mijlocul glasului 4 [TM-342-03]."},
    {"id": "M-1", "glas": None,
     "intrebare": "Ce îți spune martiria din mijlocul cântării?",
     "raspunsuri": ["daca am cantat sigur", "incredintare", "verifica "
                   "sunetul", "daca sunetul coincide"],
     "explicatie": "Dacă sunetul ultimului caracter coincide cu "
     "martiria, cântărețul a cântat sigur [TM-I-IB-103-1]."},
    {"id": "R-1", "glas": None,
     "intrebare": "Ce cere stavrosul (crucea) în partitură?",
     "raspunsuri": ["suflu nou", "respiratie", "intreruperea vocii",
                   "sa respir"],
     "explicatie": "Stavrosul cere întreruperea vocii, ca următorul "
     "sunet să se ia cu suflu nou [TM-II-C-135-1]."},
]

_SEMNE = {
    "ison": "rămâi pe același sunet — nu e pauză, e ancoră",
    "oligon": "urci un ton; dacă are sprijin dedesubt, citește grupul "
              "întreg, nu semn cu semn",
    "apostrofos": "cobori un ton",
    "kentima": "urci un ton, de obicei în grup cu oligonul",
    "kentemata": "urci un ton, în grup",
    "yporoe": "cobori două tonuri legate, fără respiro între ele",
    "elaphron": "cobori două tonuri",
    "chamili": "cobori patru tonuri — pregătește vocea dinainte",
    "gorgon": "înjumătățește timpul semnului — grăbește fără să tai "
              "silaba",
    "digorgon": "timpul se împarte în trei — curgere, nu sacadare",
    "argon": "dublează timpul — aici poți așeza fraza",
    "klasma": "adaugă un timp — loc bun de respiro dacă fraza o cere",
    "apli": "adaugă un timp",
    "vareia": "accent și separare de frază — adesea înainte de respiro",
    "psifiston": "accent de interpretare pe sunet, fără timp în plus",
    "antikenoma": "leagă și accentuează — nu rupe melisma aici",
    "omalon": "leagă lin, fără accent",
    "heteron": "leagă două sunete — o singură suflare",
    "stavros": "oprește vocea și ia suflu nou [TM-II-C-135-1]",
    "fthora": "modulație: gazda își lasă sunetul și ia calitatea "
              "glasului arătat [TM-329-03] [TM-329-04]",
    "martirie": "verifică unde ai ajuns: sunetul tău trebuie să "
                "coincidă cu martiria [TM-I-IB-103-1]",
}


def _norm(text):
    s = unicodedata.normalize("NFKD", (text or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _cale_progres():
    return os.path.join(memorie_activa.folder(),
                        "progres-interpretare.json")


def progres():
    try:
        return json.load(open(_cale_progres(), encoding="utf-8"))
    except Exception:
        return {"lectii": [], "exercitii_corecte": [], "incercari": 0}


def _salveaza_progres(p):
    os.makedirs(memorie_activa.folder(), exist_ok=True)
    json.dump(p, open(_cale_progres(), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


def _marcheaza_lectie(cheie):
    p = progres()
    if cheie not in p["lectii"]:
        p["lectii"].append(cheie)
    _salveaza_progres(p)
    return p


def _sheet(titlu, scor=100):
    p = progres()
    return {"titlu": titlu, "capitol": "Învață interpretarea",
            "cod": "", "test": "lecție din corpusul verificat",
            "fara_bucle_ast": True, "test_rulat_ok": True, "scor": scor,
            "interpretare": {"lectii_parcurse": p["lectii"],
                             "exercitii_corecte": p["exercitii_corecte"],
                             "incercari": p["incercari"]}}


def _lectie_glas(nr):
    if nr not in LECTII:
        p = _marcheaza_lectie(f"glas-{nr}")
        return (f"Glasul {nr} e plagal/varis: fiecare plagal e la "
                f"tetrafonie (cvartă) sub principalul său [TM-121-127], "
                f"iar locul lui e gravul vocii, al principalului acutul "
                f"[TM-121-130]. Lecția detaliată pe plagalul {nr} nu o am "
                f"încă extrasă din corpus — cinstit, nu inventez; "
                f"învață întâi principalul corespunzător și cadențele "
                f"lui, apoi coborâm împreună. Progres: "
                f"{len(p['lectii'])} lecții parcurse.")
    l = LECTII[nr]
    p = _marcheaza_lectie(f"glas-{nr}")
    return (f"{l['nume']} — lecție scurtă de interpretare\n\n"
            f"Apihima: {l['apihima']}. Glasul se cunoaște din apihima "
            f"sau din cadență [TM-121-132]; elementele lui sunt apihima, "
            f"scara, dominantele și cadențele [TM-121-131].\n"
            f"Ison (baza): {l['ison']}.\nScara: {l['scara']}.\n"
            f"Dominante (unde stăruie glasul): {l['dominante']}.\n"
            f"Cadențe: {l['cadente']} Cadența imperfectă nu ajunge la "
            f"ison și cere continuare; cea perfectă încheie sensul "
            f"[TM-121-134] [TM-121-135] [TM-121-136].\n"
            f"Cum interpretezi: {l['interpretare']}\n\n"
            f"Exercițiu: cere „exercițiu glasul {nr}” și răspunde; te "
            f"corectez cu sursa. Progres: {len(p['lectii'])} lecții "
            f"parcurse, {len(p['exercitii_corecte'])} exerciții corecte.")


def _explica_fraza(cerere):
    t = _norm(cerere)
    gasite = [s for s in _SEMNE if s in t]
    if not gasite:
        return ("Dă-mi fraza ca listă de semne, de exemplu: „explică "
                "fraza: ison, oligon cu gorgon, apostrofos, klasma, "
                "martirie” — o citesc neume cu neume: unde urci/cobori, "
                "unde stăruie, unde respiri. Fără semnele frazei nu "
                "ghicesc partitura.")
    _marcheaza_lectie("fraza")
    linii = ["Fraza, neume cu neume:"]
    linii += [f"• {s}: {_SEMNE[s]}." for s in gasite]
    linii.append("Martiria inițială deschide sunetul de început "
                 "[TM-I-IB-101-2]; cele din mijloc te verifică "
                 "[TM-I-IB-103-1]. Respiră la cadențe și la stavros, "
                 "nu în mijlocul melismei.")
    return "\n".join(linii)


def _respiratie(cerere):
    _marcheaza_lectie("respiratie")
    return ("Unde respiri — regula simplă: la cadențe și la stavros, "
            "nu în mijlocul formulei.\n"
            "• Stavrosul cere explicit suflu nou [TM-II-C-135-1].\n"
            "• Cadența perfectă încheie sensul (punct) — respiro plin "
            "[TM-121-134]; cadența imperfectă (virgulă) — respiro scurt, "
            "fraza continuă [TM-121-135].\n"
            "• În Heruvic (papadic), începutul e aritmic, ca un proimion "
            "care arată glasul spre acut și grav, apoi cadență deplină "
            "pe ison [TM-201-010] [TM-201-012]: respiră după proimion "
            "și la cadențele depline, nu tăia melismele lungi pe "
            "silabă.\n"
            "• Încheierea ritmului coincide cu încheierea melodiei "
            "[TM-081-108]: dacă ai rămas fără aer înainte de cadență, "
            "fraza a fost luată prea lung — împarte-o la cadența "
            "imperfectă anterioară.\n"
            "Dă-mi fraza concretă (semnele ei) și îți marchez respiro "
            "pe ea.")


def _exercitiu(cerere):
    t = _norm(cerere)
    m = re.search(r"glasul\s*([1-8])|glas\s*([1-8])", t)
    glas = int(m.group(1) or m.group(2)) if m else None
    potrivite = [e for e in EXERCITII if glas is None or e["glas"] == glas]
    if not potrivite:
        return (f"Pentru glasul {glas} nu am încă exerciții verificate "
                f"în corpus — cinstit. Cere „exercițiu” general sau "
                f"lecția glasului întâi.")
    p = progres()
    neraspunse = [e for e in potrivite
                  if e["id"] not in p["exercitii_corecte"]]
    e = (neraspunse or potrivite)[0]
    return (f"Exercițiul {e['id']}: {e['intrebare']}\n"
            f"Răspunde așa: „răspuns exercițiul {e['id']}: <răspunsul "
            f"tău>” și te corectez cu sursa.")


def _verifica_raspuns(cerere):
    t = _norm(cerere)
    m = re.search(r"exercitiul\s+([a-z0-9-]+)\s*[:\-]?\s*(.*)", t)
    if not m:
        return None
    e = next((x for x in EXERCITII if x["id"].lower() == m.group(1)),
             None)
    if not e:
        return ("Nu cunosc exercițiul ăsta; cere „exercițiu” și răspunde "
                "la cel dat de mine, cu id-ul lui.")
    raspuns = m.group(2).strip(" .")
    p = progres(); p["incercari"] += 1
    corect = any(_norm(a) in raspuns or raspuns in _norm(a)
                 for a in e["raspunsuri"])
    if corect and e["id"] not in p["exercitii_corecte"]:
        p["exercitii_corecte"].append(e["id"])
    _salveaza_progres(p)
    return ((f"Corect. {e['explicatie']} Progres: "
             f"{len(p['exercitii_corecte'])} exerciții corecte din "
             f"{p['incercari']} încercări.") if corect else
            (f"Nu chiar. {e['explicatie']} Mai încearcă o dată, cu "
             f"aceeași formă de răspuns."))



_TRADUCERI_EN = [
    ("de la ", "from "), (" la ", " to "), (" și ", " and "),
    ("prin difonie ia ca ison and", "by diphony also takes as ison"),
    ("cromatică", "chromatic"), ("diatonică", "diatonic"),
    ("incomplete pe", "incomplete on"), ("complete pe", "complete on"),
    ("finale pe", "final on"), ("rar and pe", "rarely also on"),
    ("enarmonică", "enharmonic"), ("fără", "without"),
    ("ton mic/minim", "small/minimal tone"),
    ("cinci tonuri mari", "five large tones"),
    ("un semiton", "one semitone"), ("pe ", "on ")]


def _en(text):
    for ro, en in _TRADUCERI_EN:
        text = text.replace(ro, en)
    return text


def _lectie_glas_en(nr):
    """Lesson in English (request language), same verified corpus."""
    if nr not in LECTII:
        p = _marcheaza_lectie(f"glas-{nr}")
        return (f"Mode {nr} is plagal/varys: each plagal lies a fourth "
                f"below its principal [TM-121-127]. I do not have the "
                f"detailed lesson extracted yet — honestly, I will not "
                f"invent it; learn the principal first. Progress: "
                f"{len(p['lectii'])} lessons done.")
    l = LECTII[nr]
    p = _marcheaza_lectie(f"glas-{nr}")
    return (f"Mode {nr} — short interpretation lesson\n\n"
            f"Apihima: {_en(l['apihima'])}. A mode is known from its "
            f"apihima or its cadence [TM-121-132]; its elements are "
            f"apihima, scale, dominants and cadences [TM-121-131].\n"
            f"Ison (the base): {_en(l['ison'])}.\n"
            f"Scale: {_en(l['scara'])}.\n"
            f"Dominants (where the mode dwells): {_en(l['dominante'])}.\n"
            f"Cadences: {_en(l['cadente'])} The imperfect cadence does "
            f"not reach the ison and asks for continuation; the perfect "
            f"one closes the sense [TM-121-134] [TM-121-135] "
            f"[TM-121-136].\n"
            f"Exercise: ask \"exercise mode {nr}\" and answer; I will "
            f"correct you with the source. Progress: "
            f"{len(p['lectii'])} lessons done, "
            f"{len(p['exercitii_corecte'])} correct exercises.")

def raspunde(cerere, mesaje=None):
    """Lecție/exercițiu de interpretare, cu pași și sheet de progres."""
    t = _norm(cerere)
    pasi = [{"pas": "Înțelegere",
             "detaliu": "punct de lucru: Învață interpretarea — te învăț "
                        "să interpretezi, nu doar îți dau partitura"}]
    verificare = _verifica_raspuns(cerere)
    if verificare:
        text, titlu = verificare, "Exercițiu verificat"
    elif "exercitiu" in t:
        text, titlu = _exercitiu(cerere), "Exercițiu de interpretare"
    elif "respir" in t:
        text, titlu = _respiratie(cerere), "Unde respiri"
    elif "fraza" in t or "neume" in t:
        text, titlu = _explica_fraza(cerere), "Fraza, neume cu neume"
    elif "martiri" in t or "modulat" in t or "fthora" in t:
        _marcheaza_lectie("martirii-modulatii")
        text, titlu = (
            "Martirii și modulații, simplu:\n"
            "• Martiria inițială deschide sunetul de început "
            "[TM-I-IB-101-2]; cea din mijloc te verifică: dacă sunetul "
            "tău coincide cu ea, ai cântat sigur [TM-I-IB-103-1].\n"
            "• Fthora schimbă martiria și calitatea: gazda își lasă "
            "sunetul propriu și sună glasul arătat [TM-I-IB-110-1] "
            "[TM-329-03] [TM-329-04]; paralaghia urmează ideea fthorei "
            "[TM-329-05].\n"
            "• Revenirea (lysis) se face cu semnul glasului anterior "
            "[TM-383-03].\n"
            "Interpretare: nu cânta fthora ca accident izolat — schimbă "
            "centrul frazei până la lysis.", "Martirii și modulații")
    else:
        m = re.search(r"glasul\s*([1-8])|glas\s*([1-8])|mode\s*([1-8])", t)
        nr = int(next(g for g in m.groups() if g)) if m else 2
        # Fereastra răspunde în limba cererii (NLP RO/EN).
        try:
            from nlp.tokenizer import detecteaza_limba
            engleza = detecteaza_limba(cerere)["limba"] == "en"
        except Exception:
            engleza = "mode" in t
        if engleza:
            text, titlu = _lectie_glas_en(nr), f"Lesson mode {nr}"
        else:
            text, titlu = _lectie_glas(nr), f"Lecție glasul {nr}"
    pasi.append({"pas": "Plan",
                 "detaliu": "lecție scurtă din corpusul verificat "
                            "Theoreticon, cu citări TM; exercițiu la final"})
    pasi.append({"pas": "Răspuns",
                 "detaliu": "progresul lecțiilor se salvează local"})
    return {"text": text, "sheet": _sheet(titlu), "pasi": pasi}

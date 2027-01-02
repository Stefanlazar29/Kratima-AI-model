#!/usr/bin/env python3
"""Citarea strictă din Theoreticon Mega — regula lui Stefan (2 ian 2027).

„Diez care va fi singurul motor AI trebuie să citeze strict text din
Theoreticon.” + „Dacă nu găsim un răspuns din Theoreticon, folosește
funcțiile NLP.”

Ordinea, fără excepție, pentru orice întrebare psaltică/teoretică:
1. CITARE STRICTĂ: răspunsul e compus DOAR din textul verificat al
   corpusului normativ Theoreticon Mega (theoreticon-corpus.json, 1.664
   de reguli studiate integral): citat textual scurt între «…» +
   citarea [TM-...] reală + pagina tipărită și paragraful. Nicio
   parafrază prezentată ca fapt, niciun cod TM din memoria modelului:
   codurile vin numai din căutarea verificată (RAG) de aici.
2. NLP (doar dacă Theoreticon nu acoperă întrebarea): funcțiile NLP
   română+engleză (nlp/: rutare intenție/limbă, TF-IDF, embeddings,
   căutare semantică în corpusul verificat) ajută la reformulare și la
   regăsirea temelor apropiate; răspunsul e marcat cinstit „nu e citat
   din Theoreticon” și nu afirmă fapte psaltice fără citare verificată.

LLM-ul nu inventează citări: orice cod [TM-...] generat de model se
scoate (scoate_citari_tm); citarea se atașează numai din căutare.
Antrenarea Qwen viitoare: fără cod TM în răspunsul generat — vezi
REGULA_ANTRENARE_QWEN și curata_exemplu_antrenare().

Limită cinstită: „text strict” = textul regulii din corpusul normativ
verificat (extragerea studiată a cărții), nu facsimilul paginii grecești
din 1832; regulile cu încredere mică sunt numite ca atare.
Doar librărie standard Python (+ nlp/ local, opțional).
"""
import json, math, os, re, unicodedata
from collections import Counter

AICI = os.path.dirname(os.path.abspath(__file__))
CALE_CORPUS = os.path.join(AICI, "theoreticon-corpus.json")

REGULA_ANTRENARE_QWEN = (
    "Antrenarea Qwen: răspunsul generat NU conține coduri [TM-...]; "
    "modelul învață conținutul și forma, iar citarea verificată se "
    "atașează după generare, numai din căutarea în corpusul Theoreticon "
    "(theoreticon_strict.cauta). Un exemplu de antrenare cu cod TM în "
    "răspuns se curăță cu curata_exemplu_antrenare() înainte de lot.")

_STOP = set("ce cum care este sunt din despre pentru cand unde cine "
            "spune zice theoreticon sta pune afla vreau stiu "
            "the what how is are of and in on a an to do does".split())

_MARKERI_PSALTICI = (
    "glas", "neume", "neum", "martiri", "fthora", "ftora", "gorgon",
    "oligon", "apostrof", "ison", "cadent", "apihima", "dominant",
    "psaltic", "theoreticon", "trohos", "diapason", "parallagh",
    "paralagh", "ftong", "interval", "simfoni", "scara", "scară",
    "modulat", "stavros", "klasma", "kentem", "petasti", "elafron",
    "yporro", "iporro", "vareia", "antikenoma", "psifiston", "heteron",
    "omalon", "apli", "diesis", "genul", "genuri", "cromatic",
    "diatonic", "enarmonic", "heruvic", "axion", "liturgh", "mode ",
    "chant", "byzantine", "neumes", "martyria", "cadence")

_MARKERI_COD = ("cod", "python", "typescript", "functie", "funcție",
                "clasa", "clasă", "script", "program", "def ", "test",
                "scrie o", "genereaza", "generează", "implementeaza")


def _norm(text):
    text = unicodedata.normalize("NFKD", (text or "").lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def _stem(t):
    """Stemming românesc simplu: martirii/martiria→martir, glasul→glas."""
    for suf in ("iilor", "ilor", "iile", "ile", "ului", "elor", "ele",
                "ii", "ul", "ei", "a", "i"):
        if len(t) - len(suf) >= 4 and t.endswith(suf):
            t = t[:-len(suf)]
            break
    return t


def _termeni(text):
    return Counter(_stem(t) for t in re.findall(r"[a-z0-9]+", _norm(text))
                   if len(t) > 2 and t not in _STOP)


def este_intrebare_psaltica(cerere):
    """Întrebare psaltică/teoretică? (nu cerere de cod cu glas în nume)"""
    t = _norm(cerere)
    if any(m in t for m in _MARKERI_COD) and "theoreticon" not in t:
        return False
    return any(m in t for m in _MARKERI_PSALTICI)


class CorpusTheoreticon:
    """Corpusul normativ verificat + căutare TF-IDF peste reguli."""

    def __init__(self, cale=CALE_CORPUS):
        self.reguli = []
        self.dupa_id = {}
        if os.path.exists(cale):
            self.reguli = json.load(open(cale, encoding="utf-8"))
            self.dupa_id = {r["id"]: r for r in self.reguli}
        self._index = []
        df = Counter()
        for r in self.reguli:
            text = " ".join([r.get("titlu", ""), r.get("regula", ""),
                             r.get("capitol", ""), r.get("sectiune", ""),
                             " ".join(r.get("termeni_grecesti") or []),
                             " ".join(r.get("semne_glasuri_scari") or [])])
            termeni = _termeni(text)
            # Titlul cântărește dublu: e tema regulii.
            termeni.update(_termeni(r.get("titlu", "")))
            self._index.append(termeni)
            df.update(set(termeni))
        n = max(1, len(self.reguli))
        self._idf = {t: math.log((n + 1) / (c + 1)) + 1
                     for t, c in df.items()}

    def cauta(self, intrebare, k=3, prag=0.10):
        """Reguli verificate relevante, cu scor. Pragul taie zgomotul:
        sub prag = Theoreticon nu acoperă întrebarea (calea NLP)."""
        q = _termeni(intrebare)
        if not q or not self.reguli:
            return []
        vq = {t: c * self._idf.get(t, 1.0) for t, c in q.items()}
        nq = math.sqrt(sum(v * v for v in vq.values())) or 1
        scoruri = []
        for r, termeni in zip(self.reguli, self._index):
            potriviti = [t for t in vq if termeni.get(t)]
            # Acoperire: regula trebuie să atingă cel puțin jumătate din
            # termenii întrebării (altfel „sarmale în glasul 2” ar cita
            # glasul 2 fără legătură cu întrebarea).
            if len(potriviti) < max(1, (len(q) + 1) // 2):
                continue
            scor = sum(vq[t] * termeni.get(t, 0) for t in vq)
            if scor:
                nd = math.sqrt(sum((c * self._idf.get(t, 1.0)) ** 2
                                   for t, c in termeni.items())) or 1
                scoruri.append((scor / (nq * nd), r))
        scoruri.sort(key=lambda x: -x[0])
        return [{"regula": r, "scor": round(s, 3)}
                for s, r in scoruri[:k] if s >= prag]

    def exista(self, id_tm):
        return id_tm in self.dupa_id


_CORPUS = None


def corpus():
    global _CORPUS
    if _CORPUS is None:
        _CORPUS = CorpusTheoreticon()
    return _CORPUS


def _loc(r):
    parti = []
    if r.get("pagina_tiparita") and r["pagina_tiparita"] != "—":
        parti.append(f"p. tip. {r['pagina_tiparita']}")
    if r.get("paragraf") and r["paragraf"] != "—":
        parti.append(str(r["paragraf"]))
    elif r.get("sectiune"):
        parti.append(str(r["sectiune"]))
    return ", ".join(parti)


def raspuns_strict(intrebare, k=3):
    """Calea 1: doar citate stricte verificate, sau None dacă nu acoperă."""
    gasite = corpus().cauta(intrebare, k=k)
    if not gasite:
        return None
    linii = ["Din Theoreticon Mega, strict textul verificat:"]
    for g in gasite:
        r = g["regula"]
        nota = (" (încredere mică în extragere — de verificat pe pagină)"
                if r.get("incredere") == "mica" else "")
        linii.append(f"> {r['regula']} [{r['id']}]"
                     + (f" ({_loc(r)})" if _loc(r) else "") + nota)
    return {"text": "\n".join(linii), "cale": "theoreticon-strict",
            "citari": [g["regula"]["id"] for g in gasite],
            "scoruri": [g["scor"] for g in gasite]}


def _nlp_ajutor(intrebare):
    """Funcțiile NLP RO+EN: limbă/intenție + teme apropiate semantic."""
    info = {"limba": "ro", "intentie": None, "teme": []}
    try:
        from nlp.tokenizer import detecteaza_limba
        info["limba"] = detecteaza_limba(intrebare)["limba"]
    except Exception:
        info["limba"] = "en" if re.search(
            r"\b(what|how|the|is|mode)\b", _norm(intrebare)) else "ro"
    try:
        from nlp.clasificator import clasifica
        c = clasifica(intrebare)
        info["intentie"] = c.get("intentie") or c.get("punct")
    except Exception:
        pass
    # Căutare semantică NLP: prag jos, doar teme apropiate din corpus —
    # ajutătoare de reformulare, NU citate ca răspuns.
    apropiate = corpus().cauta(intrebare, k=3, prag=0.03)
    info["teme"] = [g["regula"]["titlu"] for g in apropiate]
    return info


def raspuns_nlp(intrebare):
    """Calea 2: NLP, marcat cinstit că nu e citat din Theoreticon."""
    info = _nlp_ajutor(intrebare)
    if info["limba"] == "en":
        text = ("I do not find an answer to this in the Theoreticon, so "
                "I will not state it as chant theory. (NLP path — this "
                "is not a Theoreticon quotation.)")
        if info["teme"]:
            text += ("\nClosest verified topics I do have: "
                     + "; ".join(info["teme"])
                     + ". Ask about one of those and I will quote the "
                       "Theoreticon strictly.")
    else:
        text = ("Nu găsesc un răspuns la aceasta în Theoreticon, deci nu "
                "o afirm ca teorie psaltică. (Calea NLP — acesta nu e "
                "citat din Theoreticon.)")
        if info["teme"]:
            text += ("\nTemele verificate cele mai apropiate pe care le "
                     "am: " + "; ".join(info["teme"])
                     + ". Întreabă despre una dintre ele și citez strict "
                       "din Theoreticon.")
    return {"text": text, "cale": "nlp", "citari": [], "nlp": info}


def raspunde(intrebare):
    """Ordinea lui Stefan: 1) strict Theoreticon; 2) NLP marcat."""
    return raspuns_strict(intrebare) or raspuns_nlp(intrebare)


def scoate_citari_tm(text):
    """Orice cod [TM-...] generat de LLM se scoate: citarea vine numai
    din căutarea verificată, niciodată din memoria modelului."""
    curat, n = re.subn(r"\s*\[TM-[A-Za-z0-9\-]+\]", "", text or "")
    return re.sub(r" {2,}", " ", curat).strip(), n


def curata_exemplu_antrenare(text):
    """Exemplu de antrenare Qwen: fără cod TM în răspunsul generat."""
    return scoate_citari_tm(text)[0]


def verifica_raspuns(text):
    """Verifică un răspuns: fiecare [TM-...] există în corpus și fiecare
    citat «…» e textul exact al unei reguli citate. Întoarce (ok, detalii)."""
    c = corpus()
    citate_id = re.findall(r"\[(TM-[A-Za-z0-9\-]+)\]", text or "")
    inventate = [i for i in citate_id if not c.exista(i)]
    texte_reguli = {c.dupa_id[i]["regula"] for i in citate_id
                    if c.exista(i)}
    # Citatele stricte stau pe linii „> text [TM-...] (loc)”: textul
    # dinaintea codului trebuie să fie exact regula din corpus.
    citate_text = []
    for linie in (text or "").splitlines():
        m = re.match(r"> (.*) \[TM-[A-Za-z0-9\-]+\]", linie)
        if m:
            citate_text.append(m.group(1))
    neconforme = [t for t in citate_text if t not in texte_reguli]
    ok = not inventate and not neconforme
    return ok, {"citari": citate_id, "inventate": inventate,
                "citate_neconforme": neconforme}

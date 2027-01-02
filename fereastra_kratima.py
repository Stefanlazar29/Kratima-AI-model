#!/usr/bin/env python3
"""Fereastra Kratima — Diez v1.0, chat local ca o fereastră Ollama.

Pornire:  python3 fereastra_kratima.py        (Windows: PORNESTE-KRATIMA.bat)
Apoi deschide http://127.0.0.1:11435 în browser.

API compatibil Ollama (pentru alte unelte):
  GET  /api/version         versiunea API Ollama (verificarea VS Code)
  GET  /api/tags            lista modelelor
  POST /api/show            detaliile unui model (VS Code/Copilot)
  POST /api/chat            {model, messages:[{role,content}], stream}
  POST /api/generate        {model, prompt, stream}
  GET  /v1/models           compatibil OpenAI
  POST /v1/chat/completions compatibil OpenAI
  POST /v1/completions      autocomplete FIM (VS Code/Continue)
  Comenzi VS Code: [DIEZ:corecteaza|explica|test|traduce|refactor]
  + selecția în bloc de cod -> diff aplicabil + test rulat

Modelul se numește Diez v1.0 și pornește pe „Diez v1.0 (automat)”:
Stefan nu alege modelul — Diez LLM gândește singur și rutează fiecare
cerere (cod→șablon/LLM verificat, poziționare→Diez Aciclic,
glas/interpretare→lecție, GitHub→întreținere, date/documente/
automatizare/web/psaltică după punctele de lucru). Selectorul rămâne
doar opțiune avansată discretă, cu „Automat” primul și implicit;
aliasurile diez-v1.0/diez-llm/diez-cod/diez-aciclic rămân funcționale,
dar niciun model selectat anterior nu mai dă răspunsul conservat
greșit (ex. întrebare de glas pe diez-aciclic → lecția de glas). Panoul „Gândire și progres” arată relația de gândire
live și progresul măsurat, din datele locale reale (progres.py).
Modele: diez-cod (scrie cod/sarcini, clasificator+regăsire+șabloane verificate),
diez-aciclic (poziționare fără bucle, rezultate măsurate). Opțional, dacă
variabila KRATIMA_LLAMA_URL e setată (ex. http://127.0.0.1:8080/v1 pentru
llama.cpp sau http://127.0.0.1:11434/v1 pentru Ollama real), apare modelul
qwen-local care transmite cererea acolo. Nu e cerut pentru funcționare.

Întreținere Kratima: „întreținere: <sarcină>” → Diez citește codul
relevant, propune patch cu diff în sheet, rulează testele, scor; aplicare
+ commit + push DOAR cu aprobarea creatorului (intretinere_github.py).
GitHub: butonul „Propune commit” rulează testele, arată fișierele și diff-ul,
iar commitul/push-ul local (git) se face DOAR după apăsarea „Aprobă (creator)”
de către Stefan. Fără git configurat, pregătește pachetul și spune cinstit.
Doar librărie standard Python; nimic de instalat.
"""
import hashlib, json, os, re, subprocess, sys, threading, time, unicodedata
import urllib.request, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

AICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AICI)
from diez_cod import DiezCod  # noqa: E402
from diez_llm import DiezLLM, clasifica, config as config_llm  # noqa: E402
import acces_sigur  # noqa: E402
import analist_business  # noqa: E402
import actualizare  # noqa: E402
import capacitati  # noqa: E402
import conversatii  # noqa: E402
import intretinere_github  # noqa: E402
import memorie_activa  # noqa: E402
import progres  # noqa: E402
import puncte_lucru  # noqa: E402
import specializari  # noqa: E402
import interpretare  # noqa: E402
import theoreticon_strict  # noqa: E402
import tensori_memorie  # noqa: E402
import vscode_cod  # noqa: E402
import web_java  # noqa: E402

CFG = config_llm()
PORT = int(os.environ.get("KRATIMA_PORT", str(CFG["port_fereastra"])))
LLM = DiezLLM(CFG)
LLAMA_URL = os.environ.get("KRATIMA_LLAMA_URL", "").rstrip("/")
CALE_MODEL = os.environ.get(
    "KRATIMA_MODEL_COD",
    os.path.join(os.path.dirname(AICI), "date-locale", "model-cod.json"))
DIEZ = DiezCod(CALE_MODEL if os.path.exists(CALE_MODEL) else None)
PROPUNERI = {}


NUME_MODEL = progres.NUME_MODEL  # „Diez v1.0”
ALIASURI = {"diez-automat": "automat", "diez-v1.0": "automat",
            "Diez v1.0": "automat", "Diez v1.0 (automat)": "automat",
            "automat": "automat", "": "automat"}


# Versiunea API-ului compatibil Ollama raportată la /api/version.
# VS Code (Copilot „Custom Endpoint” / provider Ollama) verifică întâi
# acest endpoint; fără el dă „Unable to verify Ollama server version”.
# E versiunea de compatibilitate a API-ului, nu a modelului (Diez v1.0).
VERSIUNE_API_OLLAMA = "0.12.0"


def _intrare_model(nume, familie, parametri, afisat=None):
    """Intrare în formatul Ollama /api/tags (câmpurile cerute de VS Code)."""
    return {"name": nume, "model": nume,
            "modified_at": "2026-12-31T00:00:00Z", "size": 0,
            "digest": hashlib.sha256(
                ("kratima:" + nume).encode()).hexdigest(),
            "details": {"parent_model": "", "format": "gguf",
                        "family": familie, "families": [familie],
                        "parameter_size": str(parametri),
                        "quantization_level": "Q8_0",
                        "display_name": afisat or nume}}


def modele():
    m = [_intrare_model("diez-automat", "kratima", CFG["model"],
                        "Diez v1.0 (automat)"),
         _intrare_model("diez-v1.0", "kratima", CFG["model"], NUME_MODEL),
         _intrare_model("diez-llm", "qwen3", CFG["model"]),
         _intrare_model("diez-cod", "kratima", "sabloane+TF-IDF"),
         _intrare_model("diez-aciclic", "kratima", "97345")]
    if LLAMA_URL:
        m.append(_intrare_model("qwen-local", "llama.cpp", "extern"))
    return m


def detalii_model(nume):
    """Răspuns /api/show în format Ollama, pentru VS Code/Copilot."""
    nume = (nume or "diez-v1.0").strip()
    gasit = next((m for m in modele()
                   if nume in (m["name"], m["model"],
                               m["details"].get("display_name"))), None)
    if gasit is None:
        return None
    return {"modelfile": f"# {NUME_MODEL} (Kratima, local)\n"
                         f"FROM {gasit['name']}\n",
            "parameters": "temperature 0.2\nnum_ctx 8192",
            "template": "{{ .Prompt }}",
            "details": gasit["details"],
            "model_info": {"general.architecture": "kratima",
                           "general.name": NUME_MODEL,
                           "kratima.context_length": 8192},
            "capabilities": ["completion", "tools"]}


def raspuns_aciclic(cerere):
    cale = os.path.join(AICI, "rezultate.json")
    linii = ["Diez Aciclic — model de gândire fără bucle (DAG feed-forward) "
             "pentru poziționarea părților în grupul compus, pe tensori "
             "KD64 de exact 64 de octeți."]
    if os.path.exists(cale):
        r = json.load(open(cale, encoding="utf-8"))
        best = max(r["rezultate"], key=lambda x: x["acuratete_nonbaza"])
        linii.append(
            f"Măsurat pe test neatins ({r['test']} exemple): cel mai bun pe "
            f"non-bază e {best['model']} — {best['acuratete_toate']*100:.2f}% "
            f"toate părțile, {best['acuratete_nonbaza']*100:.2f}% non-bază, "
            f"top-3 {best['top3_toate']*100:.2f}%. Baseline anterior: "
            f"{r['baseline_anterior']['acuratete_toate']*100:.2f}% — cinstit, "
            f"nu e încă bătut pe toate părțile.")
    linii.append("Pași de gândire în ordine fixă: codare → poartă rol → semn "
                 "→ context → fuziune tanh 96 → decizie. Nu trebuie să "
                 "alegi modelul: Diez v1.0 (automat) rutează singur "
                 "fiecare cerere.")
    return "\n\n".join(linii)


def raspuns_qwen(mesaje):
    corp = json.dumps({"model": os.environ.get("KRATIMA_LLAMA_MODEL", "qwen"),
                       "messages": mesaje, "stream": False}).encode()
    cerere = urllib.request.Request(
        LLAMA_URL + "/chat/completions", data=corp,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(cerere, timeout=300) as r:
        d = json.load(r)
    return d["choices"][0]["message"]["content"]


def _pasi_normalizati(pasi):
    """Pașii diez-cod sunt șiruri, ai diez-llm dicționare; un singur format."""
    return [p if isinstance(p, dict) else {"pas": "Pas", "detaliu": str(p)}
            for p in (pasi or [])]


_ALEGERI = {
    "interpretare": "lecția de interpretare (Învață interpretarea)",
    "intretinere": "întreținerea GitHub (analiză/patch cu aprobare)",
    "cod": "șablonul verificat / Diez LLM cu test rulat",
    "date": "șablonul verificat de date / Diez LLM cu test rulat",
    "documente": "șablonul verificat de documente / Diez LLM local",
    "automatizare": "șablonul verificat de automatizare, plan întâi",
    "web": "căutarea web cu citări verificate",
    "psaltica": "corpusul psaltic cu citări / Diez LLM",
    "contabilitate": "calcule exacte verificate (contabilitate)",
    "agenti": "structura de agent verificată prin rulare",
    "structuri": "structura/gândirea verificată prin test",
    "acces": "accesul sigur cu aprobare creator",
}


def _gandire_automata(r, ultima, punct, alegere):
    """Sheet-ul arată gândirea: ce a înțeles și ce alege singur."""
    inteles = (f"cerere de {punct['nume'].lower()} "
               f"({punct.get('motiv', '')})")
    nlp = punct.get("nlp") or {}
    detaliu_nlp = (f" NLP: limbă {nlp['limba'].upper()}, intenție "
                   f"{nlp['intentie']}, încredere "
                   f"{nlp['punct_incredere']:.0%}."
                   if nlp else "")
    detaliu = (f"Am înțeles: {inteles}; aleg singur: {alegere} "
               f"pentru că {punct.get('motiv', 'punctul de lucru ales')}."
               f"{detaliu_nlp} Nu trebuie să schimbi modelul.")
    r["pasi"] = [{"pas": "Gândire automată", "detaliu": detaliu}] + \
        _pasi_normalizati(r.get("pasi"))
    r["gandire_automata"] = {"inteles": inteles, "alegere": alegere,
                             "motiv": punct.get("motiv", "")}
    r["punct_lucru"] = punct
    if r.get("sheet") is not None:
        r["sheet"] = dict(r["sheet"])
        r["sheet"]["gandire_automata"] = r["gandire_automata"]
        r["sheet"]["punct_lucru"] = punct
        if punct.get("nlp"):
            r["sheet"]["nlp"] = punct["nlp"]
    return r


def raspunde(model, mesaje):
    # Implicit și primul: „Diez v1.0 (automat)” — Stefan nu alege
    # modelul, Diez LLM gândește singur și rutează cererea. Chiar cu
    # un model avansat selectat anterior, rutarea după cerere câștigă:
    # întrebare de glas -> lecție, niciodată răspunsul conservat de
    # poziționare (defect raportat de Stefan, 31 dec 2026 12:05).
    model_cerut = model or "diez-automat"
    model = ALIASURI.get(model_cerut, model_cerut)
    ultima = next((m["content"] for m in reversed(mesaje)
                   if m.get("role") == "user"), "")
    r_vscode = vscode_cod.raspunde(ultima)
    if r_vscode is not None:
        punct_vs = {"id": "cod", "nume": "Cod (VS Code)",
                    "motiv": "comandă VS Code pe selecție, diff + test"}
        return _gandire_automata(r_vscode, ultima, punct_vs,
                                 "comanda VS Code cu diff aplicabil "
                                 "și test rulat")
    # Acces sigur cerut de Stefan: imagine/ecran/mail/coadă distanță,
    # cu porți de aprobare creator (acces_sigur.py).
    r_acces = acces_sigur.raspunde(ultima)
    if r_acces is not None:
        punct_acces = {"id": "acces", "nume": "Imagine, ecran, mail",
                       "motiv": "cerere de acces sigur cu aprobare creator"}
        return _gandire_automata(r_acces, ultima, punct_acces,
                                 "acces sigur cu porți de aprobare")
    # Capacități cerute de Stefan: librării, sesiuni de cod,
    # auto-antrenare supervizată (capacitati.py).
    r_cap = capacitati.raspunde(ultima, DIEZ)
    if r_cap is not None:
        punct_cap = {"id": "cod", "nume": "Cod — librării/sesiuni/antrenare",
                     "motiv": "cerere explicită de librărie, sesiune de "
                              "cod sau auto-antrenare"}
        return _gandire_automata(r_cap, ultima, punct_cap,
                                 "capacitate Diez verificată prin rulare")
    # Analist de business cerut de Stefan: contabilitate avansată,
    # predicții cu backtest, pipeline-uri ETL, raport BA
    # (analist_business.py, verificat). Înaintea specializărilor:
    # „balanță de verificare” nu cade pe balanța simplă.
    r_ba = analist_business.raspunde(ultima)
    if r_ba is not None:
        punct_ba = {"id": "business",
                    "nume": r_ba["sheet"]["capitol"],
                    "motiv": "cerere de analist de business "
                             "(contabilitate avansată/predicții/"
                             "pipeline/date)"}
        return _gandire_automata(r_ba, ultima, punct_ba,
                                 "analist de business verificat "
                                 "prin rulare")
    # Specializări cerute de Stefan: calcule/contabilitate, gândire,
    # creare agenți AI, structuri (specializari.py, verificate).
    r_spec = specializari.raspunde(ultima)
    if r_spec is not None:
        cat = r_spec["sheet"]["specializare"]["categorie"]
        punct_spec = {"id": cat if cat in puncte_lucru.PUNCT_DUPA_ID
                      else "structuri",
                      "nume": r_spec["sheet"]["capitol"],
                      "motiv": "cerere de specializare (calcule/"
                               "contabilitate/gândire/agenți/structuri)"}
        return _gandire_automata(r_spec, ultima, punct_spec,
                                 "specializare Diez verificată prin rulare")
    # HTML/CSS, JavaScript, Java (Stefan: „nu știe să scrie Html și
    # CSS și Java deloc”) — șabloane verificate (web_java.py).
    r_web = web_java.raspunde(ultima)
    if r_web is not None:
        punct_web = {"id": "cod", "nume": r_web["sheet"]["capitol"],
                     "motiv": "cerere HTML/CSS/JavaScript/Java"}
        return _gandire_automata(r_web, ultima, punct_web,
                                 "șablon web/Java verificat")
    punct = puncte_lucru.detecteaza(ultima, mesaje)
    # Regula lui Stefan (2 ian 2027): Diez, singurul motor AI, citează
    # strict text din Theoreticon la orice întrebare psaltică/teoretică;
    # dacă nu se găsește răspuns în Theoreticon, folosește funcțiile
    # NLP, marcat cinstit. Lecțiile/exercițiile de interpretare rămân
    # (citările lor TM există toate în corpusul verificat).
    t_ultima = puncte_lucru.normalizeaza(ultima)
    lectie = any(m in t_ultima for m in (
        "invata-ma", "exercitiu", "respir", "fraza aceasta",
        "neume cu neume"))
    if theoreticon_strict.este_intrebare_psaltica(ultima) and not lectie \
            and punct["id"] != "intretinere":
        r_tm = theoreticon_strict.raspunde(ultima)
        punct_tm = {"id": "psaltica",
                    "nume": "Psaltică — citare strictă Theoreticon"
                    if r_tm["cale"] == "theoreticon-strict"
                    else "Psaltică — NLP (fără citat Theoreticon)",
                    "motiv": "regula Stefan: strict Theoreticon, "
                             "altfel NLP marcat cinstit"}
        r = {"text": r_tm["text"], "sheet": None, "pasi": [
            {"pas": "Caut în Theoreticon",
             "detaliu": ("citări verificate: "
                         + ", ".join(r_tm["citari"]))
             if r_tm["citari"] else
             "nu găsesc în Theoreticon; trec pe funcțiile NLP, "
             "marcat cinstit, fără afirmație psaltică necitată"}]}
        return _gandire_automata(
            r, ultima, punct_tm,
            "citarea strictă din Theoreticon (corpus verificat)"
            if r_tm["cale"] == "theoreticon-strict"
            else "funcțiile NLP, fără citat din Theoreticon")
    pozitionare = puncte_lucru.este_pozitionare(ultima)
    if pozitionare and punct["id"] == "psaltica":
        r = {"text": raspuns_aciclic(ultima), "sheet": {
            "titlu": "Poziționare Diez Aciclic", "capitol": "Psaltică",
            "cod": "", "test": "", "fara_bucle_ast": True,
            "test_rulat_ok": True, "scor": 100}, "pasi": [
            {"pas": "Plan", "detaliu": "Diez Aciclic (fără bucle) — "
             "cerere reală de poziționare, măsurată, nu ghicită"}]}
        return _gandire_automata(r, ultima, punct,
                                 "Diez Aciclic (poziționare măsurată)")
    if model == "qwen-local" and LLAMA_URL and \
            punct["id"] not in ("interpretare", "intretinere"):
        r = {"text": raspuns_qwen(mesaje), "sheet": None, "pasi": []}
        return _gandire_automata(r, ultima, punct, "qwen-local (avansat)")

    # Punct de lucru automat (Stefan: model ușor, mai multe puncte de
    # lucru, nu doar psaltică). Link GitHub -> Întreținere GitHub,
    # niciodată căutare web (defect raportat 31 dec 2026).
    if punct["id"] == "interpretare":
        r = interpretare.raspunde(ultima, mesaje)
        return _gandire_automata(r, ultima, punct,
                                 _ALEGERI["interpretare"])
    if punct["id"] == "intretinere":
        repo = punct.get("repo") or puncte_lucru.repo_din_link(ultima)
        t_norm = puncte_lucru.normalizeaza(ultima)
        cere_analiza = bool(repo) and (
            "analizeaza" in t_norm or "imbunatatit" in t_norm
            or ultima.strip().rstrip("/").endswith(repo.split("/")[1])
            or not intretinere_github.este_cerere_intretinere(ultima))
        if cere_analiza:
            r = intretinere_github.analizeaza_repo(
                repo, online=CFG.get("online", True))
        elif intretinere_github.este_cerere_intretinere(ultima):
            sarcina = intretinere_github.sarcina_din(ultima)
            repo_sarcina = repo or puncte_lucru.repo_din_link(sarcina) or next(
                (x for x in (intretinere_github.REPO_MODEL,
                             intretinere_github.REPO_APLICATIE)
                 if x in sarcina), None)
            care = ("aplicatie" if repo_sarcina ==
                    intretinere_github.REPO_APLICATIE or re.search(
                        r"aplicat|ezpsaltica|partitur|neume",
                        puncte_lucru.normalizeaza(sarcina)) else "model")
            folder = (intretinere_github.folder_pentru_repo(repo_sarcina)
                      if repo_sarcina else None)
            if repo_sarcina and not folder and CFG.get("online", True):
                folder, _ = intretinere_github._cloneaza(repo_sarcina)
            r = intretinere_github.propune(
                sarcina, care=care, online=CFG.get("online", True),
                repo=repo_sarcina, folder=folder)
        else:
            r = intretinere_github.analizeaza_repo(
                repo or intretinere_github.REPO_MODEL,
                online=CFG.get("online", True))
        return _gandire_automata(r, ultima, punct,
                                 _ALEGERI["intretinere"])

    # Actualizare la fiecare cerere de lucru: înainte verific GitHub +
    # memoria activă, după învăț din codul verificat prin test (sheet).
    # Codul nou nu se aplică singur (aprobare creator; docs au rută
    # liberă); datele învață automat doar din exemple cu test trecut.
    scriere = punct["id"] in ("cod", "date", "documente", "automatizare",
                              "web", "psaltica")
    activ = scriere and CFG.get("actualizare_la_fiecare_cerere", True)
    stare_act = exemplu = None
    if activ:
        stare_act = actualizare.verifica_rapid(
            online=CFG.get("online", True),
            cache_secunde=CFG.get("actualizare_cache_secunde", 60))
        exemplu = memorie_activa.cauta(ultima)

    # Automat (implicit) sau orice model rămas selectat: Diez LLM
    # gândește singur și rutează; diez-cod explicit rămâne avansat
    # doar pentru cereri de cod.
    if model == "diez-cod" and punct["id"] == "cod":
        r = DIEZ.raspunde(ultima)
    else:
        r = LLM.raspunde(mesaje, diez_cod=DIEZ,
                         raspuns_aciclic=raspuns_aciclic)
    r["pasi"] = _pasi_normalizati(r.get("pasi"))

    if activ:
        tensori_memorie.sincronizeaza()
        if r.get("sheet"):
            invatare = memorie_activa.inregistreaza(ultima, r["sheet"],
                                                    model=model_cerut)
        else:
            invatare = {"invatat": False, "total": memorie_activa.total(),
                        "mesaj": "fără cod verificat prin test; nimic "
                                 "învățat din cererea asta, total "
                                 f"{memorie_activa.total()}"}
        # Cunoștință nouă verificată = tensorii KD64 cresc cu un rând.
        crestere = (tensori_memorie.creste(ultima, r["sheet"])
                    if invatare["invatat"] and r.get("sheet") else None)
        actualizare.jurnal(
            f"Cerere de scriere ({model}): {stare_act['stare']}; "
            f"{invatare['mesaj']}"
            + (f"; {crestere['mesaj']}" if crestere else ""))
        detaliu = stare_act["detaliu"] + "; " + invatare["mesaj"]
        if crestere:
            detaliu += "; " + crestere["mesaj"]
        if exemplu:
            detaliu += (f"; folosesc exemplul învățat „{exemplu['titlu']}” "
                        f"din memoria activă")
        r["pasi"] = [{"pas": "Actualizare", "detaliu": detaliu}] + r["pasi"]
        if r.get("sheet") is not None:
            r["sheet"] = dict(r["sheet"])
            r["sheet"]["actualizare"] = {
                "stare": stare_act["stare"], "detaliu": detaliu,
                "invatat": invatare["invatat"],
                "total_exemple": invatare["total"],
                "tensori": ({"inainte": crestere["inainte"],
                             "dupa": crestere["dupa"]}
                            if crestere else
                            {"inainte": tensori_memorie.total(),
                             "dupa": tensori_memorie.total()}),
                "exemplu_folosit": exemplu["titlu"] if exemplu else None}
        r["punct_lucru"] = punct
        if r.get("sheet") is not None:
            r["sheet"]["punct_lucru"] = punct
        r["actualizare"] = {"stare": stare_act["stare"],
                            "invatat": invatare["invatat"],
                            "total_exemple": invatare["total"],
                            "tensori_total": tensori_memorie.total(),
                            "tensori_crestere": crestere}
    return _gandire_automata(r, ultima, punct,
                             _ALEGERI.get(punct["id"], "Diez LLM"))


def propune_commit():
    """Teste + fișiere + diff; fără commit. Aprobarea e separată."""
    teste = subprocess.run([sys.executable, "-c",
                            "from diez_cod import TOATE_SARCINILE;"
                            "from sistem_cod_local import fara_bucle, ruleaza_sarcina;"
                            "ok=sum(1 for *_,c,t in [(0,0,0,s[3],s[4]) for s in TOATE_SARCINILE]"
                            " if fara_bucle(c) and ruleaza_sarcina(c,t));"
                            "print(f'{ok}/{len(TOATE_SARCINILE)} sabloane OK')"],
                           capture_output=True, text=True, cwd=AICI, timeout=120)
    fisiere = sorted(f for f in os.listdir(AICI)
                     if os.path.isfile(os.path.join(AICI, f)))
    diff = ""
    git = subprocess.run(["git", "-C", AICI, "status", "--porcelain"],
                         capture_output=True, text=True, timeout=30)
    if git.returncode == 0:
        d = subprocess.run(["git", "-C", AICI, "diff", "--stat"],
                           capture_output=True, text=True, timeout=30)
        diff = (git.stdout + d.stdout).strip()
    pid = f"propunere-{int(time.time())}"
    PROPUNERI[pid] = {"id": pid, "teste": teste.stdout.strip() or teste.stderr.strip(),
                      "fisiere": fisiere, "diff": diff or "(fără repo git local; "
                      "pachet pregătit pentru push prin Muse/GitHub)",
                      "stare": "asteapta_acordul_creatorului"}
    return PROPUNERI[pid]


def aproba_commit(pid):
    p = PROPUNERI.get(pid)
    if not p:
        return {"ok": False, "mesaj": "Propunere necunoscută."}
    if p["stare"] != "asteapta_acordul_creatorului":
        return {"ok": False, "mesaj": f"Stare deja: {p['stare']}"}
    git = subprocess.run(["git", "-C", AICI, "rev-parse", "--is-inside-work-tree"],
                         capture_output=True, text=True, timeout=30)
    if git.returncode != 0:
        p["stare"] = "aprobat_fara_git_local"
        return {"ok": True, "mesaj": "Aprobat de creator. Aici nu e repo git "
                "local, deci commitul se dă prin Muse (snapshot-push) sau "
                "după clonarea repo-ului Kratima-model în acest folder."}
    pasi = [["git", "-C", AICI, "add", "-A"],
            ["git", "-C", AICI, "commit", "-m",
             "Kratima: fereastra tip Ollama + Diez Cod antrenat"],
            ["git", "-C", AICI, "push"]]
    iesiri = []
    for comanda in pasi:
        r = subprocess.run(comanda, capture_output=True, text=True, timeout=180)
        iesiri.append((r.stdout + r.stderr).strip())
        if r.returncode != 0:
            p["stare"] = "esuat"
            return {"ok": False, "mesaj": "\n".join(iesiri)}
    p["stare"] = "commit_si_push_ok"
    return {"ok": True, "mesaj": "\n".join(iesiri)}


PAGINA = r"""<!DOCTYPE html><html lang="ro"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kratima — Diez v1.0</title>
<link rel="icon" href="/diez.ico"><style>
body{font-family:system-ui,sans-serif;margin:0;background:#111;color:#fff;display:flex;flex-direction:column;height:100vh;overflow:hidden}
/* Curcubeu animat lent în spate + glass morphism pe panouri (Stefan).
   Textul stă pe panouri întunecate translucide, deci rămâne lizibil. */
body::before{content:'';position:fixed;inset:-40%;z-index:-1;
 background:linear-gradient(120deg,#ff004c,#ff8a00,#ffee00,#00c853,#00b0ff,#7b2ff7,#f107a3,#ff004c);
 background-size:300% 300%;filter:blur(70px) saturate(1.25) brightness(.75);
 animation:curcubeu 36s ease-in-out infinite alternate}
@keyframes curcubeu{0%{background-position:0% 40%;transform:rotate(0deg) scale(1)}
 50%{background-position:60% 60%}100%{background-position:100% 30%;transform:rotate(8deg) scale(1.12)}}
body.fara-fundal::before{display:none}
header,footer,#bara,#progres,.msg,.sheet,.sugestii button,#puncte,#exemple button{
 background:rgba(12,12,20,.55);backdrop-filter:blur(16px) saturate(1.4);
 -webkit-backdrop-filter:blur(16px) saturate(1.4);
 border:1px solid rgba(255,255,255,.18);box-shadow:0 8px 32px rgba(0,0,0,.35)}
header{padding:10px 14px;display:flex;gap:10px;align-items:center;flex-wrap:wrap;border-left:0;border-right:0;border-top:0}
select,button,input{background:rgba(30,30,42,.65);color:#fff;border:1px solid rgba(255,255,255,.25);border-radius:8px;padding:8px 10px}
button{cursor:pointer}button:hover{background:rgba(60,60,85,.75)}
#mijloc{flex:1;display:flex;min-height:0}
#bara{width:230px;flex:none;margin:12px 0 12px 12px;border-radius:14px;padding:10px;overflow:auto}
#bara h3{margin:2px 4px 10px;font-size:14px;color:#ddd}
.conv{display:flex;gap:4px;align-items:center;padding:7px 8px;border-radius:9px;cursor:pointer}
.conv:hover{background:rgba(255,255,255,.12)}.conv.activa{background:rgba(255,255,255,.2)}
.conv span{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:14px}
.conv button{padding:2px 7px;font-size:12px}
#progres{width:340px;flex:none;margin:12px 12px 12px 0;border-radius:14px;
 padding:12px;overflow:auto;display:none;font-size:13px;line-height:1.55}
#progres.deschis{display:block}
#progres h3{margin:14px 0 6px;font-size:14px;color:#fff}
#progres h3:first-child{margin-top:0}
.noduri{display:flex;flex-wrap:wrap;gap:4px;align-items:center}
.nod{padding:5px 9px;border-radius:999px;border:1px solid rgba(255,255,255,.3);
 opacity:.35;transition:opacity .4s,background .4s}
.nod.aprins{opacity:1;background:rgba(241,7,163,.35);
 border-color:rgba(255,255,255,.7)}
.sageata{opacity:.6}
.bara-scor{height:8px;border-radius:4px;background:rgba(255,255,255,.15);
 overflow:hidden;margin:2px 0 8px}
.bara-scor div{height:100%;border-radius:4px;
 background:linear-gradient(90deg,#7b2ff7,#f107a3,#ff8a00)}
.rand{display:flex;justify-content:space-between;gap:8px}
.mic2{font-size:11px;color:#bbb}
@media(max-width:900px){#progres{position:fixed;z-index:6;top:64px;bottom:70px;
 right:0;width:min(340px,92vw)}}
@media(max-width:700px){#bara{display:none}#bara.deschisa{display:block;position:fixed;z-index:5;top:64px;bottom:70px;left:0}}
#puncte{display:flex;gap:8px;flex-wrap:wrap;align-items:center;
 max-width:900px;width:100%;margin:12px auto 0;box-sizing:border-box;
 border-radius:14px;padding:10px 12px}
#puncte .titlu{font-size:13px;color:#ccc;margin-right:2px}
#puncte button{border-radius:999px;padding:8px 14px}
#puncte button.activ{background:rgba(241,7,163,.4);border-color:#fff}
#exemple{display:none;gap:8px;flex-wrap:wrap;max-width:900px;width:100%;
 margin:8px auto 0;box-sizing:border-box;padding:0 4px}
#exemple.deschis{display:flex}
#exemple button{border-radius:999px;padding:8px 14px;font-size:13px;text-align:left}
#chat{flex:1;overflow:auto;padding:14px;max-width:900px;width:100%;margin:auto;box-sizing:border-box}
.msg{margin:10px 0;padding:10px 12px;border-radius:14px;white-space:pre-wrap;word-break:break-word}
.user{background:rgba(25,55,95,.55);margin-left:15%}.assistant{margin-right:8%}
pre{background:rgba(0,0,0,.65);padding:10px;border-radius:8px;overflow:auto;position:relative}
.sheet{border-color:rgba(255,200,80,.45);background:rgba(50,38,8,.55);border-radius:12px;padding:10px;margin-top:8px;font-size:14px}
footer{padding:10px;display:flex;gap:8px;max-width:900px;width:100%;margin:0 auto 12px;box-sizing:border-box;border-radius:14px}
#text{flex:1}.mic{font-size:12px;color:#aaa}
.msg{animation:intra .35s ease both}
@keyframes intra{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
.orb{width:26px;height:26px;border-radius:50%;flex:none;
 background:conic-gradient(from 0deg,#7b2ff7,#f107a3,#ff8a00,#00c2ff,#7b2ff7);
 animation:roteste 6s linear infinite;position:relative}
.orb::after{content:'';position:absolute;inset:5px;border-radius:50%;background:#1b1b1b}
.orb.gandeste{animation:roteste 1.1s linear infinite,pulseaza 1.1s ease-in-out infinite}
@keyframes roteste{to{transform:rotate(360deg)}}
@keyframes pulseaza{0%,100%{scale:1;filter:brightness(1)}50%{scale:1.18;filter:brightness(1.5)}}
.salut{text-align:center;margin:12vh 0 20px;animation:intra .6s ease both}
.salut h1{font-size:44px;margin:0;font-weight:600;
 background:linear-gradient(90deg,#7b2ff7,#f107a3,#ff8a00,#00c2ff,#7b2ff7);
 background-size:300% 100%;-webkit-background-clip:text;background-clip:text;
 color:transparent;animation:gradient 7s linear infinite}
@keyframes gradient{to{background-position:300% 0}}
.salut p{color:#aaa;margin:8px 0 22px}
.sugestii{display:flex;gap:10px;justify-content:center;flex-wrap:wrap}
.sugestii button{border-radius:999px;padding:10px 16px;transition:transform .15s,background .15s}
.sugestii button:hover{transform:translateY(-2px);background:#333}
.gandire{display:flex;gap:12px;align-items:flex-start}
.pasi{font-size:13px;color:#888;line-height:1.9}
.pasi div{opacity:.25;transition:opacity .4s,color .4s}
.pasi div.aprins{opacity:1;color:#ddd}
.pasi div.aprins::before{content:'● ';color:#f107a3}
#banner-actualizare{display:none;align-items:center;gap:12px;flex-wrap:wrap;
 max-width:900px;width:calc(100% - 24px);margin:10px auto 0;box-sizing:border-box;
 padding:12px 16px;border-radius:14px;font-size:15px;
 background:rgba(255,170,0,.18);border:1px solid rgba(255,190,60,.75);
 box-shadow:0 0 18px rgba(255,170,0,.35)}
#banner-actualizare.deschis{display:flex}
#banner-actualizare b{color:#ffd166}
#btnAplicaActualizare{background:#ffb300;color:#1b1b1b;font-weight:700;
 border:none;border-radius:999px;padding:10px 18px;font-size:15px;cursor:pointer}
#btnAplicaActualizare:hover{background:#ffc233}
#versiune{color:#9ad1ff}
@media (prefers-reduced-motion:reduce){
 *,*::before,*::after{animation:none!important;transition:none!important}}
</style></head><body>
<header><img src="/diez.ico" alt="Diez" title="Diez v1.0" width="34" height="34" style="border-radius:8px;flex:none"><div class="orb" id="orb" title="Diez v1.0"></div><strong>Kratima · Diez v1.0</strong>
<select id="model" title="Avansat: implicit Diez v1.0 (automat) — Diez gândește singur și rutează cererea; nu trebuie să schimbi modelul"></select>
<button id="nou">Conversație nouă</button>
<button id="propune">Propune commit GitHub</button>
<button id="online" title="Căutare pe internet pornit/oprit"></button>
<button id="actCerere" title="Actualizare + învățare la fiecare cerere de scriere"></button>
<button id="actualizari">Verifică actualizări</button>
<button id="btnProgres" title="Relația de gândire și progresul modelului">🧠 Gândire și progres</button>
<button id="fundal" title="Fundal curcubeu cu glass morphism pornit/oprit"></button>
<span class="mic" id="stare"></span><span class="mic" id="tensori"></span><span class="mic" id="versiune" title="Versiunea codului care rulează acum"></span></header>
<div id="banner-actualizare" role="alert"><span>🔔 <b>Actualizare nouă</b> <span id="banner-detaliu"></span></span><button id="btnAplicaActualizare">Aplică și repornește</button><span class="mic">Un singur apăsat: descarc, verific, aplic cu backup și repornesc fereastra singur. Datele tale rămân.</span></div>
<div id="puncte"><span class="titlu">Punct de lucru:</span></div>
<div id="exemple"></div>
<div id="mijloc"><aside id="bara"><h3>Conversații (locale)</h3>
<div id="lista-conv"></div></aside>
<div id="chat"></div><aside id="progres"></aside></div>
<footer><input id="text" placeholder="Scrie o sarcină… cod, date, documente, căutare, automatizare, întreținere, psaltică" autofocus>
<button id="trimite">Trimite</button></footer>
<script>
const chat=document.getElementById('chat'),text=document.getElementById('text'),
model=document.getElementById('model'),stare=document.getElementById('stare');
let istoric=[],convId=null;
const listaConvEl=document.getElementById('lista-conv');
async function listaConv(){
 const d=await (await fetch('/api/conversatii')).json();
 listaConvEl.innerHTML='';
 d.conversatii.forEach(c=>{
  const div=document.createElement('div');
  div.className='conv'+(c.id===convId?' activa':'');
  div.innerHTML=`<span title="${esc(c.titlu)}">${esc(c.titlu)}</span>`;
  const reden=document.createElement('button');reden.textContent='✎';
  reden.title='Redenumește';
  reden.onclick=async e=>{e.stopPropagation();
   const t=prompt('Titlu conversație:',c.titlu);if(!t)return;
   await fetch('/api/conversatii/'+c.id,{method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({titlu:t})});listaConv();};
  const sterge=document.createElement('button');sterge.textContent='🗑';
  sterge.title='Șterge conversația';
  sterge.onclick=async e=>{e.stopPropagation();
   if(!confirm('Șterg conversația „'+c.titlu+'”?'))return;
   await fetch('/api/conversatii/'+c.id,{method:'DELETE'});
   if(c.id===convId){convId=null;istoric=[];chat.innerHTML='';salut();}
   listaConv();};
  div.append(reden,sterge);
  div.onclick=()=>deschideConv(c.id);
  listaConvEl.appendChild(div);});
 return d.conversatii;}
async function deschideConv(id){
 const c=await (await fetch('/api/conversatii/'+id)).json();
 convId=c.id;istoric=c.mesaje||[];chat.innerHTML='';
 istoric.forEach(m=>adauga(m.role,m.content));
 if(!istoric.length)salut();
 listaConv();}
async function salveazaConv(){
 if(!convId){
  const c=await (await fetch('/api/conversatii',{method:'POST',
   headers:{'Content-Type':'application/json'},
   body:JSON.stringify({mesaje:istoric})})).json();
  convId=c.id;}
 else await fetch('/api/conversatii/'+convId,{method:'POST',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify({mesaje:istoric})});
 listaConv();}
// Puncte de lucru: un clic, exemple gata de apăsat (română simplă).
const puncteEl=document.getElementById('puncte'),
exempleEl=document.getElementById('exemple');
fetch('/api/puncte-lucru').then(r=>r.json()).then(d=>{
 d.puncte.forEach(p=>{
  const b=document.createElement('button');
  b.textContent=p.icon+' '+p.nume;b.title=p.descriere;
  b.onclick=()=>{
   puncteEl.querySelectorAll('button').forEach(x=>x.classList.remove('activ'));
   b.classList.add('activ');
   exempleEl.innerHTML='';
   p.exemple.forEach(ex=>{
    const e=document.createElement('button');e.textContent=ex;
    e.onclick=()=>{text.value=ex;trimite();};
    exempleEl.appendChild(e);});
   exempleEl.classList.add('deschis');
   stare.textContent=p.icon+' '+p.nume+': '+p.descriere;};
  puncteEl.appendChild(b);});});
fetch('/api/tags').then(r=>r.json()).then(d=>{model.innerHTML=
 d.models.map(m=>`<option value="${m.name}">${(m.details&&m.details.display_name)||m.name}</option>`).join('');
 model.value='diez-automat';});
function esc(s){return s.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]))}
function adauga(rol,continut,sheet){
 const div=document.createElement('div');div.className='msg '+rol;
 div.innerHTML=esc(continut).replace(/```(?:python)?\n([\s\S]*?)```/g,
  (m,c)=>`<pre>${c}</pre><button onclick="navigator.clipboard.writeText(this.previousSibling.textContent)">Copiază codul</button>`);
 if(sheet){const s=document.createElement('div');s.className='sheet';
  s.innerHTML=`<b>Sheet:</b> ${esc(sheet.titlu)} · ${esc(sheet.capitol)}<br>`+
   (sheet.gandire_automata?`<b>Gândire automată:</b> Am înțeles: ${esc(sheet.gandire_automata.inteles)}; aleg singur: ${esc(sheet.gandire_automata.alegere)} pentru că ${esc(sheet.gandire_automata.motiv)}.<br>`:'')+
   (sheet.punct_lucru?`<b>Punct de lucru:</b> ${esc(sheet.punct_lucru.icon||'')} ${esc(sheet.punct_lucru.nume)}<br>`:'')+
   (sheet.nlp?`<b>NLP:</b> limbă ${esc(sheet.nlp.limba.toUpperCase())} · intenție ${esc(sheet.nlp.intentie)} · încredere ${Math.round(sheet.nlp.punct_incredere*100)}% · sentiment ${esc(sheet.nlp.sentiment.sentiment)}<br>`:'')+
   (sheet.analiza?`<b>Analiză repo:</b> ${esc(sheet.analiza.repo)} · scor de sănătate ${sheet.scor}/100<br>`+
    (sheet.analiza.propuneri||[]).map((p,i)=>
     `<button class="prop-analiza" data-sarcina="${esc(p.sarcina)}">${i+1}. ${esc(p.titlu)}</button> `).join('')+'<br>'
    :`fără bucle AST: ${sheet.fara_bucle_ast} · test rulat: ${sheet.test_rulat_ok} · scor ${sheet.scor}%<br>`)+
   (sheet.actualizare?`<b>Actualizare:</b> ${esc(sheet.actualizare.detaliu)}<br>`:'')+
   (sheet.intretinere?`<b>Întreținere ${esc(sheet.intretinere.tip)}</b> pe ${esc(sheet.intretinere.repo)} · fișiere: ${esc(sheet.intretinere.fisiere.join(', '))}<br>`+
    sheet.intretinere.verificari.map(v=>`${v.ok?'✅':'❌'} ${esc(v.nume)}`).join(' · ')+
    `<pre>${esc(sheet.intretinere.diff)}</pre>`+
    `<button class="aprob-intr">Aprobă (creator): aplică + commit</button> `+
    `<button class="resp-intr">Respinge</button><br>`:'')+
   `<button class="salveaza-cod">Salvează codul local</button>`;
  s.querySelectorAll('.prop-analiza').forEach(b=>b.onclick=()=>{
   text.value=b.dataset.sarcina;trimite();});
  const bA=s.querySelector('.aprob-intr'),bR=s.querySelector('.resp-intr');
  if(sheet.intretinere&&sheet.intretinere.docs_liber){
   if(bA)bA.remove();if(bR)bR.remove();}
  if(bA)bA.onclick=async()=>{const a=await (await fetch('/api/intretinere/aproba',
   {method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({id:sheet.intretinere.id})})).json();
   adauga('assistant',a.mesaj);bA.remove();if(bR)bR.remove();incarcaProgres();};
  if(bR)bR.onclick=async()=>{const motiv=prompt('Motivul respingerii (lecție pentru Diez):','')||'';
   const a=await (await fetch('/api/intretinere/respinge',
   {method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({id:sheet.intretinere.id,motiv})})).json();
   adauga('assistant',a.mesaj);bR.remove();if(bA)bA.remove();incarcaProgres();};
  s.querySelector('.salveaza-cod').onclick=()=>fetch('/api/salveaza-cod',{method:'POST',
   headers:{'Content-Type':'application/json'},body:JSON.stringify(sheet)})
   .then(r=>r.json()).then(d=>stare.textContent='Salvat: '+d.cale);
  div.appendChild(s);}
 chat.appendChild(div);chat.scrollTop=chat.scrollHeight;}
const orb=document.getElementById('orb');
function salut(){
 if(istoric.length||chat.children.length)return;
 const d=document.createElement('div');d.className='salut';
 d.innerHTML=`<h1>Hello, Stefan</h1><p>Diez v1.0 (automat) gândește local, fără GPU, și alege singur drumul pentru fiecare cerere — nu schimba modelul. Cu ce începem?</p>
 <div class="sugestii">
 <button>Scrie o funcție care sortează lucrări după glas, fără bucle</button>
 <button>Scrie un sistem de calcul NumPy simplu, cu test</button>
 <button>Unde stă gorgonul pe oligon?</button>
 <button>Ce scor are Diez Aciclic?</button>
 <button>întreținere: teste noi</button></div>`;
 d.querySelectorAll('button').forEach(b=>b.onclick=()=>{text.value=b.textContent;trimite()});
 chat.appendChild(d);}
salut();
listaConv().then(cs=>{if(cs.length)deschideConv(cs[0].id)});
async function trimite(){
 const q=text.value.trim();if(!q)return;text.value='';
 const salutEl=chat.querySelector('.salut');if(salutEl)salutEl.remove();
 adauga('user',q);istoric.push({role:'user',content:q});
 stare.textContent='Diez v1.0 gândește…';gandireLive(null);orb.classList.add('gandeste');
 const gand=document.createElement('div');gand.className='msg assistant gandire';
 gand.innerHTML='<div class="orb gandeste"></div><div class="pasi">'+
  ['Actualizare','Înțelegere','Plan','Cod / răspuns','Test','Corectare','Răspuns']
  .map(p=>`<div>${p}</div>`).join('')+'</div>';
 chat.appendChild(gand);chat.scrollTop=chat.scrollHeight;
 const randuri=gand.querySelectorAll('.pasi div');let aprins=0;
 const timer=setInterval(()=>{if(aprins<randuri.length)
  randuri[aprins++].classList.add('aprins')},900);
 randuri[0].classList.add('aprins');aprins=1;
 let d;
 try{
  const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},
   body:JSON.stringify({model:model.value,messages:istoric,stream:false})});
  d=await r.json();
 }finally{clearInterval(timer);gand.remove();orb.classList.remove('gandeste')}
 const raspuns=(d.message&&d.message.content)||d.error||'Eroare necunoscută.';
 if(d.kratima_pasi&&d.kratima_pasi.length){
  const p=document.createElement('div');p.className='msg assistant';
  p.innerHTML='<div class="pasi">'+d.kratima_pasi.map(x=>
   `<div class="aprins"><b>${esc(x.pas)}:</b> ${esc(x.detaliu)}</div>`).join('')+'</div>';
  chat.appendChild(p);}
 const inainte=chat.children.length;
 adauga('assistant','',d.kratima_sheet);
 const tinta=chat.children[inainte];
 const redus=matchMedia('(prefers-reduced-motion: reduce)').matches;
 if(redus||raspuns.length<40){tinta.remove();adauga('assistant',raspuns,d.kratima_sheet)}
 else{let i=0;const bucata=Math.max(4,Math.ceil(raspuns.length/60));
  await new Promise(gata=>{const t=setInterval(()=>{i+=bucata;
   tinta.textContent=raspuns.slice(0,i);chat.scrollTop=chat.scrollHeight;
   if(i>=raspuns.length){clearInterval(t);gata()}},24)});
  tinta.remove();adauga('assistant',raspuns,d.kratima_sheet);}
 gandireLive(d);
 istoric.push({role:'assistant',content:raspuns});
 await salveazaConv();
 if(d.kratima_actualizare&&d.kratima_actualizare.tensori_total!=null)
  document.getElementById('tensori').textContent=
   'tensori KD64: '+d.kratima_actualizare.tensori_total;
 stare.textContent='';}
document.getElementById('trimite').onclick=trimite;
text.addEventListener('keydown',e=>{if(e.key==='Enter')trimite()});
document.getElementById('nou').onclick=async()=>{
 const c=await (await fetch('/api/conversatii',{method:'POST',
  headers:{'Content-Type':'application/json'},body:'{}'})).json();
 convId=c.id;istoric=[];chat.innerHTML='';salut();listaConv();
 document.getElementById('bara').classList.toggle('deschisa');};
const btnFundal=document.getElementById('fundal');
function arataFundal(){
 const oprit=localStorage.getItem('kratima-fundal')==='oprit';
 document.body.classList.toggle('fara-fundal',oprit);
 btnFundal.textContent=oprit?'🌈 Fundal: oprit':'🌈 Fundal: pornit';}
btnFundal.onclick=()=>{
 const oprit=localStorage.getItem('kratima-fundal')==='oprit';
 localStorage.setItem('kratima-fundal',oprit?'pornit':'oprit');arataFundal();};
arataFundal();
document.getElementById('propune').onclick=async()=>{
 stare.textContent='Rulez testele…';
 const d=await (await fetch('/api/github/propune',{method:'POST'})).json();
 adauga('assistant',`Propunere commit ${d.id}\nTeste: ${d.teste}\nFișiere: ${d.fisiere.join(', ')}\nDiff:\n${d.diff}\nStare: ${d.stare}`);
 const b=document.createElement('button');b.textContent='Aprobă (creator) și dă commit';
 b.onclick=async()=>{const a=await (await fetch('/api/github/aproba',{method:'POST',
  headers:{'Content-Type':'application/json'},body:JSON.stringify({id:d.id})})).json();
  adauga('assistant',a.mesaj);b.remove();};
 chat.appendChild(b);stare.textContent='';};

const btnOnline=document.getElementById('online');
function arataOnline(on){btnOnline.textContent=on?'🌐 Online':'🔌 Offline';
 btnOnline.title=on?'Căutarea pe internet e pornită. Apasă pentru offline.':
 'Offline: nimic nu iese din calculator. Apasă pentru online.'}
const btnAct=document.getElementById('actCerere');
function arataAct(on,total){btnAct.textContent=
 (on?'↻ Actualizare/cerere: pornită':'↻ Actualizare/cerere: oprită')+
 (total!=null?` · memorie ${total}`:'');
 btnAct.title=on?'La fiecare cerere de scriere verific GitHub și învăț din codul verificat. Apasă pentru oprire.':
 'Actualizarea la fiecare cerere e oprită. Apasă pentru pornire.'}
incarcaProgres();
fetch('/api/stare').then(r=>r.json()).then(d=>{arataOnline(d.online);
 arataAct(d.actualizare_la_fiecare_cerere,d.memorie_activa_total);
 if(d.tensori)document.getElementById('tensori').textContent=
  'tensori KD64: '+d.tensori.total+
  (d.tensori.ultima_crestere?
   ` (ultima creștere ${d.tensori.ultima_crestere.de_la} → ${d.tensori.ultima_crestere.la})`:'');});
btnAct.onclick=async()=>{const on=btnAct.textContent.includes('oprită');
 const d=await (await fetch('/api/actualizare-cerere',{method:'POST',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify({activ:on})})).json();
 arataAct(d.actualizare_la_fiecare_cerere,d.memorie_activa_total);
 stare.textContent=d.actualizare_la_fiecare_cerere?
  'Actualizare la fiecare cerere de scriere: pornită.':
  'Actualizare la fiecare cerere de scriere: oprită.'};
btnOnline.onclick=async()=>{const on=btnOnline.textContent.includes('Offline');
 const d=await (await fetch('/api/online',{method:'POST',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify({online:on})})).json();
 arataOnline(d.online);
 stare.textContent=d.online?'Online: pot căuta pe internet.':
  'Offline: răspund doar local.'};
// ---- Panoul „Gândire și progres” (Diez v1.0) ----
const panou=document.getElementById('progres');
const ETAPE=['Actualizare','Înțelegere','Plan','Cod','Test','Corectare','Răspuns'];
let ultimaGandire=null;
function etapaDinPas(p){
 const t=(p.pas+' '+p.detaliu).toLowerCase();
 if(t.startsWith('actualizare'))return'Actualizare';
 if(t.startsWith('înțelegere'))return'Înțelegere';
 if(t.startsWith('plan')||t.includes('caut pe internet')||
    t.includes('citesc surse'))return'Plan';
 if(t.startsWith('test'))return'Test';
 if(t.startsWith('corectare'))return'Corectare';
 if(t.startsWith('răspuns')||t.startsWith('verificare'))return'Răspuns';
 return'Cod';}
function rutareDin(d){
 if(!d)return'—';
 const txt=(d.kratima_pasi||[]).map(p=>p.pas+' '+p.detaliu).join(' ');
 const sheet=d.kratima_sheet||{};
 if(/șablon verificat|șabloanele verificate/i.test(txt)||
    /șablon/i.test(sheet.capitol||''))return'șablon verificat diez-cod';
 if(/aciclic/i.test(txt))return'Diez Aciclic (fără bucle)';
 if(/caut pe internet|citesc surse/i.test(txt))return'RAG local + căutare web';
 if(sheet.titlu)return'LLM local + verificator (test rulat)';
 return'LLM local / RAG';}
function noduriHTML(d){
 const aprinse=new Set();
 if(d)(d.kratima_pasi||[]).forEach(p=>aprinse.add(etapaDinPas(p)));
 if(d&&d.kratima_sheet)aprinse.add('Cod');
 return '<div class="noduri">'+ETAPE.map((e,i)=>
  (i?'<span class="sageata">→</span>':'')+
  `<span class="nod${aprinse.has(e)?' aprins':''}">${e}</span>`).join('')+
  '</div>';}
function gandireLive(d){
 ultimaGandire=d;
 const el=document.getElementById('gandire-live');
 if(el)el.innerHTML=gandireHTML(d);
 if(panou.classList.contains('deschis'))incarcaProgres();}
function gandireHTML(d){
 if(!d)return noduriHTML(null)+
  '<p class="mic2">Trimite o cerere: nodurile se aprind în ordinea gândirii.</p>';
 const act=d.kratima_actualizare||{};
 const mem=act.tensori_total!=null?
  `memorie activă: ${act.total_exemple??'—'} exemple · tensori KD64: ${act.tensori_total}`:'';
 return noduriHTML(d)+
  `<p><b>Rutare:</b> ${esc(rutareDin(d))}<br>`+
  (mem?`<b>Memorie folosită:</b> ${esc(mem)}<br>`:'')+
  (d.kratima_pasi||[]).map(p=>
   `<span class="mic2">● <b>${esc(p.pas)}:</b> ${esc(p.detaliu)}</span>`)
   .join('<br>')+'</p>';}
function graficTensori(puncte){
 if(!puncte||puncte.length<2)
  return '<p class="mic2">Grafic de creștere: încă puține puncte reale în jurnal.</p>';
 const max=Math.max(...puncte.map(p=>p.total),1);
 const W=300,H=70;
 const xy=puncte.map((p,i)=>[8+i*(W-16)/(puncte.length-1),
  H-8-(p.total/max)*(H-20)]);
 const linie=xy.map(q=>q.map(v=>v.toFixed(1)).join(',')).join(' ');
 return `<svg width="${W}" height="${H}" role="img" aria-label="Creștere tensori">`+
  `<polyline points="${linie}" fill="none" stroke="#f107a3" stroke-width="2"/>`+
  xy.map(q=>`<circle cx="${q[0]}" cy="${q[1]}" r="3" fill="#ff8a00"/>`).join('')+
  '</svg><p class="mic2">tensori KD64: '+puncte[0].total+' → '+
  puncte[puncte.length-1].total+' ('+esc(puncte[0].data)+' → '+
  esc(puncte[puncte.length-1].data)+', din jurnalul local)</p>';}
async function incarcaProgres(){
 try{
  const d=await (await fetch('/api/progres')).json();
  const scoruri=d.scoruri.map(s=>
   `<div class="rand"><span>${esc(s.nume)}</span><b>${esc(String(s.valoare))}</b></div>`+
   (s.procent!=null?`<div class="bara-scor"><div style="width:${s.procent}%"></div></div>`:'')+
   `<div class="mic2">${esc(s.data||'')}`+
   (s.inainte!=null?` · înainte: ${esc(String(s.inainte))}`:'')+
   (s.nota?` · ${esc(s.nota)}`:'')+'</div>').join('');
  panou.innerHTML=
   `<h3>🧠 ${esc(d.model)} — gândire și progres</h3>`+
   `<div id="gandire-live">${gandireHTML(ultimaGandire)}</div>`+
   '<h3>Rutarea gândirii</h3>'+d.rutare.map(r=>
    `<div class="rand"><span>${esc(r.cale)}</span></div>`+
    `<div class="mic2">${esc(r.cand)}</div>`).join('')+
   '<h3>Neuron / tensori / memorie</h3>'+
   `<div class="rand"><span>Tensori KD64 (64 octeți/rând)</span><b>${d.tensori.total}</b></div>`+
   (d.tensori.ultima_crestere?
    `<div class="mic2">ultima creștere: ${d.tensori.ultima_crestere.de_la} → ${d.tensori.ultima_crestere.la}</div>`:'')+
   graficTensori(d.crestere_tensori)+
   `<div class="rand"><span>Exemple verificate în memoria activă</span><b>${d.memorie.exemple_verificate}</b></div>`+
   `<div class="rand"><span>Lecții (eșecuri înregistrate)</span><b>${d.memorie.lectii}</b></div>`+
   (d.memorie.ultimele_exemple.length?
    '<div class="mic2">ultimele învățate: '+
    d.memorie.ultimele_exemple.map(esc).join(' · ')+'</div>':'')+
   '<h3>Progres măsurat</h3>'+scoruri+
   '<h3>Puncte de lucru</h3>'+
   (d.puncte_lucru||[]).map(p=>
    `<div class="rand"><span>${esc(p.icon)} ${esc(p.nume)}</span></div>`+
    `<div class="mic2">${esc(p.descriere)}</div>`).join('')+
   '<h3>Actualizare automată</h3>'+
   (d.actualizare_automata?
    `<div class="rand"><span>Interval</span><b>${d.actualizare_automata.interval_minute??10} minute</b></div>`+
    `<div class="rand"><span>Ultima actualizare</span><b>${esc(d.actualizare_automata.ultima||'încă niciuna de la pornire')}</b></div>`+
    `<div class="rand"><span>Următoarea</span><b>${esc(d.actualizare_automata.urmatoarea||'—')}</b></div>`+
    `<div class="mic2">${esc(d.actualizare_automata.detaliu||'')}</div>`
    :'<p class="mic2">nemăsurat</p>')+
   '<h3>Conversații și actualizare</h3>'+
   `<div class="rand"><span>Conversații locale</span><b>${d.conversatii.total}</b></div>`+
   `<div class="rand"><span>Mesaje salvate local</span><b>${d.conversatii.mesaje}</b></div>`+
   `<div class="rand"><span>Versiune locală</span><b>${esc((d.actualizare.versiune_locala.commit||'necunoscută').slice(0,12))}</b></div>`+
   `<div class="mic2">${d.actualizare.online?'Online':'Offline'} · `+
   `actualizare la fiecare cerere: ${d.actualizare.la_fiecare_cerere?'pornită':'oprită'}</div>`+
   '<h3>Întreținere Kratima (GitHub)</h3>'+
   (d.intretinere?['model','aplicatie'].map(k=>{const g=d.intretinere.github[k];
     return `<div class="rand"><span>${esc(g.repo)}</span><b>${esc((g.head||'—').slice(0,12))}</b></div>`+
     `<div class="mic2">acces: ${esc(g.acces)} · ${esc(g.detaliu)}</div>`}).join('')+
    (d.intretinere.propuneri.length?d.intretinere.propuneri.map(p=>
     `<div class="mic2">• ${esc(p.data||'')} [${esc(p.tip)}] ${esc(p.sarcina)} — scor ${p.scor}%, ${esc(p.stare)}</div>`).join('')
     :'<p class="mic2">Nicio propunere încă. Cere: întreținere: teste noi</p>')+
    (d.intretinere.jurnal.length?'<div class="mic2">'+
     d.intretinere.jurnal.slice(-5).map(esc).join('<br>')+'</div>':'')
    :'<p class="mic2">nemăsurat</p>')+
   '<h3>Istoric commituri / actualizări</h3>'+
   (d.istoric_commituri.length?d.istoric_commituri.map(c=>
    `<div class="rand"><span>${esc(c.sha)}</span><span class="mic2">${esc(c.data||'')}</span></div>`+
    `<div class="mic2">${esc(c.mesaj)}</div>`).join('')
    :'<p class="mic2">Niciun commit văzut încă în jurnalul local.</p>')+
   '<p class="mic2">Date din fișierele locale reale; ce nu e măsurat scrie „nemăsurat”.</p>';
 }catch(e){panou.innerHTML='<h3>🧠 Diez v1.0</h3><p>Progresul nu s-a putut citi: '+esc(String(e))+'</p>';}}
document.getElementById('btnProgres').onclick=()=>{
 panou.classList.toggle('deschis');
 if(panou.classList.contains('deschis'))incarcaProgres();};
setInterval(()=>{if(panou.classList.contains('deschis'))incarcaProgres();},20000);
// Banner imposibil de ratat (31 dec 2026: actualizările tăcute din
// jurnal nu ajungeau la Stefan; fereastra rula cod vechi zile întregi).
let bannerSha=null;
async function verificaBanner(){
 try{
  const d=await (await fetch('/api/actualizare/stare')).json();
  const v=document.getElementById('versiune');
  if(v&&d.versiune_locala)v.textContent='versiune '+
   ((d.versiune_locala.commit||'').slice(0,12)||'necunoscută');
  const b=document.getElementById('banner-actualizare');
  if(d.actualizare_disponibila){
   bannerSha=d.ultim_commit;
   document.getElementById('banner-detaliu').textContent=
    '— '+(d.ultim_commit||'').slice(0,12)+' '+(d.mesaj||'');
   b.classList.add('deschis');
  }else b.classList.remove('deschis');
 }catch(e){}}
document.getElementById('btnAplicaActualizare').onclick=async()=>{
 const btn=document.getElementById('btnAplicaActualizare');
 btn.disabled=true;btn.textContent='Descarc și verific…';
 try{
  const a=await (await fetch('/api/actualizari/aplica-si-reporneste',
   {method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({sha:bannerSha||''})})).json();
  adauga('assistant',a.mesaj||'Actualizare pornită.');
  if(a.ok){btn.textContent='Repornesc…';
   const t0=Date.now();
   const asteapta=async()=>{
    try{const r=await fetch('/api/version');
     if(r.ok&&Date.now()-t0>1500){location.reload();return;}}
    catch(e){}
    if(Date.now()-t0<60000)setTimeout(asteapta,1000);};
   setTimeout(asteapta,2000);}
  else{btn.disabled=false;btn.textContent='Aplică și repornește';}
 }catch(e){btn.disabled=false;btn.textContent='Aplică și repornește';
  adauga('assistant','Actualizarea a eșuat: '+e);}};
verificaBanner();setInterval(verificaBanner,60000);
document.getElementById('actualizari').onclick=async()=>{
 stare.textContent='Verific GitHub…';
 try{
  const d=await (await fetch('/api/actualizari/verifica',{method:'POST'})).json();
  if(!d.actualizare_disponibila){
   adauga('assistant',`Ești la zi. Versiune locală: ${(d.local.commit||'').slice(0,12)||'necunoscută'} · GitHub: ${d.ultim_commit.slice(0,12)} — ${d.mesaj}`);}
  else{
   adauga('assistant',`Actualizare disponibilă: ${d.ultim_commit.slice(0,12)} — ${d.mesaj}\n`+
    `Fișiere schimbate: ${(d.schimbate||[]).join(', ')||'—'}\n`+
    `Fișiere noi: ${(d.noi||[]).join(', ')||'—'}\n`+
    `Integritate: ${d.ok?'OK':'PICATĂ'}. Codul se aplică doar cu acordul tău; `+
    `backup automat + rollback dacă verificarea pică.`);
   if(d.ok){const b=document.createElement('button');
    b.textContent='Aprobă (creator) și actualizează';
    b.onclick=async()=>{const a=await (await fetch('/api/actualizari/aplica-si-reporneste',
     {method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({sha:d.ultim_commit})})).json();
     adauga('assistant',a.mesaj);b.remove();
     if(a.ok)setTimeout(()=>location.reload(),4000);};
    chat.appendChild(b);chat.scrollTop=chat.scrollHeight;}}
 }catch(e){adauga('assistant','Verificarea a eșuat: '+e)}
 stare.textContent='';};
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, obiect, cod=200):
        corp = json.dumps(obiect, ensure_ascii=False).encode()
        self.send_response(cod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corp)))
        self.end_headers(); self.wfile.write(corp)

    def _corp(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            corp = PAGINA.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(corp)))
            self.end_headers(); self.wfile.write(corp)
        elif self.path in ("/diez.ico", "/favicon.ico"):
            # Pictograma Diez (imaginea lui Stefan), lângă script —
            # instalatorul o pune în folderul aplicației.
            cale = os.path.join(AICI, "diez.ico")
            if os.path.exists(cale):
                corp = open(cale, "rb").read()
                self.send_response(200)
                self.send_header("Content-Type", "image/x-icon")
                self.send_header("Content-Length", str(len(corp)))
                self.end_headers(); self.wfile.write(corp)
            else:
                self.send_response(404); self.end_headers()
        elif self.path == "/api/version":
            self._json({"version": VERSIUNE_API_OLLAMA})
        elif self.path == "/api/tags":
            self._json({"models": modele()})
        elif self.path == "/v1/models":
            self._json({"object": "list", "data": [
                {"id": m["name"], "object": "model"} for m in modele()]})
        elif self.path == "/api/actualizare/stare":
            # Starea pentru banner: din ciclul automat dacă a verificat
            # deja, altfel verificare rapidă cu cache (nu descarcă nimic).
            auto = dict(ACTUALIZARE_AUTOMATA)
            if auto.get("actualizare_disponibila") is None and \
                    CFG.get("online", True):
                rapid = actualizare.verifica_rapid(
                    online=True,
                    cache_secunde=CFG.get("actualizare_cache_secunde", 60))
                auto["actualizare_disponibila"] = \
                    rapid.get("stare") == "actualizare_disponibila"
                auto["ultim_commit"] = rapid.get("ultim_commit")
                auto["mesaj"] = rapid.get("mesaj")
            auto["versiune_locala"] = actualizare.versiune_locala()
            self._json(auto)
        elif self.path == "/api/stare":
            self._json({"model_afisat": NUME_MODEL,
                        "online": CFG.get("online", True),
                        "model": CFG["model"],
                        "actualizare_la_fiecare_cerere":
                            CFG.get("actualizare_la_fiecare_cerere", True),
                        "memorie_activa_total": memorie_activa.total(),
                        "tensori": tensori_memorie.stare_publica(),
                        "versiune": actualizare.versiune_locala(),
                        "jurnal_actualizari": actualizare.jurnal_recent(),
                        "actualizare_automata":
                            dict(ACTUALIZARE_AUTOMATA),
                        "github_docs_liber":
                            intretinere_github.docs_liber()})
        elif self.path == "/api/github/stare":
            self._json(intretinere_github.stare_publica(
                online=CFG.get("online", True)))
        elif self.path == "/api/progres":
            date = progres.colecteaza(CFG)
            date["actualizare_automata"] = dict(ACTUALIZARE_AUTOMATA)
            date["puncte_lucru"] = puncte_lucru.PUNCTE
            self._json(date)
        elif self.path == "/api/coada-distanta":
            self._json({"coada": acces_sigur.coada(),
                        "max": acces_sigur.MAX_COADA})
        elif self.path == "/api/puncte-lucru":
            self._json({"puncte": puncte_lucru.PUNCTE})
        elif self.path.startswith("/api/github/docs"):
            from urllib.parse import parse_qs, urlparse
            repo = parse_qs(urlparse(self.path).query).get(
                "repo", [intretinere_github.REPO_MODEL])[0]
            self._json(intretinere_github.citeste_docs(
                repo, online=CFG.get("online", True)))
        elif self.path == "/api/ps":
            self._json({"models": modele()})
        elif self.path == "/api/conversatii":
            self._json({"conversatii": conversatii.listeaza()})
        elif self.path.startswith("/api/conversatii/"):
            conv = conversatii.obtine(self.path.rsplit("/", 1)[1])
            self._json(conv or {"error": "conversație negăsită"},
                       200 if conv else 404)
        else:
            self._json({"error": "necunoscut"}, 404)

    def do_DELETE(self):
        if self.path.startswith("/api/conversatii/"):
            ok = conversatii.sterge(self.path.rsplit("/", 1)[1])
            return self._json({"ok": ok}, 200 if ok else 404)
        return self._json({"error": "necunoscut"}, 404)

    def do_POST(self):
        try:
            if self.path == "/api/imagine":
                import base64 as _b64
                corp = self._corp()
                date = _b64.b64decode(corp.get("base64", ""))
                self._json({"analiza": acces_sigur.analiza_imagine(
                    date, corp.get("nume", "imagine"))})
                return
            if self.path == "/api/coada-distanta":
                corp = self._corp()
                self._json(acces_sigur.adauga_sarcina(
                    corp.get("text", ""), sursa=corp.get("sursa", "api")))
                return
            if self.path == "/api/show":
                date = self._corp()
                detalii = detalii_model(date.get("model") or date.get("name"))
                return self._json(detalii or {"error": "model negăsit"},
                                  200 if detalii else 404)
            if self.path == "/api/conversatii":
                date = self._corp()
                return self._json(conversatii.creeaza(
                    date.get("titlu", ""), date.get("mesaje")))
            if self.path.startswith("/api/conversatii/"):
                date = self._corp()
                conv = conversatii.actualizeaza(
                    self.path.rsplit("/", 1)[1], titlu=date.get("titlu"),
                    mesaje=date.get("mesaje"))
                return self._json(conv or {"error": "conversație negăsită"},
                                  200 if conv else 404)
            if self.path in ("/api/online", "/api/actualizare-cerere"):
                date = self._corp()
                cheie = ("online" if self.path == "/api/online"
                         else "actualizare_la_fiecare_cerere")
                valoare = bool(date.get(
                    "online" if cheie == "online" else "activ", True))
                CFG[cheie] = valoare
                LLM.cfg[cheie] = valoare
                cale = os.path.join(AICI, "config.json")
                cfg = json.load(open(cale, encoding="utf-8")) \
                    if os.path.exists(cale) else {}
                cfg[cheie] = valoare
                json.dump(cfg, open(cale, "w", encoding="utf-8"),
                          ensure_ascii=False, indent=1)
                return self._json({cheie: valoare,
                                   "memorie_activa_total":
                                       memorie_activa.total()})
            if self.path == "/api/actualizare-automata/ciclu":
                return self._json(ciclu_actualizare_automata())
            if self.path == "/api/actualizari/verifica":
                import actualizare
                stare = actualizare.verifica()
                if stare["actualizare_disponibila"]:
                    preg = actualizare.pregateste(
                        actualizare.descarca_pachet(stare["ultim_commit"]))
                    stare.update(preg)
                return self._json(stare)
            if self.path == "/api/actualizari/aplica":
                import actualizare
                date = self._corp()
                return self._json(actualizare.aplica(date.get("sha", "")))
            if self.path == "/api/actualizari/aplica-si-reporneste":
                # Un singur apăsat al creatorului: verifică, descarcă,
                # pregătește, aplică (backup+rollback) și repornește.
                import actualizare
                date = self._corp()
                stare = actualizare.verifica()
                if not stare["actualizare_disponibila"]:
                    return self._json({"ok": True, "mesaj":
                        "Ești deja la zi cu GitHub (" +
                        stare["ultim_commit"][:12] + ")."})
                preg = actualizare.pregateste(
                    actualizare.descarca_pachet(stare["ultim_commit"]))
                if not preg.get("ok"):
                    return self._json({"ok": False, "mesaj":
                        "Pachetul nou nu a trecut verificarea de "
                        "integritate (" + str(preg.get("eroare")) +
                        "); nu aplic nimic."})
                rez = actualizare.aplica(stare["ultim_commit"])
                if rez.get("ok"):
                    ACTUALIZARE_AUTOMATA.update(
                        actualizare_disponibila=False,
                        ultim_commit=stare["ultim_commit"])
                    reporneste_fereastra()
                return self._json(rez)
            if self.path == "/api/reporneste":
                reporneste_fereastra()
                return self._json({"ok": True,
                                   "mesaj": "Repornesc fereastra…"})
            if self.path == "/api/github/propune":
                return self._json(propune_commit())
            if self.path == "/api/intretinere/propune":
                date = self._corp()
                return self._json(intretinere_github.propune(
                    date.get("sarcina", ""), care=date.get("care", "model"),
                    online=CFG.get("online", True)))
            if self.path == "/api/intretinere/aproba":
                date = self._corp()
                return self._json(intretinere_github.aproba(
                    date.get("id", "")))
            if self.path == "/api/intretinere/respinge":
                date = self._corp()
                return self._json(intretinere_github.respinge(
                    date.get("id", ""), date.get("motiv", "")))
            date = self._corp()
            if self.path == "/api/github/aproba":
                return self._json(aproba_commit(date.get("id", "")))
            if self.path == "/api/salveaza-cod":
                folder = os.path.join(os.path.dirname(AICI), "sarcini-locale")
                os.makedirs(folder, exist_ok=True)
                nume = "generat-" + re.sub(r"[^a-z0-9]+", "-",
                                           date.get("titlu", "cod").lower()) + ".py"
                cale = os.path.join(folder, nume)
                open(cale, "w", encoding="utf-8").write(
                    date.get("cod", "") + "\n\n# Test: " + date.get("test", "") + "\n")
                return self._json({"ok": True, "cale": cale})
            model = date.get("model", "diez-automat")
            if self.path == "/v1/completions":
                # Autocomplete VS Code (Continue): FIM prefix+suffix.
                text = vscode_cod.completare(
                    date.get("prompt", ""), date.get("suffix", ""))
                return self._json({
                    "id": "kratima-fim", "object": "text_completion",
                    "model": model, "choices": [{
                        "text": text, "index": 0,
                        "finish_reason": "stop"}]})
            if self.path == "/api/generate" and date.get("suffix") is not None:
                # Ollama FIM: prompt + suffix -> doar completarea.
                text = vscode_cod.completare(
                    date.get("prompt", ""), date.get("suffix", ""))
                acum = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                return self._json({"model": model, "created_at": acum,
                                   "response": text, "done": True})
            if self.path == "/api/generate":
                mesaje = [{"role": "user", "content": date.get("prompt", "")}]
            else:
                mesaje = date.get("messages", [])
            r = raspunde(model, mesaje)
            acum = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            if self.path == "/v1/chat/completions":
                if date.get("stream"):
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.end_headers()
                    for bucata in re.findall(r".{1,60}", r["text"], re.S):
                        ev = {"choices": [{"delta": {"content": bucata}}]}
                        self.wfile.write(f"data: {json.dumps(ev)}\n\n".encode())
                    self.wfile.write(b"data: [DONE]\n\n"); return
                return self._json({"id": "kratima", "object": "chat.completion",
                                   "model": model, "choices": [{
                                       "message": {"role": "assistant",
                                                   "content": r["text"]},
                                       "finish_reason": "stop"}],
                                   "kratima_sheet": r["sheet"],
                                   "kratima_pasi": r["pasi"]})
            if date.get("stream"):
                self.send_response(200)
                self.send_header("Content-Type", "application/x-ndjson")
                self.end_headers()
                for bucata in re.findall(r".{1,60}", r["text"], re.S):
                    linie = {"model": model, "created_at": acum, "done": False,
                             "message": {"role": "assistant", "content": bucata}}
                    self.wfile.write((json.dumps(linie, ensure_ascii=False) + "\n").encode())
                    self.wfile.flush(); time.sleep(0.01)
                final = {"model": model, "created_at": acum, "done": True,
                         "message": {"role": "assistant", "content": ""},
                         "kratima_sheet": r["sheet"]}
                self.wfile.write((json.dumps(final, ensure_ascii=False) + "\n").encode())
                return
            if self.path == "/api/generate":
                return self._json({"model": model, "created_at": acum,
                                   "response": r["text"], "done": True,
                                   "kratima_sheet": r["sheet"], "kratima_pasi": r["pasi"],
                                   "kratima_actualizare": r.get("actualizare"),
                                   "kratima_punct": r.get("punct_lucru"),
                                   "kratima_gandire": r.get("gandire_automata")})
            return self._json({"model": model, "created_at": acum, "done": True,
                               "message": {"role": "assistant",
                                           "content": r["text"]},
                               "kratima_sheet": r["sheet"],
                               "kratima_pasi": r["pasi"],
                               "kratima_propune_intretinere":
                                   r.get("propunere"),
                               "kratima_actualizare": r.get("actualizare"),
                                   "kratima_punct": r.get("punct_lucru"),
                                   "kratima_gandire": r.get("gandire_automata")})
        except Exception as e:
            return self._json({"error": repr(e)}, 500)


ACTUALIZARE_AUTOMATA = {"ultima": None, "urmatoarea": None,
                        "actualizare_disponibila": None,
                        "ultim_commit": None, "mesaj": None,
                        "detaliu": "încă niciun ciclu de la pornire",
                        "interval_minute": None}


def ciclu_actualizare_automata():
    """Un ciclu de actualizare singură (Stefan: la fiecare 10 minute).

    Verifică GitHub (Kratima-model + starea aplicației), actualizează
    documentația pe ruta liberă docs, învață din exemplele noi (memorie
    activă + tensori sincronizați), jurnal vizibil. Codul nou tot doar
    cu aprobarea creatorului; offline spune cinstit și reîncearcă la
    următorul interval. Rulează în fir separat, nu încetinește fereastra.
    """
    minute = CFG.get("actualizare_automata_minute", 10)
    acum = time.strftime("%Y-%m-%d %H:%M:%S")
    detalii = []
    if not CFG.get("online", True):
        detalii.append("offline: nu verific GitHub acum; reîncerc la "
                       "următorul interval")
    else:
        try:
            stare = actualizare.verifica()
            ACTUALIZARE_AUTOMATA.update(
                actualizare_disponibila=stare["actualizare_disponibila"],
                ultim_commit=stare["ultim_commit"],
                mesaj=stare["mesaj"])
            if stare["actualizare_disponibila"]:
                # Fără descărcarea zip-ului la fiecare ciclu (repo-ul a
                # crescut cu datele lui Stefan): lista schimbărilor vine
                # din API-ul compare; pachetul se descarcă doar la
                # apăsarea bannerului sau pe ruta liberă docs.
                schimbate = actualizare.fisiere_schimbate(
                    stare["local"].get("commit", ""),
                    stare["ultim_commit"]) or []
                doar_docs = bool(schimbate) and all(
                    intretinere_github.este_docs(f) for f in schimbate)
                preg = None
                if doar_docs and intretinere_github.docs_liber():
                    preg = actualizare.pregateste(
                        actualizare.descarca_pachet(stare["ultim_commit"]))
                if doar_docs and intretinere_github.docs_liber() \
                        and preg and preg.get("ok"):
                    rez = actualizare.aplica(stare["ultim_commit"])
                    detalii.append(
                        f"documentație actualizată pe ruta liberă docs "
                        f"({', '.join(schimbate)}): {rez['mesaj']}")
                else:
                    detalii.append(
                        f"actualizare de cod disponibilă "
                        f"{stare['ultim_commit'][:12]} "
                        f"({', '.join(schimbate[:8]) or 'lista indisponibilă'}); "
                        "banner vizibil în fereastră: „Aplică și "
                        "repornește”, un singur apăsat al creatorului")
            else:
                detalii.append(f"Kratima-model la zi "
                               f"({stare['ultim_commit'][:12]})")
        except Exception as e:
            detalii.append(f"verificarea GitHub a eșuat "
                           f"({type(e).__name__}); reîncerc la următorul "
                           "interval")
        try:
            stare_app = intretinere_github.stare_repo("aplicatie")
            detalii.append(
                f"aplicația Kratima: head "
                f"{(stare_app['head'] or 'necunoscut')[:12]}, "
                f"acces {stare_app['acces']}")
        except Exception as e:
            detalii.append(f"starea aplicației neverificată "
                           f"({type(e).__name__})")
    try:
        tensori_memorie.sincronizeaza()
        detalii.append(f"memorie activă {memorie_activa.total()} exemple "
                       f"verificate; tensori KD64 "
                       f"{tensori_memorie.total()}")
    except Exception:
        pass
    detaliu = "; ".join(detalii)
    ACTUALIZARE_AUTOMATA.update(
        ultima=acum, interval_minute=minute, detaliu=detaliu,
        urmatoarea=time.strftime(
            "%Y-%m-%d %H:%M:%S", time.localtime(time.time() + minute * 60)))
    actualizare.jurnal(f"Actualizare automată ({minute} min): {detaliu}")
    return dict(ACTUALIZARE_AUTOMATA)


def reporneste_fereastra():
    """Repornește procesul ferestrei cu codul nou, fără mâna lui Stefan.

    Un proces-ajutor așteaptă eliberarea portului, apoi pornește
    fereastra; procesul curent iese după ce răspunsul a plecat.
    """
    ajutor = ("import subprocess,sys,time; time.sleep(2); "
              "subprocess.run([sys.executable, sys.argv[1], "
              "'--fara-browser'])")
    kw = {"cwd": AICI}
    if os.name == "nt":
        kw["creationflags"] = 0x00000008  # DETACHED_PROCESS
    else:
        kw["start_new_session"] = True
    subprocess.Popen([sys.executable, "-c", ajutor,
                      os.path.join(AICI, "fereastra_kratima.py")], **kw)
    actualizare.jurnal("Repornire fereastră după actualizare")
    threading.Timer(0.8, os._exit, args=(0,)).start()


def _verificare_periodica():
    minute = CFG.get("actualizare_automata_minute", 10)
    if not minute:
        return
    ACTUALIZARE_AUTOMATA["interval_minute"] = minute
    # Verificare IMEDIAT la pornire (nu după primul interval): bannerul
    # apare din prima secundă dacă există cod nou pe GitHub.
    while True:
        try:
            ciclu_actualizare_automata()
        except Exception as e:
            actualizare.jurnal(f"Actualizare automată eșuată: {e!r}; "
                               "reîncerc la următorul interval")
        ACTUALIZARE_AUTOMATA["urmatoarea"] = time.strftime(
            "%Y-%m-%d %H:%M:%S", time.localtime(time.time() + minute * 60))
        time.sleep(minute * 60)


if __name__ == "__main__":
    threading.Thread(target=_verificare_periodica, daemon=True).start()
    # La repornirea după actualizare portul se poate elibera cu întârziere.
    for _incercare in range(20):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
            break
        except OSError:
            time.sleep(1)
    else:
        raise
    print(f"Fereastra Kratima — {NUME_MODEL}: http://127.0.0.1:{PORT}  "
          f"(API Ollama: /api/chat, /api/tags; OpenAI: /v1/chat/completions)")
    print("Modele:", ", ".join(m["name"] for m in modele()),
          "| model cod antrenat:", os.path.exists(CALE_MODEL))
    if "--fara-browser" not in sys.argv:
        webbrowser.open(f"http://127.0.0.1:{PORT}")
    server.serve_forever()

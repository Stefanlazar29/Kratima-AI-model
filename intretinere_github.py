#!/usr/bin/env python3
"""Întreținere Kratima prin GitHub — Diez v1.0 propune, creatorul aprobă.

Stefan cere în fereastră:  întreținere: <sarcină>
Diez citește codul relevant din repo-ul local, propune un patch cu diff
vizibil în sheet, rulează teste/verificări și arată scorul. Aplicarea,
commitul și push-ul se fac DOAR după aprobarea creatorului; respins =
lecție în memoria activă. Niciodată producție netestată, niciodată
secrete / PDF-uri de cărți / date personale în commit.

Repo-uri:
- public  Stefanlazar29/Kratima-model        (modelul Diez; folderul acesta)
- privat  Stefanlazar29/Theoskepasti.ezpsaltica (aplicația Kratima)

Conectarea nu cere token în chat sau în fișiere: se folosește git-ul
local al lui Stefan (credential manager) dacă folderul e clonă, sau API-ul
public pentru repo-ul public. Pentru repo-ul privat fără clonă locală,
Diez spune cinstit ce lipsește: clonare locală cu git-ul lui sau
selectarea repo-ului în GitHub App (pentru Muse) — nu inventează acces.

Tipuri de întreținere pregătite: reparare defect raportat, actualizare
dependențe/config, curățare cod, teste noi, documentație/GHID,
verificare scoruri antrenare. Patch-urile sunt mici și verificabile;
ce nu poate fi generat și testat sigur se spune cinstit, cu fișierele
relevante citite, fără patch inventat.
Doar librărie standard Python.
"""
import difflib, hashlib, json, os, re, shutil, subprocess, sys, tempfile
import time, unicodedata, urllib.error, urllib.request

AICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AICI)
import memorie_activa  # noqa: E402

REPO_MODEL = "Stefanlazar29/Kratima-model"
REPO_APLICATIE = "Stefanlazar29/Theoskepasti.ezpsaltica"
JURNAL = os.path.join(AICI, "loguri", "intretinere.log")

# Niciodată în patch/commit: secrete, cărți, date, binare, model.
INTERZISE = (".env", ".pem", ".key", "id_rsa", "credentials", "secret",
             ".pdf", ".gguf", ".npz", ".npy", ".zip", ".part")
FOLDERE_INTERZISE = ("motor/", "date-locale/", "loguri/", "backup/",
                     "node_modules/", ".git/", "__pycache__/")
TIPAR_SECRET = re.compile(
    r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|"
    r"(?i:api[_-]?key|token|password|parola)\s*[:=]\s*['\"][^'\"]{8,}['\"])")


def jurnal(mesaj):
    os.makedirs(os.path.dirname(JURNAL), exist_ok=True)
    linie = time.strftime("%Y-%m-%d %H:%M:%S ") + mesaj
    with open(JURNAL, "a", encoding="utf-8") as f:
        f.write(linie + "\n")
    return linie


def jurnal_recent(n=12):
    if not os.path.exists(JURNAL):
        return []
    return open(JURNAL, encoding="utf-8").read().splitlines()[-n:]


def _folder_prop():
    return os.path.join(memorie_activa.folder(), "intretinere")


def _norm(text):
    s = unicodedata.normalize("NFKD", (text or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def este_cerere_intretinere(text):
    return _norm(text).strip().startswith(("intretinere:", "intretinere -"))


def sarcina_din(text):
    return re.sub(r"^\s*întreținere\s*[:\-]\s*|^\s*intretinere\s*[:\-]\s*",
                  "", text or "", flags=re.I).strip()


def _config():
    cale = os.path.join(AICI, "config.json")
    try:
        return json.load(open(cale, encoding="utf-8"))
    except Exception:
        return {}


def folder_repo(care):
    """Folderul local al repo-ului, dacă există (clonă git sau AICI)."""
    cfg = _config()
    if care == "model":
        cale = os.environ.get("KRATIMA_REPO_MODEL") or \
            cfg.get("repo_model_local") or AICI
    else:
        cale = os.environ.get("KRATIMA_REPO_APLICATIE") or \
            cfg.get("repo_aplicatie_local") or ""
    return cale if cale and os.path.isdir(cale) else None


def _git(folder, *args, timeout=30):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    try:
        r = subprocess.run(["git", "-C", folder, *args], capture_output=True,
                           text=True, timeout=timeout, env=env)
        return r.returncode, (r.stdout + r.stderr).strip()
    except Exception as e:
        return 1, repr(e)


def _api_public(repo, cale, timeout=8):
    cerere = urllib.request.Request(
        f"https://api.github.com/repos/{repo}{cale}",
        headers={"User-Agent": "Kratima-Diez/1.0",
                 "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(cerere, timeout=timeout) as r:
        return json.load(r)


def stare_repo(care, online=True):
    """Starea unui repo: head, ultimele commituri, acces — cinstit."""
    repo = REPO_MODEL if care == "model" else REPO_APLICATIE
    folder = folder_repo(care)
    stare = {"repo": repo, "privat": care == "aplicatie",
             "folder_local": folder, "head": None, "commituri": [],
             "acces": "necunoscut", "detaliu": ""}
    if folder:
        cod, out = _git(folder, "rev-parse", "--is-inside-work-tree")
        if cod == 0:
            _, head = _git(folder, "rev-parse", "HEAD")
            _, log = _git(folder, "log", "-3", "--format=%h %s")
            _, murdar = _git(folder, "status", "--porcelain")
            stare.update(head=head[:40], acces="git local",
                         commituri=log.splitlines(),
                         modificari_locale=len(murdar.splitlines())
                         if murdar else 0,
                         detaliu="clonă git locală; push-ul folosește "
                                 "credentialele git ale lui Stefan")
            return stare
        stare["detaliu"] = ("folder local prezent, dar nu e clonă git; "
                            "patch-ul se pregătește aici, commitul se dă "
                            "prin Muse (snapshot-push) după aprobare")
        stare["acces"] = "folder local fără git"
    if not online:
        stare["detaliu"] = (stare["detaliu"] + " Offline: nu verific "
                            "GitHub acum.").strip()
        return stare
    try:
        commituri = _api_public(repo, "/commits?per_page=3")
        stare["head"] = commituri[0]["sha"] if commituri else None
        stare["commituri"] = [
            c["sha"][:7] + " " + c["commit"]["message"].splitlines()[0]
            for c in commituri]
        if stare["acces"] == "necunoscut":
            stare["acces"] = "API GitHub (citire)"
            stare["detaliu"] = ("citit prin API GitHub fără cheie; "
                                "scrierea cere clonă git locală cu "
                                "credentialele lui Stefan sau commit "
                                "prin Muse după aprobare")
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 404):
            stare["acces"] = "fără acces din fereastră"
            stare["detaliu"] = (
                "repo privat: din fereastră nu îl pot citi fără acces. "
                "Ca să-l întrețin direct: clonează-l local cu git-ul tău "
                "și pune calea în config.json la „repo_aplicatie_local” "
                "(fără token în chat/fișiere — git folosește credential "
                "managerul tău); pentru Muse, repo-ul trebuie selectat "
                "în GitHub App.")
        else:
            stare["detaliu"] = f"GitHub a răspuns {e.code}"
    except Exception as e:
        stare["detaliu"] = (stare["detaliu"] +
                            f" Offline/eroare rețea ({type(e).__name__})."
                            ).strip()
    return stare


def stare_github(online=True):
    return {"model": stare_repo("model", online),
            "aplicatie": stare_repo("aplicatie", online)}


# ---------------------------------------------------------------- patch-uri
def _sigur(relativ, continut):
    jos = relativ.lower().replace("\\", "/")
    if jos.startswith(FOLDERE_INTERZISE) or "/__pycache__/" in jos:
        return False, f"{relativ}: folder interzis în commit"
    if any(x in jos for x in INTERZISE):
        return False, f"{relativ}: tip de fișier interzis (secret/carte/date)"
    if TIPAR_SECRET.search(continut or ""):
        return False, f"{relativ}: pare să conțină un secret — refuz"
    return True, ""


def _citeste(folder, relativ):
    cale = os.path.join(folder, relativ)
    if os.path.exists(cale):
        return open(cale, encoding="utf-8", errors="replace").read()
    return None


def _diff(relativ, vechi, nou):
    return "".join(difflib.unified_diff(
        (vechi or "").splitlines(keepends=True),
        (nou or "").splitlines(keepends=True),
        fromfile="a/" + relativ, tofile="b/" + relativ))


def _fisiere_relevante(folder, sarcina, limita=6):
    cuvinte = set(re.findall(r"[a-z_]{4,}", _norm(sarcina)))
    punctate = []
    for radacina, foldere, fisiere in os.walk(folder):
        foldere[:] = [f for f in foldere
                      if f not in ("__pycache__", "motor", "loguri",
                                   "node_modules", ".git", "backup")]
        for nume in fisiere:
            if not nume.endswith((".py", ".md", ".json", ".ts", ".tsx",
                                  ".js", ".txt")):
                continue
            relativ = os.path.relpath(os.path.join(radacina, nume), folder)
            scor = sum(1 for c in cuvinte if c in _norm(relativ))
            if scor:
                punctate.append((scor, relativ))
    return [r for _, r in sorted(punctate, reverse=True)[:limita]]


def tip_sarcina(sarcina):
    s = _norm(sarcina)
    if re.search(r"test", s):
        return "teste"
    if re.search(r"document|ghid|readme", s):
        return "documentatie"
    if re.search(r"curat|cleanup|refactor", s):
        return "curatare"
    if re.search(r"config|dependent|actualiz.*pachet|versiun", s):
        return "config"
    if re.search(r"scor|antren", s):
        return "scoruri"
    if re.search(r"defect|eroare|bug|repar|pica|stricat", s):
        return "defect"
    return "general"


TESTE_INTRETINERE = '''#!/usr/bin/env python3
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
'''


def _genereaza(folder, sarcina, tip):
    """Patch mic și verificabil, sau (None, motiv cinstit)."""
    if tip == "teste":
        vechi = _citeste(folder, "teste_intretinere.py")
        if vechi == TESTE_INTRETINERE:
            return None, "testele de întreținere există deja, la zi"
        return {"teste_intretinere.py": TESTE_INTRETINERE}, ""
    if tip == "curatare":
        vechi = _citeste(folder, ".gitignore") or ""
        linii = [l for l in vechi.splitlines() if l.strip()]
        for regula in ("__pycache__/", "*.pyc", "motor/", "loguri/",
                       "backup/", "../date-locale/", ".env"):
            if regula not in linii:
                linii.append(regula)
        nou = "\n".join(linii) + "\n"
        if nou == vechi:
            return None, ".gitignore acoperă deja cache/date/secrete"
        return {".gitignore": nou}, ""
    if tip == "config":
        vechi = _citeste(folder, "config.json")
        cfg = json.loads(vechi) if vechi else {}
        implicit = {"actualizare_la_fiecare_cerere": True,
                    "actualizare_cache_secunde": 60,
                    "verifica_actualizari_ore": 24,
                    "repo_model_local": "", "repo_aplicatie_local": ""}
        adaugate = {k: v for k, v in implicit.items() if k not in cfg}
        if not adaugate:
            return None, "config.json are deja toate cheile de întreținere"
        cfg.update(adaugate)
        return {"config.json": json.dumps(cfg, ensure_ascii=False,
                                           indent=1) + "\n"}, ""
    if tip == "documentatie":
        vechi = _citeste(folder, "GHID.md") or ""
        if "## Întreținere prin GitHub" in vechi:
            return None, "GHID.md are deja secțiunea de întreținere"
        sectiune = (
            "\n## Întreținere prin GitHub (Diez v1.0)\n\n"
            "Cere în fereastră: `întreținere: <sarcină>` (ex.: "
            "`întreținere: teste noi`, `întreținere: curățare cod`, "
            "`întreținere: verificare scoruri`). Diez citește codul "
            "relevant, propune patch cu diff în sheet, rulează testele "
            "și arată scorul; aplicarea + commitul + push-ul se fac doar "
            "după „Aprobă (creator)”. Respins = lecție în memoria "
            "activă. Niciodată secrete, PDF-uri sau date personale în "
            "commit.\n")
        return {"GHID.md": vechi.rstrip() + "\n" + sectiune}, ""
    if tip == "scoruri":
        scoruri = {}
        for nume in ("rezultate.json", "rezultate-cod.json",
                     "rezultate-llm.json", "rezultate-scripturi.json"):
            continut = _citeste(folder, nume)
            if continut:
                try:
                    json.loads(continut)
                    scoruri[nume] = "JSON valid"
                except Exception as e:
                    scoruri[nume] = f"INVALID: {e}"
        raport = {"data": time.strftime("%Y-%m-%d %H:%M"),
                  "verificat_de": "Diez v1.0 (întreținere)",
                  "fisiere_scoruri": scoruri}
        return {"rezultate-intretinere.json":
                json.dumps(raport, ensure_ascii=False, indent=1) + "\n"}, ""
    if tip == "defect":
        gasite = []
        for relativ in _fisiere_relevante(folder, sarcina, limita=20):
            continut = _citeste(folder, relativ) or ""
            for i, linie in enumerate(continut.splitlines(), 1):
                if re.search(r"TODO|FIXME|XXX", linie):
                    gasite.append(f"{relativ}:{i}: {linie.strip()[:100]}")
        if gasite:
            return None, ("am găsit marcaje de defect, dar repararea lor "
                          "cere judecată pe cod, nu patch automat orb:\n"
                          + "\n".join(gasite[:10])
                          + "\nSpune-mi care, și-l propun cu diff + test.")
        return None, ("nu am găsit un defect reparabil automat în "
                      "fișierele relevante; descrie eroarea exact "
                      "(mesajul + unde apare) și propun patch cu test.")
    return None, ("sarcina nu e dintr-un tip pregătit (defect / config / "
                  "curățare / teste / documentație / scoruri); nu inventez "
                  "patch netestat. Reformulează ca unul dintre tipuri.")


def _ruleaza_teste(folder, fisiere_noi):
    """Aplică patch-ul într-o copie temporară și rulează verificările."""
    verificari = []
    with tempfile.TemporaryDirectory(prefix="kratima-intretinere-") as tmp:
        for nume in os.listdir(folder):
            cale = os.path.join(folder, nume)
            if os.path.isfile(cale) and nume.endswith(
                    (".py", ".json", ".md", ".txt")):
                shutil.copy2(cale, tmp)
        for relativ, continut in fisiere_noi.items():
            tinta = os.path.join(tmp, relativ)
            os.makedirs(os.path.dirname(tinta) or tmp, exist_ok=True)
            open(tinta, "w", encoding="utf-8").write(continut)
        # 1) codul Python schimbat compilează
        ok, detaliu = True, []
        for relativ in fisiere_noi:
            if relativ.endswith(".py"):
                r = subprocess.run(
                    [sys.executable, "-m", "py_compile",
                     os.path.join(tmp, relativ)],
                    capture_output=True, text=True, timeout=60)
                if r.returncode != 0:
                    ok = False
                    detaliu.append(relativ + ": " +
                                   r.stderr.strip()[-200:])
        verificari.append({"nume": "cod Python compilează", "ok": ok,
                           "detaliu": "; ".join(detaliu) or "OK"})
        # 2) JSON schimbat e valid
        ok, detaliu = True, []
        for relativ in fisiere_noi:
            if relativ.endswith(".json"):
                try:
                    json.loads(fisiere_noi[relativ])
                except Exception as e:
                    ok = False
                    detaliu.append(f"{relativ}: {e}")
        verificari.append({"nume": "JSON valid", "ok": ok,
                           "detaliu": "; ".join(detaliu) or "OK"})
        # 3) testele de întreținere, dacă există în copie
        if os.path.exists(os.path.join(tmp, "teste_intretinere.py")):
            r = subprocess.run(
                [sys.executable, "teste_intretinere.py"], cwd=tmp,
                capture_output=True, text=True, timeout=300)
            verificari.append({
                "nume": "teste_intretinere.py rulate",
                "ok": r.returncode == 0,
                "detaliu": (r.stdout + r.stderr).strip()[-400:]})
        # 4) niciun secret / fișier interzis în patch
        ok, detaliu = True, []
        for relativ, continut in fisiere_noi.items():
            bun, motiv = _sigur(relativ, continut)
            if not bun:
                ok = False
                detaliu.append(motiv)
        verificari.append({"nume": "fără secrete/PDF/date în patch",
                           "ok": ok,
                           "detaliu": "; ".join(detaliu) or "OK"})
    trecute = sum(1 for v in verificari if v["ok"])
    return verificari, round(100 * trecute / len(verificari)) if verificari \
        else 0


def propune(sarcina, care="model", online=True):
    """Propunere de întreținere: diff + teste + scor, fără aplicare."""
    sarcina = (sarcina or "").strip()
    tip = tip_sarcina(sarcina)
    stare = stare_repo(care, online=online)
    folder = folder_repo(care)
    pasi = [
        {"pas": "Înțelegere",
         "detaliu": f"sarcină de întreținere ({tip}) pe "
                    f"{stare['repo']}: {sarcina}"},
        {"pas": "GitHub",
         "detaliu": f"acces: {stare['acces']}; head: "
                    f"{(stare['head'] or 'necunoscut')[:12]}; "
                    f"{stare['detaliu']}"},
    ]
    if not folder:
        text = ("Starea repo-ului am citit-o (head "
                + (stare["head"] or "necunoscut")[:12]
                + "), dar patch-ul cere codul local: clonează repo-ul "
                "cu git-ul tău și pune calea în config.json la "
                "„repo_aplicatie_local” (fără token în chat/fișiere). "
                "Până atunci nu propun patch orb și nu dau push "
                "neaprobat. " + stare["detaliu"])
        jurnal(f"Întreținere fără acces ({care}): {sarcina}")
        return {"text": text, "pasi": pasi, "sheet": None,
                "propunere": None}
    relevante = _fisiere_relevante(folder, sarcina)
    pasi.append({"pas": "Plan",
                 "detaliu": "citesc codul relevant: "
                            + (", ".join(relevante) or "fișierele de bază")
                            + "; patch mic, testat înainte de aprobare"})
    fisiere_noi, motiv = _genereaza(folder, sarcina, tip)
    if not fisiere_noi:
        pasi.append({"pas": "Răspuns", "detaliu": motiv})
        jurnal(f"Întreținere fără patch ({tip}): {sarcina} — {motiv[:120]}")
        return {"text": motiv, "pasi": pasi, "sheet": None,
                "propunere": None}
    diff = "".join(_diff(r, _citeste(folder, r), c)
                   for r, c in fisiere_noi.items())
    verificari, scor = _ruleaza_teste(folder, fisiere_noi)
    pasi.append({"pas": "Cod",
                 "detaliu": "patch propus pe " + ", ".join(fisiere_noi)})
    pasi.append({"pas": "Test",
                 "detaliu": "; ".join(
                     f"{v['nume']}: {'OK' if v['ok'] else 'PICAT'}"
                     for v in verificari) + f" · scor {scor}%"})
    pid = "intretinere-" + hashlib.sha256(
        (sarcina + diff + str(time.time())).encode()).hexdigest()[:12]
    propunere = {
        "id": pid, "sarcina": sarcina, "tip": tip, "repo": stare["repo"],
        "care": care, "folder": folder, "fisiere": fisiere_noi,
        "diff": diff, "verificari": verificari, "scor": scor,
        "stare": "asteapta_acordul_creatorului",
        "data": time.strftime("%Y-%m-%d %H:%M:%S")}
    os.makedirs(_folder_prop(), exist_ok=True)
    json.dump(propunere, open(os.path.join(_folder_prop(), pid + ".json"),
                              "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    jurnal(f"Propunere {pid} ({tip}, scor {scor}%): {sarcina} → "
           + ", ".join(fisiere_noi))
    pasi.append({"pas": "Răspuns",
                 "detaliu": "patch testat, așteaptă aprobarea creatorului; "
                            "nimic aplicat încă"})
    sheet = {"titlu": f"Întreținere: {sarcina}", "capitol": "Întreținere "
             "Kratima (GitHub)", "cod": diff, "test": "; ".join(
                 v["nume"] + ": " + v["detaliu"] for v in verificari),
             "fara_bucle_ast": True,
             "test_rulat_ok": all(v["ok"] for v in verificari),
             "scor": scor,
             "intretinere": {"id": pid, "tip": tip, "repo": stare["repo"],
                             "fisiere": sorted(fisiere_noi),
                             "diff": diff, "verificari": verificari,
                             "stare": propunere["stare"]}}
    text = (f"Propunere de întreținere ({tip}) pe {stare['repo']}, "
            f"scor {scor}% la verificări. Diff-ul e în sheet; aplicarea, "
            f"commitul și push-ul se fac doar după „Aprobă (creator)”.\n\n"
            f"```diff\n{diff}```")
    return {"text": text, "pasi": pasi, "sheet": sheet,
            "propunere": {k: propunere[k] for k in
                          ("id", "tip", "repo", "scor", "stare")}}


def _incarca(pid):
    cale = os.path.join(_folder_prop(), os.path.basename(pid) + ".json")
    if not os.path.exists(cale):
        return None, None
    return json.load(open(cale, encoding="utf-8")), cale


def aproba(pid):
    """Aplică patch-ul aprobat; commit+push doar în clonă git locală."""
    p, cale = _incarca(pid)
    if not p:
        return {"ok": False, "mesaj": "Propunere necunoscută."}
    if p["stare"] != "asteapta_acordul_creatorului":
        return {"ok": False, "mesaj": f"Stare deja: {p['stare']}"}
    if not all(v["ok"] for v in p["verificari"]):
        return {"ok": False,
                "mesaj": "Refuz: verificările nu au trecut toate; "
                         "nu aplic producție netestată."}
    for relativ, continut in p["fisiere"].items():
        bun, motiv = _sigur(relativ, continut)
        if not bun:
            return {"ok": False, "mesaj": "Refuz: " + motiv}
    folder = p["folder"]
    for relativ, continut in p["fisiere"].items():
        tinta = os.path.join(folder, relativ)
        os.makedirs(os.path.dirname(tinta) or folder, exist_ok=True)
        open(tinta, "w", encoding="utf-8").write(continut)
    p["stare"] = "aplicat"
    mesaj = ("Aplicat local: " + ", ".join(sorted(p["fisiere"])) + ". ")
    cod, _ = _git(folder, "rev-parse", "--is-inside-work-tree")
    if cod == 0:
        pasi = [["add", "--"] + sorted(p["fisiere"]),
                ["commit", "-m",
                 f"Kratima: întreținere {p['tip']} — {p['sarcina'][:60]} "
                 f"(Diez v1.0, aprobat de creator)"],
                ["push"]]
        iesiri = []
        for args in pasi:
            cod, out = _git(folder, *args, timeout=180)
            iesiri.append(out)
            if cod != 0:
                p["stare"] = "aplicat_commit_esuat"
                mesaj += ("Commit/push a eșuat (verifică git-ul tău): "
                          + "\n".join(iesiri)[-600:])
                break
        else:
            _, head = _git(folder, "rev-parse", "HEAD")
            p["stare"] = "commit_si_push_ok"
            p["sha"] = head[:40]
            mesaj += f"Commit + push OK, head {head[:12]}."
    else:
        mesaj += ("Aici nu e clonă git, deci commitul se dă prin Muse "
                  "(snapshot-push) sau după clonarea repo-ului în acest "
                  "folder; patch-ul e aplicat și testat, nimic neaprobat "
                  "nu a plecat pe GitHub.")
    json.dump(p, open(cale, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    jurnal(f"Aprobat {pid}: {p['stare']} — {p['sarcina']}")
    return {"ok": True, "mesaj": mesaj, "stare": p["stare"],
            "sha": p.get("sha")}


def respinge(pid, motiv=""):
    p, cale = _incarca(pid)
    if not p:
        return {"ok": False, "mesaj": "Propunere necunoscută."}
    if p["stare"] != "asteapta_acordul_creatorului":
        return {"ok": False, "mesaj": f"Stare deja: {p['stare']}"}
    p["stare"] = "respins"
    p["motiv_respingere"] = motiv
    json.dump(p, open(cale, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    # Respins = lecție în memoria activă, nu exemplu.
    memorie_activa.inregistreaza_lectie(
        "întreținere: " + p["sarcina"],
        "propunere respinsă de creator" + (f": {motiv}" if motiv else ""),
        model="diez-v1.0")
    jurnal(f"Respins {pid}: {p['sarcina']}" + (f" ({motiv})" if motiv else ""))
    return {"ok": True, "stare": "respins",
            "mesaj": "Respins; am înregistrat lecția în memoria activă. "
                     "Nimic nu a fost aplicat."}


def stare_publica(online=True):
    propuneri = []
    if os.path.isdir(_folder_prop()):
        for nume in sorted(os.listdir(_folder_prop()))[-8:]:
            if nume.endswith(".json"):
                try:
                    p = json.load(open(os.path.join(_folder_prop(), nume),
                                       encoding="utf-8"))
                    propuneri.append({k: p.get(k) for k in
                                      ("id", "sarcina", "tip", "repo",
                                       "scor", "stare", "data")})
                except Exception:
                    pass
    return {"github": stare_github(online), "propuneri": propuneri,
            "jurnal": jurnal_recent(),
            "tipuri": ["defect", "config", "curatare", "teste",
                       "documentatie", "scoruri"]}


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stare":
        print(json.dumps(stare_publica(), ensure_ascii=False, indent=1))
    elif len(sys.argv) > 2 and sys.argv[1] == "propune":
        r = propune(" ".join(sys.argv[2:]))
        print(r["text"])
    else:
        print(__doc__)

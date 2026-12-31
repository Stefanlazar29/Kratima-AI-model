#!/usr/bin/env python3
"""Actualizare singur, cu acordul creatorului pentru cod.

- Verifică repo-ul GitHub Kratima-model (API public, fără cheie):
  ultimul commit pe main vs versiunea locală (versiune.json).
- Descarcă pachetul nou (zipball), verifică integritatea (fișiere .py
  compilează, config valid), face backup automat.
- Codul nou se aplică DOAR după aprobarea creatorului în fereastră
  (rezumat + fișiere schimbate afișate înainte).
- După aplicare: verificare de sănătate; dacă pică sau scorul înregistrat
  scade, rollback automat la backup.
- Jurnal vizibil: loguri/actualizari.log + stare în fereastră.
Datele/modelul (motor/, ../date-locale) nu sunt atinse de actualizarea de cod.
Doar librărie standard Python.
"""
import hashlib, io, json, os, re, shutil, subprocess, sys, time
import urllib.request, zipfile

AICI = os.path.dirname(os.path.abspath(__file__))
# Repo-ul a fost redenumit Kratima-AI-model (31 dec 2026); numele
# vechi doar redirecționează — folosim numele curent direct.
REPO = "Stefanlazar29/Kratima-AI-model"
API = f"https://api.github.com/repos/{REPO}"
JURNAL = os.path.join(AICI, "loguri", "actualizari.log")
# Fișiere de cod/config care se pot actualiza; niciodată date/model/secrete.
PERMISE = {".py", ".md", ".json", ".bat", ".txt", ".html", ".ico", ".png",
           ".yaml", ".yml", ".jsonl"}
# Niciodată în pachetul de actualizare: datele mari ale lui Stefan
# (date-stefan/, ~29 MB în repo) ar face fiecare descărcare grea și
# nu sunt cod; motorul, jurnalele, backup-urile la fel.
EXCLUSE = ("motor/", "loguri/", "backup/", "date-stefan/",
           ".actualizare-staging/", "__pycache__/")


def jurnal(mesaj):
    os.makedirs(os.path.dirname(JURNAL), exist_ok=True)
    linie = time.strftime("%Y-%m-%d %H:%M:%S ") + mesaj
    with open(JURNAL, "a", encoding="utf-8") as f:
        f.write(linie + "\n")
    return linie


def versiune_locala():
    cale = os.path.join(AICI, "versiune.json")
    if os.path.exists(cale):
        try:
            return json.load(open(cale, encoding="utf-8"))
        except Exception:
            pass
    return {"commit": "", "data": ""}


def _api(cale, timeout=30):
    cerere = urllib.request.Request(API + cale, headers={
        "User-Agent": "Kratima/1.0", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(cerere, timeout=timeout) as r:
        return json.load(r)


def _ultim_commit_atom(timeout=15):
    """Ultimul commit din fluxul Atom GitHub (fără limita API de 60/oră).

    API-ul public fără cheie e limitat la 60 de cereri/oră pe IP; la
    limită, verificarea tăcea în jurnal și bannerul nu apărea niciodată
    (31 dec 2026). Fluxul Atom nu are limita aceea.
    """
    url = f"https://github.com/{REPO}/commits/main.atom"
    cerere = urllib.request.Request(url, headers={"User-Agent": "Kratima/1.0"})
    with urllib.request.urlopen(cerere, timeout=timeout) as r:
        text = r.read().decode("utf-8", "replace")
    m = re.search(r"Commit/([0-9a-f]{40})", text)
    titlu = re.search(r"<entry>.*?<title>(.*?)</title>", text, re.S)
    data = re.search(r"<entry>.*?<updated>(.*?)</updated>", text, re.S)
    if not m:
        raise ValueError("flux Atom fără commit")
    mesaj = re.sub(r"\s+", " ", titlu.group(1)).strip() if titlu else ""
    return m.group(1), mesaj, data.group(1) if data else ""


def verifica(timeout=30):
    """Compară local vs GitHub. Întoarce stare + rezumat, fără să aplice."""
    local = versiune_locala()
    try:
        ultim = _api("/commits/main", timeout=timeout)
        sha = ultim["sha"]
        mesaj = ultim["commit"]["message"].splitlines()[0]
        data = ultim["commit"]["committer"]["date"]
    except Exception:
        sha, mesaj, data = _ultim_commit_atom(timeout=min(timeout, 15))
    nou = bool(local["commit"]) and not sha.startswith(local["commit"][:12]) \
        and not local["commit"].startswith(sha[:12])
    if not local["commit"]:
        nou = True
    stare = {"local": local, "ultim_commit": sha, "mesaj": mesaj,
             "data": data, "actualizare_disponibila": nou,
             "url": f"https://github.com/{REPO}/commit/{sha}"}
    jurnal(f"Verificare: local={local['commit'][:12] or 'necunoscut'} "
           f"github={sha[:12]} nou={nou} ({mesaj})")
    return stare


_CACHE_RAPID = {"la": 0.0, "stare": None}


def verifica_rapid(online=True, cache_secunde=60, timeout=3):
    """Verificare scurtă, la fiecare cerere de scriere, fără încetinire.

    Cache scurt (implicit 60 s) + timeout mic; offline sau eroare de rețea
    se spune cinstit, nu se inventează o stare. Nu descarcă și nu aplică
    nimic: actualizarea de cod rămâne propunere cu aprobare creator.
    """
    if not online:
        return {"stare": "offline",
                "detaliu": "offline, continui cu ce am local"}
    acum = time.time()
    if (_CACHE_RAPID["stare"] is not None
            and acum - _CACHE_RAPID["la"] < cache_secunde):
        stare = dict(_CACHE_RAPID["stare"])
        stare["din_cache"] = True
        return stare
    try:
        v = verifica(timeout=timeout)
    except Exception as e:
        return {"stare": "offline",
                "detaliu": f"offline ({type(e).__name__}), continui cu ce am local"}
    if v["actualizare_disponibila"]:
        stare = {"stare": "actualizare_disponibila",
                 "detaliu": f"actualizare de cod disponibilă pe GitHub "
                            f"({v['ultim_commit'][:12]}: {v['mesaj']}); "
                            f"o aplici doar cu aprobarea ta, din butonul "
                            f"„Verifică actualizări”",
                 "ultim_commit": v["ultim_commit"], "mesaj": v["mesaj"]}
    else:
        stare = {"stare": "la_zi",
                 "detaliu": f"verificat la zi cu GitHub "
                            f"({v['ultim_commit'][:12]})",
                 "ultim_commit": v["ultim_commit"], "mesaj": v["mesaj"]}
    _CACHE_RAPID.update(la=acum, stare=stare)
    return dict(stare)


def fisiere_schimbate(local_sha, sha, timeout=15):
    """Lista fișierelor schimbate între local și GitHub, fără zip.

    Folosește API-ul compare; întoarce None dacă nu se poate (offline,
    istoric divergent) — atunci decizia se ia după descărcarea pachetului.
    """
    if not local_sha:
        return None
    try:
        d = _api(f"/compare/{local_sha}...{sha}", timeout=timeout)
    except Exception:
        return None
    return [f["filename"] for f in d.get("files", [])
            if not f["filename"].startswith(EXCLUSE)]


def descarca_pachet(sha):
    url = f"https://codeload.github.com/{REPO}/zip/{sha}"
    cerere = urllib.request.Request(url, headers={"User-Agent": "Kratima/1.0"})
    with urllib.request.urlopen(cerere, timeout=120) as r:
        date = r.read()
    jurnal(f"Pachet descărcat: {len(date)//1024} KB, "
           f"sha256={hashlib.sha256(date).hexdigest()[:16]}")
    return date


def pregateste(date_zip):
    """Extrage în staging, verifică integritatea, listează schimbările."""
    staging = os.path.join(AICI, ".actualizare-staging")
    if os.path.isdir(staging):
        shutil.rmtree(staging)
    os.makedirs(staging)
    schimbate, noi = [], []
    with zipfile.ZipFile(io.BytesIO(date_zip)) as z:
        for nume in z.namelist():
            parti = nume.split("/", 1)
            if len(parti) < 2 or not parti[1] or nume.endswith("/"):
                continue
            relativ = parti[1]
            if os.path.splitext(relativ)[1].lower() not in PERMISE:
                continue
            if relativ.startswith(EXCLUSE):
                continue
            tinta = os.path.join(staging, relativ)
            os.makedirs(os.path.dirname(tinta), exist_ok=True)
            continut = z.read(nume)
            open(tinta, "wb").write(continut)
            existent = os.path.join(AICI, relativ)
            if not os.path.exists(existent):
                noi.append(relativ)
            elif open(existent, "rb").read() != continut:
                schimbate.append(relativ)
    # Integritate: tot codul Python nou trebuie să compileze.
    for radacina, _, fisiere in os.walk(staging):
        for f in fisiere:
            if f.endswith(".py"):
                cale = os.path.join(radacina, f)
                r = subprocess.run([sys.executable, "-m", "py_compile", cale],
                                   capture_output=True, text=True)
                if r.returncode != 0:
                    jurnal(f"Integritate PICATĂ la {f}: {r.stderr.strip()[-200:]}")
                    return {"ok": False, "eroare": f"{f} nu compilează",
                            "schimbate": schimbate, "noi": noi}
    jurnal(f"Pachet pregătit: {len(schimbate)} schimbate, {len(noi)} noi, "
           "integritate OK")
    return {"ok": True, "schimbate": schimbate, "noi": noi, "staging": staging}


def sanatate_rapida():
    for f in ("fereastra_kratima.py", "diez_llm.py", "diez_cod.py",
              "cautare.py", "actualizare.py", "intretinere.py"):
        cale = os.path.join(AICI, f)
        if os.path.exists(cale):
            r = subprocess.run([sys.executable, "-m", "py_compile", cale],
                               capture_output=True, text=True)
            if r.returncode != 0:
                return False, f"{f} nu compilează"
    try:
        json.load(open(os.path.join(AICI, "config.json"), encoding="utf-8"))
    except Exception as e:
        return False, f"config.json invalid: {e}"
    return True, "cod compilează, config valid"


def aplica(sha):
    """Aplică staging-ul DUPĂ aprobarea creatorului; backup + rollback."""
    staging = os.path.join(AICI, ".actualizare-staging")
    if not os.path.isdir(staging):
        return {"ok": False, "mesaj": "Niciun pachet pregătit. Verifică întâi."}
    sys.path.insert(0, AICI)
    import intretinere
    intretinere.backup()
    scor_inainte = intretinere.scor_curent()
    for radacina, _, fisiere in os.walk(staging):
        for f in fisiere:
            sursa = os.path.join(radacina, f)
            relativ = os.path.relpath(sursa, staging)
            if relativ == "config.json":
                continue  # configul lui Stefan nu se suprascrie
            tinta = os.path.join(AICI, relativ)
            os.makedirs(os.path.dirname(tinta), exist_ok=True)
            shutil.copy2(sursa, tinta)
    ok, detaliu = sanatate_rapida()
    scor_dupa = intretinere.scor_curent()
    if not ok or (scor_inainte is not None and scor_dupa is not None
                  and scor_dupa < scor_inainte):
        intretinere.rollback()
        jurnal(f"Actualizare respinsă după aplicare ({detaliu}); rollback făcut")
        return {"ok": False, "mesaj": f"Verificarea a picat ({detaliu}); "
                "am revenit automat la backup."}
    v = versiune_locala()
    v.update({"commit": sha, "data": time.strftime("%Y-%m-%d %H:%M"),
              "model": v.get("model", "Diez v1.0"),
              "versiune": v.get("versiune", "1.0")})
    json.dump(v, open(os.path.join(AICI, "versiune.json"), "w", encoding="utf-8"))
    shutil.rmtree(staging, ignore_errors=True)
    jurnal(f"Actualizare aplicată: {sha[:12]} ({detaliu})")
    return {"ok": True, "repornire_necesara": True,
            "mesaj": f"Actualizat la {sha[:12]}. "
            "Repornesc fereastra ca să intre codul nou."}


def jurnal_recent(n=20):
    if not os.path.exists(JURNAL):
        return []
    return open(JURNAL, encoding="utf-8").read().splitlines()[-n:]


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "verifica":
        print(json.dumps(verifica(), ensure_ascii=False, indent=1))
    else:
        print(__doc__)

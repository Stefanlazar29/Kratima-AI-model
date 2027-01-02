#!/usr/bin/env python3
"""Diez LLM — model care gândește, local, fără GPU.

Motor: llama.cpp (llama-server) + Qwen3 GGUF oficial, descărcate automat la
prima pornire în folderul `motor/` de lângă acest fișier, reluabil (.part +
Range), o singură instanță (fișier lacăt), offline după descărcare.

Mărimi (config.json -> "model"):
  0.6b  Q8_0   0,64 GB  cel mai rapid, cel mai slab la gândire
  1.7b  Q8_0   1,83 GB  IMPLICIT: echilibru gândire/viteză pe CPU, ~2,5-3 GB RAM
  4b    Q4_K_M 2,50 GB  cel mai bun, mai lent pe CPU, ~3,5-4 GB RAM
PC-ul lui Stefan (15,7 GB RAM, Iris Xe fără GPU dedicat) le duce pe toate;
1.7b e implicit ca răspunsul să vină în secunde, nu minute.

Gândire vizibilă în pași scurți (sheet), nu lanț intern brut:
înțelegere -> plan -> cod/răspuns -> test -> corectare (max pași din config)
-> răspuns. Rutare: cod -> LLM + verificator Diez Cod (AST fără bucle +
rulare test în subproces cu timeout, corectare pe baza erorii);
poziționare psaltică -> Diez Aciclic; general -> LLM + RAG local simplu
(curriculum/corpus local) cu citări verificate: citările care nu există în
sursele regăsite sunt scoase, iar dacă nu se găsește nimic relevant,
modelul e instruit să spună că nu știe, nu să inventeze.
Doar librărie standard Python.
"""
import ast, json, math, os, platform, re, subprocess, sys, time
import unicodedata, urllib.request, zipfile, tarfile
from collections import Counter

AICI = os.path.dirname(os.path.abspath(__file__))
MOTOR = os.path.join(AICI, "motor")
LOG = os.path.join(AICI, "loguri")
sys.path.insert(0, AICI)
from puncte_lucru import detecteaza as detecteaza_punct, este_pozitionare  # noqa: E402

MODELE = {
    "0.6b": ("Qwen3-0.6B-Q8_0.gguf", 639446688,
             "https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/resolve/main/Qwen3-0.6B-Q8_0.gguf"),
    "1.7b": ("Qwen3-1.7B-Q8_0.gguf", 1834426016,
             "https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/resolve/main/Qwen3-1.7B-Q8_0.gguf"),
    "4b": ("Qwen3-4B-Q4_K_M.gguf", 2497280256,
           "https://huggingface.co/Qwen/Qwen3-4B-Q4_K_M.gguf/resolve/main/Qwen3-4B-Q4_K_M.gguf"),
}
LLAMA_VERSIUNE = "b13405"
LLAMA_URL = {
    "Windows": f"https://github.com/ggml-org/llama.cpp/releases/download/{LLAMA_VERSIUNE}/llama-{LLAMA_VERSIUNE}-bin-win-cpu-x64.zip",
    "Linux": f"https://github.com/ggml-org/llama.cpp/releases/download/{LLAMA_VERSIUNE}/llama-{LLAMA_VERSIUNE}-bin-ubuntu-x64.tar.gz",
}


def config():
    implicit = {"model": "1.7b", "port_fereastra": 11435, "port_llama": 11436,
                "context": 4096, "fire_cpu": 0, "max_pasi_corectare": 3,
                "max_tokeni_raspuns": 700, "temperatura": 0.3,
                "descarca_automat": True, "gandire_vizibila": True,
                "actualizare_la_fiecare_cerere": True,
                "actualizare_cache_secunde": 60}
    cale = os.path.join(AICI, "config.json")
    if os.path.exists(cale):
        try:
            implicit.update(json.load(open(cale, encoding="utf-8")))
        except Exception:
            pass
    if os.environ.get("KRATIMA_MODEL_LLM"):
        implicit["model"] = os.environ["KRATIMA_MODEL_LLM"]
    if implicit["model"] not in MODELE:
        implicit["model"] = "1.7b"
    return implicit


def log(mesaj):
    os.makedirs(LOG, exist_ok=True)
    linie = time.strftime("%Y-%m-%d %H:%M:%S ") + mesaj
    print(linie, flush=True)
    with open(os.path.join(LOG, "kratima.log"), "a", encoding="utf-8") as f:
        f.write(linie + "\n")


def descarca_reluabil(url, destinatie, marime_asteptata=None):
    """Descărcare reluabilă: .part + antet Range; redenumește la final."""
    if os.path.exists(destinatie) and (not marime_asteptata or
                                       os.path.getsize(destinatie) >= marime_asteptata * 0.99):
        return destinatie
    os.makedirs(os.path.dirname(destinatie), exist_ok=True)
    part = destinatie + ".part"
    for incercare in range(12):
        deja = os.path.getsize(part) if os.path.exists(part) else 0
        cerere = urllib.request.Request(url, headers={
            "User-Agent": "Kratima/1.0",
            **({"Range": f"bytes={deja}-"} if deja else {})})
        try:
            with urllib.request.urlopen(cerere, timeout=120) as r:
                if deja and r.status != 206:
                    deja = 0
                total = int(r.headers.get("Content-Length", 0)) + deja
                mod = "ab" if deja else "wb"
                scris, ultim = deja, time.time()
                with open(part, mod) as f:
                    while True:
                        bucata = r.read(1 << 20)
                        if not bucata:
                            break
                        f.write(bucata); scris += len(bucata)
                        if time.time() - ultim > 5:
                            ultim = time.time()
                            pct = f"{scris*100//total}%" if total else "?"
                            log(f"Descarc {os.path.basename(destinatie)}: {pct} "
                                f"({scris//1048576} MB)")
            if marime_asteptata and os.path.getsize(part) < marime_asteptata * 0.99:
                raise IOError("descărcare incompletă")
            os.replace(part, destinatie)
            log(f"Descărcat: {destinatie} ({os.path.getsize(destinatie)//1048576} MB)")
            return destinatie
        except Exception as e:
            log(f"Descărcare întreruptă ({e}); reiau de la "
                f"{os.path.getsize(part)//1048576 if os.path.exists(part) else 0} MB "
                f"(încercarea {incercare+1}/12)")
            time.sleep(3)
    raise IOError(f"Nu am putut descărca {url}")


def cale_server():
    nume = "llama-server.exe" if platform.system() == "Windows" else "llama-server"
    for radacina, _, fisiere in os.walk(MOTOR):
        if nume in fisiere:
            return os.path.join(radacina, nume)
    return None


def asigura_motor(cfg):
    """Descarcă llama.cpp + modelul GGUF dacă lipsesc. Întoarce (server, model)."""
    nume_model, marime, url_model = MODELE[cfg["model"]]
    cale_model = os.path.join(MOTOR, nume_model)
    server = cale_server()
    if server and os.path.exists(cale_model) and os.path.getsize(cale_model) >= marime * 0.99:
        return server, cale_model
    if not cfg["descarca_automat"]:
        raise IOError("Motorul/modelul lipsește și descarca_automat=false în config.json")
    os.makedirs(MOTOR, exist_ok=True)
    lacat = os.path.join(MOTOR, ".descarcare.lock")
    if os.path.exists(lacat) and time.time() - os.path.getmtime(lacat) < 3600:
        # Altă instanță descarcă deja: așteptăm, nu descărcăm în paralel.
        log("Altă instanță descarcă motorul; aștept...")
        for _ in range(360):
            time.sleep(5)
            server = cale_server()
            if server and os.path.exists(cale_model):
                return server, cale_model
            if not os.path.exists(lacat):
                break
    open(lacat, "w").write(str(os.getpid()))
    try:
        if not server:
            sistem = platform.system()
            if sistem not in LLAMA_URL:
                raise IOError(f"Sistem nesuportat automat: {sistem}")
            arhiva = os.path.join(MOTOR, os.path.basename(LLAMA_URL[sistem]))
            descarca_reluabil(LLAMA_URL[sistem], arhiva)
            if arhiva.endswith(".zip"):
                with zipfile.ZipFile(arhiva) as z:
                    z.extractall(MOTOR)
            else:
                with tarfile.open(arhiva) as t:
                    t.extractall(MOTOR)
            server = cale_server()
            if not server:
                raise IOError("llama-server nu a fost găsit după dezarhivare")
            if sistem != "Windows":
                os.chmod(server, 0o755)
        descarca_reluabil(url_model, cale_model, marime)
        return server, cale_model
    finally:
        try:
            os.remove(lacat)
        except OSError:
            pass


class DiezLLM:
    """LLM local cu gândire în pași, rutare și verificator de cod."""

    def __init__(self, cfg=None):
        self.cfg = cfg or config()
        self.proc = None
        self.url = f"http://127.0.0.1:{self.cfg['port_llama']}/v1"
        self.rag = RagLocal()

    # ---------- motor ----------
    def porneste(self):
        if self.sanatate():
            return True
        server, model = asigura_motor(self.cfg)
        fire = self.cfg["fire_cpu"] or max(1, (os.cpu_count() or 4) - 1)
        comanda = [server, "-m", model, "--host", "127.0.0.1",
                   "--port", str(self.cfg["port_llama"]),
                   "-c", str(self.cfg["context"]), "-t", str(fire),
                   "--jinja"]
        os.makedirs(LOG, exist_ok=True)
        jurnal = open(os.path.join(LOG, "llama-server.log"), "ab")
        self.proc = subprocess.Popen(comanda, stdout=jurnal, stderr=jurnal,
                                     cwd=os.path.dirname(server))
        log(f"llama-server pornit (model {self.cfg['model']}, {fire} fire CPU), "
            "aștept încărcarea...")
        for _ in range(120):
            if self.sanatate():
                log("Modelul LLM e gata.")
                return True
            if self.proc.poll() is not None:
                raise IOError("llama-server s-a oprit; vezi loguri/llama-server.log")
            time.sleep(2)
        raise IOError("llama-server nu răspunde după 4 minute")

    def sanatate(self):
        try:
            with urllib.request.urlopen(
                    f"http://127.0.0.1:{self.cfg['port_llama']}/health",
                    timeout=3) as r:
                return r.status == 200
        except Exception:
            return False

    def opreste(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()

    def chat_brut(self, mesaje, max_tokeni=None):
        corp = json.dumps({
            "model": "diez-llm", "messages": mesaje, "stream": False,
            "temperature": self.cfg["temperatura"],
            "max_tokens": max_tokeni or self.cfg["max_tokeni_raspuns"],
            "chat_template_kwargs": {"enable_thinking": False}}).encode()
        cerere = urllib.request.Request(
            self.url + "/chat/completions", data=corp,
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(cerere, timeout=900) as r:
            d = json.load(r)
        return d["choices"][0]["message"]["content"].strip()

    # ---------- rutare + gândire în pași ----------
    def raspunde(self, mesaje, diez_cod=None, raspuns_aciclic=None):
        cerere = next((m["content"] for m in reversed(mesaje)
                       if m.get("role") == "user"), "")
        pasi = []
        fel = clasifica(cerere)
        punct = detecteaza_punct(cerere, mesaje)
        nlp = punct.get("nlp") or {}
        self._limba = nlp.get("limba", "ro")
        pasi.append({"pas": "Înțelegere",
                     "detaliu": f"punct de lucru: {punct['nume']} "
                                f"({punct['motiv']}); tip: {fel}; "
                                f"NLP: limbă {self._limba.upper()}, "
                                f"intenție {nlp.get('intentie', '-')}, "
                                f"încredere "
                                f"{nlp.get('punct_incredere', 0):.0%}"})
        if fel == "pozitionare" and raspuns_aciclic:
            pasi.append({"pas": "Plan", "detaliu": "Diez Aciclic (fără bucle), "
                         "nu LLM — poziționarea e măsurată, nu ghicită"})
            return {"text": raspuns_aciclic(cerere), "sheet": None, "pasi": pasi}
        if punct["id"] in ("date", "documente", "automatizare", "web"):
            # Puncte de lucru generale: șablonul verificat întâi (CSV,
            # rezumat, tabel, redenumire...), LLM doar dacă nu acoperă.
            gata = self._sablon_verificat(
                cerere, diez_cod, pasi,
                f"punct de lucru {punct['nume']}: merg întâi la "
                "șablonul verificat diez-cod")
            if gata:
                gata["punct_lucru"] = punct
                if gata.get("sheet"):
                    gata["sheet"]["punct_lucru"] = punct
                return gata
            if punct["id"] == "documente":
                # Scrisoare/traducere/rezumat de text dat: LLM local,
                # fără căutare web (nu e întrebare de fapte).
                self.porneste()
                r = self._general(cerere, mesaje, pasi, cauta_web=False,
                                  punct=punct)
                r["punct_lucru"] = punct
                return r
            if punct["id"] in ("date", "automatizare"):
                fel = "cod"  # restul: LLM scrie scriptul + verificator
        if fel == "cod":
            # Rutare OOP întâi la șabloanele verificate diez-cod (31 dec
            # 2026: „clasă Psalt cu nume și glas, validare în setter” a
            # picat de 3 ori pe LLM cu NameError 'e', deși exista șablon
            # setter verificat). LLM doar dacă șablonul nu acoperă cererea.
            if este_oop(cerere):
                gata = self._sablon_verificat(
                    cerere, diez_cod, pasi,
                    "cerere OOP/clasă: merg întâi la șablonul verificat "
                    "diez-cod, nu la LLM")
                if gata:
                    return gata
                pasi.append({"pas": "Plan", "detaliu": "cerere OOP fără "
                             "șablon potrivit; încerc LLM cu exemplu "
                             "property/setter în prompt"})
            try:
                self.porneste()
            except Exception:
                gata = self._sablon_verificat(
                    cerere, diez_cod, pasi,
                    "LLM indisponibil; folosesc șablonul verificat diez-cod")
                if gata:
                    return gata
                raise
            return self._cod(cerere, mesaje, pasi, diez_cod=diez_cod)
        self.porneste()
        r = self._general(cerere, mesaje, pasi,
                          cauta_web=punct["id"] in ("web", "psaltica")
                          or fel == "general", punct=punct)
        r["punct_lucru"] = punct
        return r

    def _sablon_verificat(self, cerere, diez_cod, pasi, motiv):
        """Sheet diez-cod verificat prin rulare, sau None. Spus cinstit."""
        if not diez_cod:
            return None
        try:
            sheet = diez_cod.genereaza(cerere)
        except Exception:
            return None
        if not sheet or not sheet.get("test_rulat_ok") \
                or sheet.get("scor") != 100:
            return None
        pasi.append({"pas": "Plan", "detaliu": motiv})
        pasi.append({"pas": "Test 1", "detaliu": "AST fără bucle + test "
                     f"rulat OK (șablonul „{sheet['titlu']}”)"})
        pasi.append({"pas": "Răspuns", "detaliu": "cod verificat prin "
                     "rulare, din șablonul diez-cod"})
        text = (f"```python\n{sheet['cod']}\n```\n\n"
                f"Test rulat OK, scor 100% (șablon verificat diez-cod: "
                f"{sheet['titlu']}).")
        return {"text": text, "sheet": sheet, "pasi": pasi}

    def _cod(self, cerere, mesaje, pasi, diez_cod=None):
        pasi.append({"pas": "Plan", "detaliu": "LLM scrie cod Python fără bucle "
                     "+ test; verificatorul rulează testul; la eroare, corectez "
                     f"(max {self.cfg['max_pasi_corectare']} pași)"})
        sistem = ("Ești Diez, modelul local Kratima. Răspunzi în " +
                  ("engleză" if getattr(self, "_limba", "ro") == "en"
                   else "română") + ", scurt. "
                  "Scrii cod Python FĂRĂ bucle for/while (comprehensions, map, "
                  "filter, sorted, sum, any/all). Dai exact un bloc ```python "
                  "cu funcția sau clasa cerută și, separat, un bloc ```test cu "
                  "assert-uri care o verifică. Nu inventa citări sau surse.\n"
                  "Pentru clase cu property/setter, urmează exact forma asta "
                  "(atribut privat _glas, validare în setter):\n"
                  "```python\n"
                  "class Psalt:\n"
                  "    def __init__(self, nume, glas):\n"
                  "        self.nume = nume\n"
                  "        self.glas = glas\n"
                  "    @property\n"
                  "    def glas(self):\n"
                  "        return self._glas\n"
                  "    @glas.setter\n"
                  "    def glas(self, valoare):\n"
                  "        if not 1 <= valoare <= 8:\n"
                  "            raise ValueError('glasul trebuie sa fie 1..8')\n"
                  "        self._glas = valoare\n"
                  "```\n"
                  "```test\n"
                  "p = Psalt('Stefan', 2)\n"
                  "assert (p.nume, p.glas) == ('Stefan', 2)\n"
                  "try:\n"
                  "    p.glas = 9\n"
                  "    raise AssertionError('trebuia ValueError')\n"
                  "except ValueError as e:\n"
                  "    assert '1..8' in str(e)\n"
                  "```\n"
                  "REGULĂ: orice variabilă folosită într-un except trebuie "
                  "definită acolo, cu `as`: `except ValueError as e:` și abia "
                  "apoi `str(e)`. Niciodată `except ValueError:` urmat de "
                  "folosirea lui e — e nedefinit (NameError).")
        conversatie = [{"role": "system", "content": sistem}] + mesaje[-6:]
        ultima_eroare = ""
        for incercare in range(1, self.cfg["max_pasi_corectare"] + 1):
            raspuns = self.chat_brut(conversatie)
            blocuri = re.findall(r"```python\s*\n(.*?)```", raspuns, re.S)
            cod = blocuri[0].strip() if blocuri else ""
            test = extrage_bloc(raspuns, "test")
            if not test and len(blocuri) > 1 and "assert" in blocuri[1]:
                test = blocuri[1].strip()
            if cod and not test:
                linii_assert = [l.strip() for l in raspuns.splitlines()
                                if l.strip().startswith("assert ")]
                if linii_assert:
                    test = "\n".join(linii_assert)
            if cod and not test:
                pasi.append({"pas": f"Test {incercare}",
                             "detaliu": "lipsește blocul de test cu assert"})
                ultima_eroare = ("Lipsește testul. Dă blocul ```python cu "
                                 "funcția și blocul ```test cu assert-uri.")
                cod = "LIPSA_TEST"
            if cod == "LIPSA_TEST":
                pass
            elif not cod:
                pasi.append({"pas": f"Test {incercare}",
                             "detaliu": "nu am găsit bloc de cod"})
                ultima_eroare = "Nu ai dat un bloc ```python. Dă codul + testul."
            else:
                ok, detaliu = verifica_cod(cod, test)
                pasi.append({"pas": f"Test {incercare}", "detaliu": detaliu})
                if ok:
                    pasi.append({"pas": "Răspuns",
                                 "detaliu": "cod verificat prin rulare"})
                    text = curata_blocuri(raspuns)
                    sheet = {"titlu": cerere[:80], "capitol": "Diez LLM",
                             "cod": cod, "test": test or "",
                             "fara_bucle_ast": fara_bucle(cod),
                             "test_rulat_ok": True, "scor": 100}
                    return {"text": text, "sheet": sheet, "pasi": pasi}
                ultima_eroare = detaliu
            if incercare < self.cfg["max_pasi_corectare"]:
                pasi.append({"pas": f"Corectare {incercare}",
                             "detaliu": "trimit eroarea înapoi modelului"})
                conversatie += [{"role": "assistant", "content": raspuns},
                                {"role": "user", "content":
                                 f"Verificatorul a respins codul: {ultima_eroare}\n"
                                 "Corectează și dă din nou blocul ```python și "
                                 "blocul ```test, fără bucle for/while."}]
        # Fallback cinstit: LLM a picat toate corectările, dar există
        # șablon verificat potrivit -> îl livrăm pe acela, spus în sheet.
        gata = self._sablon_verificat(
            cerere, diez_cod, pasi,
            f"LLM a picat testul de {self.cfg['max_pasi_corectare']} ori "
            f"({ultima_eroare}); folosesc șablonul verificat diez-cod")
        if gata:
            return gata
        pasi.append({"pas": "Răspuns", "detaliu": "nu am reușit cod verificat; "
                     "spun cinstit, nu prezint cod netestat ca bun"})
        return {"text": "Nu am reușit să produc cod care trece testul în "
                f"{self.cfg['max_pasi_corectare']} pași. Ultima eroare: "
                f"{ultima_eroare}\nÎncearcă o cerere mai concretă (numele "
                "funcției + ce primește + ce întoarce) sau modelul diez-cod "
                "pentru șabloanele verificate.", "sheet": None, "pasi": pasi}

    def _general(self, cerere, mesaje, pasi, cauta_web=True, punct=None):
        surse = self.rag.cauta(cerere, k=3)
        web = []
        if cauta_web and self.cfg.get("online", True):
            try:
                from cautare import cauta_si_citeste
                pasi.append({"pas": "Caut pe internet",
                             "detaliu": "doar întrebarea pleacă în căutare, "
                             "nimic personal"})
                interogare = re.sub(
                    r"(?i)^\s*(caută|cauta)\s+pe\s+(internet|web)\s*:?\s*",
                    "", cerere).strip() or cerere
                web = cauta_si_citeste(interogare, self.cfg, k=4)
                pasi.append({"pas": "Citesc surse",
                             "detaliu": f"{len(web)} pagini citite: " +
                             ", ".join(s["url"].split("/")[2] for s in web)
                             if web else "nicio pagină utilă găsită"})
            except Exception as e:
                pasi.append({"pas": "Caut pe internet",
                             "detaliu": f"căutarea a eșuat ({type(e).__name__}); "
                             "răspund din surse locale"})
        surse = surse + web
        if punct and punct["id"] == "documente" and not web:
            pasi.append({"pas": "Plan", "detaliu": "documente și text: "
                         "lucrez local pe textul dat, fără căutare web"})
            sistem = ("Ești Diez v1.0, modelul local Kratima. Lucrezi pe "
                      "documente și text: rezumat, corectare, traducere "
                      "RO/EN, scrisori. Răspunzi în limba cererii (română sau "
                      "cerută), scurt și gata de folosit. Nu inventa "
                      "fapte, nume sau citări; dacă textul lipsește, "
                      "cere-l concret. Pentru o scrisoare de mulțumire "
                      "urmează forma: «Stimate colaborator,\n\nÎți "
                      "mulțumesc pentru colaborare și pentru ajutorul "
                      "oferit. Apreciez seriozitatea și deschiderea ta "
                      "și sper să continuăm lucrul împreună.\n\nCu "
                      "respect,\nStefan» — adaptează doar dacă cererea "
                      "dă detalii concrete.")
            conversatie = [{"role": "system", "content": sistem}] + mesaje[-6:]
            raspuns = self.chat_brut(conversatie)
            pasi.append({"pas": "Răspuns", "detaliu": "gata"})
            return {"text": raspuns, "sheet": None, "pasi": pasi}
        if surse:
            pasi.append({"pas": "Plan", "detaliu": f"{len(surse)} surse locale "
                         "regăsite; răspund doar din ele, cu citări verificate"})
            context = "\n\n".join(f"[{s['id']}] {s['text'][:900]}" for s in surse)
            sistem = ("Ești Diez, modelul local Kratima. Răspunzi în " +
                      ("engleză" if getattr(self, "_limba", "ro") == "en"
                       else "română") +
                      ", scurt și concret. Folosește DOAR sursele de mai jos; "
                      "citează cu [id] exact cum apar. Dacă sursele răspund "
                      "parțial, spune ce se știe din ele, cu citări, și ce "
                      "lipsește; «Nu știu încă asta» doar dacă nicio sursă "
                      "nu atinge subiectul. Nu inventa fapte sau citări.\n\n"
                      "SURSE:\n" + context)
        else:
            pasi.append({"pas": "Plan", "detaliu": "nicio sursă locală relevantă; "
                         "răspund general, fără citări inventate"})
            sistem = ("Ești Diez, modelul local Kratima. Răspunzi în " +
                      ("engleză" if getattr(self, "_limba", "ro") == "en"
                       else "română") +
                      ", scurt și concret. Nu inventa citări, pagini sau surse. "
                      "Dacă nu știi sigur, spune «Nu știu încă asta».")
        conversatie = [{"role": "system", "content": sistem}] + mesaje[-6:]
        raspuns = self.chat_brut(conversatie)
        # Regula Stefan (2 ian 2027): codurile [TM-...] nu vin niciodată
        # din memoria LLM-ului; citarea strictă Theoreticon se atașează
        # numai din căutarea verificată (theoreticon_strict.py).
        try:
            import theoreticon_strict
            raspuns, scoase_tm = theoreticon_strict.scoate_citari_tm(raspuns)
            if scoase_tm:
                pasi.append({"pas": "Verificare citări",
                             "detaliu": f"am scos {scoase_tm} coduri TM "
                             "generate de model; citarea vine doar din "
                             "căutarea verificată în Theoreticon"})
        except Exception:
            pass
        raspuns, scoase = verifica_citari(raspuns, {s["id"] for s in surse})
        if scoase:
            pasi.append({"pas": "Verificare citări",
                         "detaliu": f"am scos {scoase} citări neexistente în surse"})
        if web and "nu știu" in raspuns.lower():
            raspuns = ("Căutarea a găsit surse, dar textul citit din ele "
                       "nu răspunde direct la întrebare — nu inventez un "
                       "răspuns. Sursele reale sunt mai jos; reformulează "
                       "cu cuvinte-cheie mai precise sau dă-mi linkul "
                       "paginii de citit.")
        if web:
            folosite = [s for s in web if f"[{s['id']}]" in raspuns] or web
            raspuns += "\n\nSurse:\n" + "\n".join(
                f"[{s['id']}] {s['titlu']} — {s['url']}" for s in folosite)
        pasi.append({"pas": "Răspuns", "detaliu": "gata"})
        return {"text": raspuns, "sheet": None, "pasi": pasi}


def clasifica(cerere):
    t = cerere.lower()
    punct = detecteaza_punct(cerere)["id"]
    if punct == "intretinere":
        return "intretinere"
    if punct in ("date", "automatizare"):
        return "cod"
    if punct == "documente":
        return "documente"
    if punct == "web":
        return "web"
    if punct == "interpretare":
        return "interpretare"
    if este_oop(cerere):
        return "cod"
    # Poziționare DOAR la cereri reale de poziționare; o întrebare de
    # glas („cum se compune glasul 2?”) e lecție de interpretare, nu
    # răspunsul conservat Diez Aciclic (defect 31 dec 2026).
    if este_pozitionare(cerere) and \
       not any(k in t for k in ("cod", "python", "funcți", "functi", "scrie o")):
        return "pozitionare"
    if any(k in t for k in ("cod", "python", "funcți", "functi", "program",
                            "sortez", "sortează", "sumă de", "numpy", "script",
                            "algoritm", "clasă", "clasa", "def ", "test",
                            "scrie", "genereaz", "implementeaz",
                            "fără bucle", "fara bucle")):
        return "cod"
    return "general"


_OOP_MARKERI = ("clasa", "clase", "oop", "mostenire", "setter", "getter",
                "property", "polimorfism", "incapsulare", "classmethod",
                "staticmethod", "constructor", "__init__", "atribut privat",
                "atribut de clasa", "abstracta", "compozitie", "super()",
                "instanta", "suprascriere")


def este_oop(cerere):
    """Cerere de clasă/OOP? Atunci întâi șabloanele verificate diez-cod."""
    t = _norm(cerere)
    return any(m in t for m in _OOP_MARKERI)


def extrage_bloc(text, limbaj):
    m = re.search(r"```" + limbaj + r"\s*\n(.*?)```", text, re.S)
    return m.group(1).strip() if m else ""


def curata_blocuri(text):
    return re.sub(r"```test\s*\n.*?```", "", text, flags=re.S).strip()


def fara_bucle(cod):
    try:
        arbore = ast.parse(cod)
    except SyntaxError:
        return False
    return not any(isinstance(n, (ast.For, ast.While, ast.AsyncFor))
                   for n in ast.walk(arbore))


def verifica_cod(cod, test):
    if not fara_bucle(cod):
        return False, "codul conține bucle for/while (AST) — cerut fără bucle"
    program = cod + "\n\n" + (test or "")
    try:
        r = subprocess.run([sys.executable, "-c", program],
                           capture_output=True, text=True, timeout=15)
    except subprocess.TimeoutExpired:
        return False, "testul a depășit 15 secunde"
    if r.returncode == 0:
        return True, "AST fără bucle + test rulat OK"
    eroare = (r.stderr or r.stdout).strip().splitlines()
    ultima = eroare[-1] if eroare else "eroare necunoscută"
    # Corecție concretă, nu doar eroarea brută: NameError pe o variabilă
    # folosită în except fără `as` a picat de 3 ori la Stefan (31 dec 2026).
    m = re.search(r"NameError: name '([A-Za-z_][A-Za-z0-9_]*)' is not defined",
                  ultima)
    if m:
        v = m.group(1)
        # Aliasuri de librărie lipsă (Stefan, 31 dec 2026: np fără import).
        aliasuri = {"np": "import numpy as np",
                    "pd": "import pandas as pd",
                    "plt": "import matplotlib.pyplot as plt"}
        if v in aliasuri:
            return False, (f"test picat: {ultima} — lipsește importul; "
                           f"pune la început `{aliasuri[v]}`")
        return False, (f"test picat: {ultima} — variabila '{v}' e nedefinită; "
                       f"dacă o folosești într-un except, definește-o cu "
                       f"`except ValueError as {v}:` (nu `except ValueError:` "
                       f"urmat de {v}); altfel definește '{v}' înainte de "
                       "folosire")
    return False, "test picat: " + ultima


def verifica_citari(text, id_valide):
    """Scoate citările [TM-...]/[id] care nu există în sursele regăsite."""
    scoase = 0
    def inlocuieste(m):
        nonlocal scoase
        if m.group(1) in id_valide:
            return m.group(0)
        scoase += 1
        return ""
    text = re.sub(r"\[([A-Za-z0-9][A-Za-z0-9\-_]*)\]", inlocuieste, text)
    return re.sub(r" {2,}", " ", text).strip(), scoase


def _norm(text):
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


class RagLocal:
    """RAG simplu local: TF-IDF cosinus peste curriculum/corpus local.

    Surse: sarcini-esantion.json + rezultate*.json din acest folder și,
    dacă există, ../date-locale/curriculum.jsonl + corpus.jsonl (datele
    reale ale lui Stefan, locale, niciodată în repo-ul public).
    """

    def __init__(self):
        self.documente = []
        self._incarca()
        self.idf = {}
        if self.documente:
            df = Counter()
            for d in self.documente:
                df.update(set(d["termeni"]))
            n = len(self.documente)
            self.idf = {t: math.log((n + 1) / (c + 1)) + 1
                        for t, c in df.items()}

    def _adauga(self, id_, text):
        termeni = re.findall(r"[a-z0-9]+", _norm(text))
        if len(termeni) >= 4:
            self.documente.append({"id": id_, "text": text,
                                   "termeni": Counter(termeni)})

    def _incarca(self):
        cale = os.path.join(AICI, "sarcini-esantion.json")
        if os.path.exists(cale):
            try:
                for i, s in enumerate(json.load(open(cale, encoding="utf-8"))):
                    self._adauga(f"sarcina-{i+1}", json.dumps(s, ensure_ascii=False))
            except Exception:
                pass
        for nume in ("rezultate.json", "rezultate-cod.json", "rezultate-llm.json"):
            cale = os.path.join(AICI, nume)
            if os.path.exists(cale):
                self._adauga(nume, open(cale, encoding="utf-8").read()[:4000])
        for nume in ("curriculum.jsonl", "corpus.jsonl"):
            cale = os.path.join(os.path.dirname(AICI), "date-locale", nume)
            if os.path.exists(cale):
                for i, linie in enumerate(open(cale, encoding="utf-8")):
                    if linie.strip():
                        self._adauga(f"{nume}-{i+1}", linie.strip()[:2000])

    def cauta(self, intrebare, k=3, prag=0.12):
        if not self.documente:
            return []
        q = Counter(re.findall(r"[a-z0-9]+", _norm(intrebare)))
        if not q:
            return []
        def vector(termeni):
            return {t: c * self.idf.get(t, 1.0) for t, c in termeni.items()}
        vq = vector(q)
        nq = math.sqrt(sum(v * v for v in vq.values())) or 1
        scoruri = []
        for d in self.documente:
            vd = vector(d["termeni"])
            nd = math.sqrt(sum(v * v for v in vd.values())) or 1
            scor = sum(vq[t] * vd.get(t, 0) for t in vq) / (nq * nd)
            scoruri.append((scor, d))
        scoruri.sort(key=lambda x: -x[0])
        return [{"id": d["id"], "text": d["text"], "scor": round(s, 3)}
                for s, d in scoruri[:k] if s >= prag]

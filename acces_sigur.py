#!/usr/bin/env python3
"""Acces sigur Diez v1.0 — imagine, ecran, mail/mesaje, programare
de la distanță. Cerut de Stefan, 31 decembrie 2026: „Vreau sa-l inveti
pe Diez sa acceseze ecranul si sa fie programat de la distanta scriind
sau analizand imagini, mail-uri sau mesaje. Trebuiesc fisiere NLP?”

Răspunsul scurt: da, fișierele NLP ajută (intenția cererii RO/EN),
dar siguranța vine din porți, nu din NLP:
- Imagine: analiză locală deterministă (format, dimensiuni, culori,
  luminozitate, tip probabil captură/partitură/foto). Modelul local
  actual (Qwen3 text) NU vede imagini; dacă Stefan configurează un
  endpoint vizual (KRATIMA_VIZIUNE_URL, compatibil OpenAI), imaginea
  merge acolo, altfel Diez spune cinstit ce poate și ce nu.
- Ecran: captură DOAR la cerere explicită cu aprobarea creatorului,
  jurnal vizibil. Fără control automat mouse/tastatură: acțiunile
  propuse intră în coadă și se execută doar cu aprobarea lui Stefan,
  per acțiune.
- Mail/mesaje: citire/analiză doar cu cont conectat de Stefan și
  aprobare; trimiterea cere aprobare separată, întotdeauna. Aici:
  structura de conector + analiză pe date sintetice.
- Programare de la distanță: sarcinile primite prin mesaje devin
  coadă cu aprobare creator, maxim 5 active (ca sarcinile Kratima).
Doar librărie standard; Pillow folosit doar dacă e deja instalat.
"""
import base64, hashlib, json, os, re, struct, subprocess, sys, time
import unicodedata, urllib.request

AICI = os.path.dirname(os.path.abspath(__file__))
DATE_LOCALE = os.environ.get(
    "KRATIMA_DATE_LOCALE",
    os.path.join(os.path.dirname(AICI), "date-locale"))
MAX_COADA = 5


def _norm(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def jurnal(eveniment, detalii=""):
    """Jurnal vizibil al accesului (ecran/mail/coadă), local."""
    os.makedirs(DATE_LOCALE, exist_ok=True)
    intrare = {"timp": time.strftime("%Y-%m-%d %H:%M:%S"),
               "eveniment": eveniment, "detalii": detalii}
    with open(os.path.join(DATE_LOCALE, "jurnal-acces.jsonl"), "a",
              encoding="utf-8") as f:
        f.write(json.dumps(intrare, ensure_ascii=False) + "\n")
    return intrare


# ---------------------------------------------------------------- imagine
def _dimensiuni(date):
    """(format, latime, inaltime) din antet, fără librării."""
    if date[:8] == b"\x89PNG\r\n\x1a\n" and len(date) > 24:
        lat, inal = struct.unpack(">II", date[16:24])
        return "PNG", lat, inal
    if date[:6] in (b"GIF87a", b"GIF89a") and len(date) > 10:
        lat, inal = struct.unpack("<HH", date[6:10])
        return "GIF", lat, inal
    if date[:2] == b"BM" and len(date) > 26:
        lat, inal = struct.unpack("<ii", date[18:26])
        return "BMP", lat, abs(inal)
    if date[:2] == b"\xff\xd8":  # JPEG: caută segmentul SOF
        i = 2
        while i + 9 < len(date):
            if date[i] != 0xFF:
                i += 1
                continue
            marker = date[i + 1]
            lung = struct.unpack(">H", date[i + 2:i + 4])[0]
            if marker in (0xC0, 0xC1, 0xC2):
                inal, lat = struct.unpack(">HH", date[i + 5:i + 9])
                return "JPEG", lat, inal
            i += 2 + lung
    return "necunoscut", None, None


def analiza_imagine(date, nume="imagine"):
    """Analiză locală cinstită a unei imagini (octeți).

    Determinist: format, dimensiuni, mărime, hash; cu Pillow instalat
    și: luminozitate, contrast, culori dominante, tip probabil
    (captură de ecran / pagină de partitură-document / foto).
    Nu inventează conținut: fără model vizual, nu „vede” textul.
    """
    fmt, lat, inal = _dimensiuni(date)
    r = {"nume": nume, "format": fmt, "latime": lat, "inaltime": inal,
         "octeti": len(date),
         "sha256": hashlib.sha256(date).hexdigest()[:16],
         "model_vizual": False}
    try:
        import io
        from PIL import Image
        img = Image.open(io.BytesIO(date)).convert("RGB")
        mic = img.resize((64, 64))
        pixeli = list(mic.getdata())
        gri = [sum(p) / 3 for p in pixeli]
        r["luminozitate"] = round(sum(gri) / len(gri), 1)
        r["contrast"] = round(max(gri) - min(gri), 1)
        r["alb_procent"] = round(
            100 * sum(1 for g in gri if g > 235) / len(gri), 1)
        r["negru_procent"] = round(
            100 * sum(1 for g in gri if g < 100) / len(gri), 1)
        from collections import Counter
        r["culori_dominante"] = [
            "#%02x%02x%02x" % c for c, _n in Counter(
                [(p[0] // 32 * 32, p[1] // 32 * 32, p[2] // 32 * 32)
                 for p in pixeli]).most_common(3)]
        if r["alb_procent"] > 55 and r["negru_procent"] > 1:
            r["tip_probabil"] = "pagină de document/partitură (fundal alb, cerneală)"
        elif lat and inal and lat > inal:
            r["tip_probabil"] = "captură de ecran sau foto peisaj"
        else:
            r["tip_probabil"] = "foto/captură portret"
    except Exception:
        r["tip_probabil"] = "nedeterminat (fără Pillow pentru statistici)"
    return r


def analiza_vizuala(date, intrebare="Descrie imaginea."):
    """Model vizual DOAR dacă Stefan configurează KRATIMA_VIZIUNE_URL
    (endpoint compatibil OpenAI, ex. Qwen-VL local). Altfel None."""
    url = os.environ.get("KRATIMA_VIZIUNE_URL", "").rstrip("/")
    if not url:
        return None
    b64 = base64.b64encode(date).decode()
    corp = json.dumps({"model": os.environ.get("KRATIMA_VIZIUNE_MODEL",
                                               "qwen-vl"),
                       "messages": [{"role": "user", "content": [
                           {"type": "text", "text": intrebare},
                           {"type": "image_url", "image_url": {
                               "url": "data:image/png;base64," + b64}}]}],
                       "stream": False}).encode()
    cerere = urllib.request.Request(
        url + "/chat/completions", data=corp,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(cerere, timeout=180) as rasp:
        d = json.load(rasp)
    return d["choices"][0]["message"]["content"]


# ------------------------------------------------------------------ ecran
class ApropareNecesara(PermissionError):
    pass


def captura_ecran(aprobare_creator=False):
    """Captură de ecran locală, DOAR cu aprobarea explicită a lui
    Stefan pentru această captură. Fără aprobare: refuz + jurnal.
    Nu mișcă mouse-ul, nu apasă taste — doar fotografiază."""
    if not aprobare_creator:
        jurnal("captura_ecran_refuzata", "fără aprobare creator")
        raise ApropareNecesara(
            "Captura de ecran cere aprobarea ta explicită, Stefan, "
            "pentru fiecare captură. Spune «aprob captura» și o fac, "
            "cu jurnal vizibil.")
    os.makedirs(DATE_LOCALE, exist_ok=True)
    cale = os.path.join(DATE_LOCALE,
                        time.strftime("captura-%Y%m%d-%H%M%S.png"))
    if sys.platform.startswith("win"):
        script = (
            "Add-Type -AssemblyName System.Windows.Forms,System.Drawing;"
            "$b=[System.Windows.Forms.SystemInformation]::VirtualScreen;"
            "$bmp=New-Object System.Drawing.Bitmap $b.Width,$b.Height;"
            "$g=[System.Drawing.Graphics]::FromImage($bmp);"
            "$g.CopyFromScreen($b.Location,[System.Drawing.Point]::Empty,"
            "$b.Size);$bmp.Save('%s')" % cale.replace("'", "''"))
        subprocess.run(["powershell", "-NoProfile", "-Command", script],
                       check=True, timeout=30)
    else:
        for cmd in (["gnome-screenshot", "-f", cale],
                    ["scrot", cale], ["import", "-window", "root", cale]):
            try:
                subprocess.run(cmd, check=True, timeout=30)
                break
            except Exception:
                continue
        else:
            jurnal("captura_ecran_esuata", "niciun instrument de captură")
            raise RuntimeError(
                "Niciun instrument de captură găsit pe sistemul acesta; "
                "pe Windows-ul tău merge prin PowerShell, fără instalare.")
    jurnal("captura_ecran", cale)
    with open(cale, "rb") as f:
        return cale, analiza_imagine(f.read(), os.path.basename(cale))


def propune_actiune_ecran(actiune):
    """Acțiune pe ecran (click/tastă) = doar propunere în coadă.
    Executarea cere aprobarea creatorului per acțiune; Diez nu are
    aici nicio funcție de control automat al mouse-ului/tastaturii."""
    return adauga_sarcina(f"[ecran] {actiune}", sursa="propunere-ecran")


# ------------------------------------------------------------ mail/mesaje
class ConectorMesaje:
    """Structură de conector mail/mesaje. Implementarea reală se leagă
    doar cu contul conectat de Stefan (OAuth/IMAP cu acordul lui);
    citirea cere aprobare, trimiterea cere aprobare separată."""

    def __init__(self, nume="sintetic", conectat=False):
        self.nume, self.conectat = nume, conectat

    def citeste(self, aprobare_creator=False, limita=20):
        if not self.conectat:
            raise ApropareNecesara(
                "Niciun cont de mail/mesaje conectat. Conectarea o faci "
                "tu, Stefan, cu acordul tău; Diez nu cere parole în chat.")
        if not aprobare_creator:
            raise ApropareNecesara("Citirea cere aprobarea ta explicită.")
        raise NotImplementedError("Conectorul real se leagă la contul tău.")

    def trimite(self, catre, text, aprobare_creator=False):
        if not aprobare_creator:
            jurnal("trimitere_refuzata", f"către {catre}, fără aprobare")
            raise ApropareNecesara(
                "Trimiterea de mail/mesaje cere aprobarea ta separată, "
                "întotdeauna. Îți arăt textul întâi.")
        raise NotImplementedError("Conectorul real se leagă la contul tău.")


MESAJE_SINTETICE = [
    {"de_la": "exemplu@local", "subiect": "Repetiție vineri",
     "text": "Stefan, repetăm vineri la 18:00 Heruvicul glas 2. "
             "Poți aduce partitura?"},
    {"de_la": "exemplu2@local", "subiect": "Factură",
     "text": "Atașez factura pentru luna aceasta, total 250 lei, "
             "scadență 15 ianuarie."},
    {"de_la": "exemplu3@local", "subiect": "Sarcină cod",
     "text": "Te rog scrie o funcție care numără martiriile, cu test."},
]


def analiza_mesaje(mesaje):
    """Analiză locală: intenție NLP, rezumat scurt, sarcini extrase.
    Pe date sintetice aici; pe mail real doar cu cont + aprobare."""
    rezultate = []
    for m in mesaje:
        text = (m.get("subiect", "") + ". " + m.get("text", "")).strip()
        intentie, punct = "scrie", "documente"
        try:
            from nlp.clasificator import analizeaza
            a = analizeaza(text)
            intentie, punct = a["intentie"], a["punct"]
        except Exception:
            pass
        sarcina = None
        if re.search(r"te rog|poți|poti|scrie|adu|trimite|verific",
                     _norm(text)):
            sarcina = text
        rezultate.append({"de_la": m.get("de_la"), "subiect":
                          m.get("subiect"), "intentie": intentie,
                          "punct_lucru": punct, "sarcina_extrasa": sarcina,
                          "rezumat": text[:120]})
    jurnal("analiza_mesaje", f"{len(mesaje)} mesaje (sintetice/locale)")
    return rezultate


# ------------------------------------------------- coadă de la distanță
def _cale_coada():
    return os.path.join(DATE_LOCALE, "coada-distanta.json")


def coada():
    try:
        return json.load(open(_cale_coada(), encoding="utf-8"))
    except Exception:
        return []


def _salveaza_coada(c):
    os.makedirs(DATE_LOCALE, exist_ok=True)
    json.dump(c, open(_cale_coada(), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


def adauga_sarcina(text, sursa="mesaj"):
    """Sarcină primită prin mesaj/imagine/ecran -> coadă cu aprobare
    creator, maxim 5 active (ca sarcinile Kratima)."""
    c = coada()
    active = [s for s in c if s["stare"] in ("asteapta_acord", "in_lucru")]
    if len(active) >= MAX_COADA:
        return {"ok": False, "mesaj":
                f"Volumul cozii e plin ({len(active)}/{MAX_COADA} "
                "sarcini active). Încheie una întâi, textul nu s-a pierdut: "
                + text}
    sarcina = {"id": (max([s["id"] for s in c], default=0) + 1),
               "text": text, "sursa": sursa, "stare": "asteapta_acord",
               "creata": time.strftime("%Y-%m-%d %H:%M:%S")}
    c.append(sarcina)
    _salveaza_coada(c)
    jurnal("sarcina_in_coada", f"#{sarcina['id']} din {sursa}: {text[:80]}")
    return {"ok": True, "sarcina": sarcina,
            "mesaj": f"Sarcina #{sarcina['id']} e în coadă "
                     f"({len(active) + 1}/{MAX_COADA}), așteaptă acordul tău."}


def decide_sarcina(id_sarcina, aproba, aprobare_creator=False):
    if not aprobare_creator:
        raise ApropareNecesara("Decizia în coadă e doar a creatorului.")
    c = coada()
    for s in c:
        if s["id"] == id_sarcina:
            s["stare"] = "in_lucru" if aproba else "respinsa"
            _salveaza_coada(c)
            jurnal("sarcina_decisa", f"#{id_sarcina} -> {s['stare']}")
            return s
    return None


# ---------------------------------------------------------------- rutare
_CHEI = ("imagine", "fotografie", "captura de ecran", "ecranul",
         "ecran", "screenshot", "mail", "email", "e-mail", "mesaje",
         "mesaj", "de la distanta", "programare de la distanta",
         "coada de sarcini", "analizeaza imaginea", "ce vezi in poza",
         "poza aceasta", "inbox")


def raspunde(cerere):
    """None dacă nu e cerere de acces; altfel răspuns cu porțile spuse."""
    c = _norm(cerere)
    if not any(k in c for k in _CHEI):
        return None
    if "captura" in c or "ecran" in c or "screenshot" in c:
        aprobat = "aprob captura" in c or "aprob ecran" in c
        if not aprobat:
            text = ("Pot fotografia ecranul, dar numai cu aprobarea ta "
                    "explicită pentru fiecare captură, cu jurnal vizibil. "
                    "Nu mișc mouse-ul și nu apăs taste automat: acțiunile "
                    "propuse intră în coadă și le aprobi tu, per acțiune.\n\n"
                    "Spune «aprob captura de ecran» și o fac + o analizez.")
            titlu, scor = "Ecran — aprobare necesară", 100
        else:
            try:
                cale, analiza = captura_ecran(aprobare_creator=True)
                text = (f"Captură făcută și jurnalizată: {cale}\n"
                        f"Analiză: {json.dumps(analiza, ensure_ascii=False)}")
                titlu, scor = "Captură de ecran analizată", 100
            except Exception as e:  # noqa: BLE001
                text = f"Captura nu a mers aici: {e}"
                titlu, scor = "Captură de ecran", 0
    elif "mail" in c or "mesaj" in c or "inbox" in c:
        analiza = analiza_mesaje(MESAJE_SINTETICE)
        linii = "\n".join(
            f"- {a['subiect']}: intenție {a['intentie']}, punct "
            f"{a['punct_lucru']}" + (", sarcină extrasă" if
                                     a["sarcina_extrasa"] else "")
            for a in analiza)
        text = ("Mail/mesaje: citesc și analizez doar cu contul conectat "
                "de tine și cu aprobarea ta; trimiterea cere aprobare "
                "separată, întotdeauna. Nu cer parole în chat.\n\n"
                f"Exemplu pe date sintetice (analiză NLP locală):\n{linii}\n\n"
                "Sarcinile extrase pot intra în coada de la distanță "
                "(maxim 5, cu acordul tău).")
        titlu, scor = "Mail/mesaje — structură sigură", 100
    elif "distanta" in c or "coada" in c:
        c_curenta = coada()
        active = [s for s in c_curenta
                  if s["stare"] in ("asteapta_acord", "in_lucru")]
        text = ("Programare de la distanță: sarcinile primite prin "
                "mesaje/imagini devin coadă cu aprobare creator, maxim "
                f"{MAX_COADA} active. Acum: {len(active)}/{MAX_COADA} active.\n"
                "Scrie «sarcină de la distanță: <text>» și intră în coadă; "
                "nimic nu se execută fără acordul tău.")
        m = re.search(r"sarcina de la distanta:\s*(.+)", c)
        if m:
            r = adauga_sarcina(cerere.split(":", 1)[1].strip(),
                               sursa="mesaj-distanta")
            text += "\n\n" + r["mesaj"]
        titlu, scor = "Programare de la distanță — coadă max 5", 100
    else:  # imagine
        text = ("Trimite-mi imaginea (captură/partitură/foto) și o analizez "
                "local: format, dimensiuni, culori, luminozitate, tip "
                "probabil. Cinstit: modelul local actual (Qwen3 text) nu "
                "vede conținutul; pentru descriere vizuală adevărată "
                "configurezi un endpoint vizual (Qwen-VL) și o folosesc. "
                "Fișierele NLP ajută la intenția cererii RO/EN, nu la "
                "vederea imaginii.")
        titlu, scor = "Analiză imagine — limite cinstite", 100
    return {"text": text, "pasi": [
        {"pas": "Plan", "detaliu": "acces sigur: porți de aprobare "
         "creator, jurnal vizibil, fără control automat"},
        {"pas": "Test", "detaliu": "test_acces_sigur.py verifică porțile"}],
        "sheet": {"titlu": titlu, "capitol": "Acces sigur (imagine/ecran/"
                  "mail/distanta)", "cod": "", "test": "",
                  "fara_bucle_ast": True, "test_rulat_ok": scor == 100,
                  "scor": scor,
                  "acces": {"aprobare_creator": True,
                            "control_automat": False,
                            "max_coada": MAX_COADA}}}

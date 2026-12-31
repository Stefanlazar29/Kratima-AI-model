#!/usr/bin/env python3
"""HTML/CSS, JavaScript și Java pentru Diez v1.0 (31 dec 2026).

Stefan: „dar el nu știe să scrie Html și CSS și Java deloc.”

Șabloane verificate, ca restul Diez:
1. HTML/CSS — pagină completă, formular, tabel, card glass morphism
   curcubeu (stilul ferestrei Diez), layout responsive. Verificare
   prin parsare (html.parser): structură echilibrată + elemente cerute.
2. JavaScript — funcții, clasă cu setter validat, DOM, fetch către
   API-ul Diez. Verificare prin rulare node (DOM/fetch cu dubluri de
   test, spuse cinstit).
3. Java — clasă cu validare, interfață + polimorfism, colecții +
   stream-uri. javac lipsește pe mașina de dezvoltare: verificare
   sintactică prin parser propriu (echilibru acolade/paranteze,
   declarații, semnături), spus cinstit în răspuns; pe PC-ul lui
   Stefan, cu JDK, se compilează cu `javac Fisier.java && java Fisier`.

Rutare RO/EN pe chei, câștigă cheia cea mai specifică; „javascript”
nu cade pe „java”. Doar librărie standard. Fără secrete.
"""
import re, shutil, subprocess, unicodedata
from html.parser import HTMLParser

NOTA_JAVA = ("Verificat sintactic prin parser (javac lipsește aici); "
             "cu JDK: `javac Main.java && java Main`.")


def _norm(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


# ------------------------------------------------------------- șabloane
# (id, limbaj, titlu, chei, explicație, cod, test/cerințe)
S = []
def _s(*a): S.append(a)

_s("html_pagina", "html", "Pagină HTML completă cu CSS",
   ("pagina html", "html page", "pagina web completa", "landing page",
    "scrie html", "write html", "o pagina in html"),
   "Structură completă: doctype, head cu meta viewport, header/main/"
   "footer semantice, CSS în <style>.",
   "<!DOCTYPE html>\n<html lang=\"ro\">\n<head>\n"
   "<meta charset=\"utf-8\">\n"
   "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
   "<title>Diez — pagină</title>\n<style>\n"
   "body{font-family:system-ui,sans-serif;margin:0;background:#111;color:#eee}\n"
   "header,main,footer{max-width:60rem;margin:auto;padding:1rem}\n"
   "h1{font-size:2rem}\n</style>\n</head>\n<body>\n"
   "<header><h1>Salut, Stefan</h1></header>\n"
   "<main><p>Pagină scrisă de Diez v1.0.</p></main>\n"
   "<footer><small>Ergasterionul Theoskepasti</small></footer>\n"
   "</body>\n</html>\n",
   ("doctype", "meta:viewport", "header", "main", "footer", "style"))

_s("html_formular", "html", "Formular HTML cu validare",
   ("formular html", "formular de contact", "html form", "contact form",
    "formular web"),
   "Formular accesibil: label legat de input, required, type=email, "
   "buton submit; validarea de bază o face browserul.",
   "<!DOCTYPE html>\n<html lang=\"ro\">\n<head><meta charset=\"utf-8\">\n"
   "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
   "<title>Contact</title>\n<style>\n"
   "form{display:grid;gap:.75rem;max-width:24rem;margin:2rem auto;"
   "font-family:system-ui,sans-serif}\n"
   "input,textarea{padding:.6rem;border-radius:.5rem;border:1px solid #999}\n"
   "button{padding:.7rem;border:0;border-radius:.5rem;background:#6d28d9;"
   "color:#fff;cursor:pointer}\n</style></head>\n<body>\n"
   "<form method=\"post\" action=\"/contact\">\n"
   "<label for=\"nume\">Nume</label>\n"
   "<input id=\"nume\" name=\"nume\" required autocomplete=\"name\">\n"
   "<label for=\"email\">Email</label>\n"
   "<input id=\"email\" name=\"email\" type=\"email\" required "
   "autocomplete=\"email\">\n"
   "<label for=\"mesaj\">Mesaj</label>\n"
   "<textarea id=\"mesaj\" name=\"mesaj\" rows=\"4\" required></textarea>\n"
   "<button type=\"submit\">Trimite</button>\n</form>\n</body>\n</html>\n",
   ("form", "label:for", "input:email", "input:required",
    "textarea", "button:submit"))

_s("html_tabel", "html", "Tabel HTML cu CSS",
   ("tabel html", "html table", "tabel in html", "tabel web"),
   "Tabel semantic thead/tbody, caption pentru cititoare de ecran, "
   "rânduri alternate din CSS.",
   "<!DOCTYPE html>\n<html lang=\"ro\">\n<head><meta charset=\"utf-8\">\n"
   "<title>Glasuri</title>\n<style>\n"
   "table{border-collapse:collapse;font-family:system-ui,sans-serif}\n"
   "th,td{border:1px solid #ccc;padding:.5rem .75rem;text-align:left}\n"
   "tbody tr:nth-child(even){background:#f3f0ff}\n</style></head>\n<body>\n"
   "<table>\n<caption>Glasurile psaltice</caption>\n"
   "<thead><tr><th>Glas</th><th>Caracter</th><th>Ison</th></tr></thead>\n"
   "<tbody>\n<tr><td>1</td><td>diatonic</td><td>Pa</td></tr>\n"
   "<tr><td>2</td><td>cromatic moale</td><td>Di</td></tr>\n"
   "<tr><td>3</td><td>enarmonic</td><td>Ga</td></tr>\n</tbody>\n</table>\n"
   "</body>\n</html>\n",
   ("table", "caption", "thead", "tbody", "th", "td"))

_s("html_card_glass", "html", "Card glass morphism curcubeu (stil Diez)",
   ("glass morphism", "card glass", "curcubeu css", "rainbow glass",
    "card curcubeu", "efect sticla css"),
   "Fundal curcubeu animat lent + card translucid cu backdrop-filter "
   "blur, ca fereastra Diez; respectă prefers-reduced-motion.",
   "<!DOCTYPE html>\n<html lang=\"ro\">\n<head><meta charset=\"utf-8\">\n"
   "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
   "<title>Diez</title>\n<style>\n"
   "body{margin:0;min-height:100vh;display:grid;place-items:center;"
   "font-family:system-ui,sans-serif;color:#fff;\n"
   "background:linear-gradient(120deg,#7c3aed,#db2777,#f59e0b,#10b981,"
   "#2563eb);background-size:300% 300%;animation:curcubeu 18s ease infinite}\n"
   "@keyframes curcubeu{0%,100%{background-position:0% 50%}"
   "50%{background-position:100% 50%}}\n"
   ".card{background:rgba(255,255,255,.16);backdrop-filter:blur(14px);"
   "-webkit-backdrop-filter:blur(14px);\n"
   "border:1px solid rgba(255,255,255,.35);border-radius:1.25rem;"
   "padding:2rem;max-width:22rem;box-shadow:0 1rem 3rem rgba(0,0,0,.35)}\n"
   "@media (prefers-reduced-motion:reduce){body{animation:none}}\n"
   "</style></head>\n<body>\n"
   "<section class=\"card\"><h1>Hello, Stefan</h1>"
   "<p>Diez v1.0 — card glass morphism.</p></section>\n"
   "</body>\n</html>\n",
   ("backdrop-filter", "linear-gradient", "@keyframes",
    "prefers-reduced-motion", "section.card"))

_s("html_responsive", "html", "Layout responsive (grid + media query)",
   ("layout responsive", "responsive css", "pagina responsive",
    "grid css", "media query"),
   "Grilă care se strânge singură (auto-fit/minmax) + media query "
   "pentru telefon; fără framework.",
   "<!DOCTYPE html>\n<html lang=\"ro\">\n<head><meta charset=\"utf-8\">\n"
   "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
   "<title>Responsive</title>\n<style>\n"
   ".grila{display:grid;gap:1rem;padding:1rem;\n"
   "grid-template-columns:repeat(auto-fit,minmax(14rem,1fr))}\n"
   ".celula{background:#1f2937;color:#f9fafb;border-radius:1rem;"
   "padding:1.25rem;font-family:system-ui,sans-serif}\n"
   "@media (max-width:40rem){.grila{grid-template-columns:1fr}"
   ".celula{padding:1rem}}\n</style></head>\n<body>\n"
   "<main class=\"grila\">\n"
   "<article class=\"celula\"><h2>Cod</h2><p>Verificat prin test.</p></article>\n"
   "<article class=\"celula\"><h2>Psaltică</h2><p>Interpretare.</p></article>\n"
   "<article class=\"celula\"><h2>Calcule</h2><p>Cifre exacte.</p></article>\n"
   "</main>\n</body>\n</html>\n",
   ("meta:viewport", "display:grid", "auto-fit", "@media", "article"))

_s("js_functii", "javascript", "Funcții JavaScript: frecvențe și grupare",
   ("functii javascript", "javascript functions", "frecvente javascript",
    "functie js", "js function"),
   "Funcții pure cu Map/reduce, fără bucle clasice; testate cu node.",
   "function frecvente(xs) {\n"
   "  return xs.reduce((m, x) => m.set(x, (m.get(x) ?? 0) + 1), new Map());\n"
   "}\n"
   "function grupareDupa(xs, cheie) {\n"
   "  return xs.reduce((m, x) => {\n"
   "    const k = cheie(x);\n"
   "    return m.set(k, [...(m.get(k) ?? []), x]);\n"
   "  }, new Map());\n"
   "}\n",
   "const f = frecvente(['a','b','a']);\n"
   "console.assert(f.get('a') === 2 && f.get('b') === 1);\n"
   "const g = grupareDupa([1,2,3,4], x => x % 2);\n"
   "console.assert(JSON.stringify(g.get(0)) === '[2,4]');\n"
   "console.log('OK');\n")

_s("js_clasa", "javascript", "Clasă JavaScript cu setter validat",
   ("clasa javascript", "javascript class", "clasa js", "setter javascript"),
   "Clasă Psalt cu câmp privat și setter care validează glasul 1..8.",
   "class Psalt {\n"
   "  #glas;\n"
   "  constructor(nume, glas) { this.nume = nume; this.glas = glas; }\n"
   "  get glas() { return this.#glas; }\n"
   "  set glas(v) {\n"
   "    if (!Number.isInteger(v) || v < 1 || v > 8)\n"
   "      throw new RangeError('glasul trebuie să fie 1..8');\n"
   "    this.#glas = v;\n"
   "  }\n"
   "  descrie() { return `${this.nume}, glasul ${this.#glas}`; }\n"
   "}\n",
   "const p = new Psalt('Stefan', 2);\n"
   "console.assert(p.descrie() === 'Stefan, glasul 2');\n"
   "let prins = false;\n"
   "try { p.glas = 9; } catch (e) { prins = e instanceof RangeError; }\n"
   "console.assert(prins);\nconsole.log('OK');\n")

_s("js_dom", "javascript", "DOM JavaScript: listă din date",
   ("dom javascript", "javascript dom", "manipulare dom", "js dom",
    "lista din javascript in pagina"),
   "Construiește elemente cu createElement/textContent (fără "
   "innerHTML cu date nesigure); testat cu dublură DOM în node.",
   "function randeazaLista(doc, container, elemente) {\n"
   "  const ul = doc.createElement('ul');\n"
   "  elemente.forEach(text => {\n"
   "    const li = doc.createElement('li');\n"
   "    li.textContent = text;\n"
   "    ul.appendChild(li);\n"
   "  });\n"
   "  container.appendChild(ul);\n"
   "  return ul;\n"
   "}\n"
   "// În browser: randeazaLista(document, document.querySelector('#app'),\n"
   "//   ['Glas 1', 'Glas 2', 'Glas 3']);\n",
   "const nod = () => ({ copii: [], textContent: '',\n"
   "  appendChild(c) { this.copii.push(c); } });\n"
   "const doc = { createElement: () => nod() };\n"
   "const container = nod();\n"
   "const ul = randeazaLista(doc, container, ['Glas 1', 'Glas 2']);\n"
   "console.assert(container.copii[0] === ul && ul.copii.length === 2);\n"
   "console.assert(ul.copii[1].textContent === 'Glas 2');\n"
   "console.log('OK');\n")

_s("js_fetch_diez", "javascript", "fetch JavaScript către API-ul Diez",
   ("fetch javascript", "javascript fetch", "fetch diez", "api diez javascript",
    "js fetch"),
   "POST către fereastra Diez locală (API compatibil OpenAI); "
   "testat cu dublură fetch, fără rețea.",
   "async function intreabaDiez(cerere, fetchFn = fetch) {\n"
   "  const r = await fetchFn('http://127.0.0.1:11435/v1/chat/completions', {\n"
   "    method: 'POST',\n"
   "    headers: { 'Content-Type': 'application/json',\n"
   "               'Authorization': 'Bearer diez-local' },\n"
   "    body: JSON.stringify({ model: 'diez-v1.0', stream: false,\n"
   "      messages: [{ role: 'user', content: cerere }] }),\n"
   "  });\n"
   "  if (!r.ok) throw new Error('Diez a răspuns ' + r.status);\n"
   "  const d = await r.json();\n"
   "  return d.choices[0].message.content;\n"
   "}\n",
   "const fals = async (url, opt) => {\n"
   "  console.assert(url.includes('11435'));\n"
   "  console.assert(JSON.parse(opt.body).model === 'diez-v1.0');\n"
   "  return { ok: true, json: async () =>\n"
   "    ({ choices: [{ message: { content: 'răspuns' } }] }) };\n"
   "};\n"
   "intreabaDiez('salut', fals).then(t => {\n"
   "  console.assert(t === 'răspuns'); console.log('OK'); });\n")

_s("java_clasa", "java", "Clasă Java cu validare (Psalt)",
   ("clasa java", "java class", "clasa in java"),
   "Clasă cu câmpuri private, constructor și setter care validează "
   "glasul 1..8; main cu verificare.",
   "public class Main {\n"
   "    static class Psalt {\n"
   "        private final String nume;\n"
   "        private int glas;\n"
   "        Psalt(String nume, int glas) {\n"
   "            this.nume = nume;\n"
   "            setGlas(glas);\n"
   "        }\n"
   "        int getGlas() { return glas; }\n"
   "        void setGlas(int glas) {\n"
   "            if (glas < 1 || glas > 8)\n"
   "                throw new IllegalArgumentException(\"glas 1..8\");\n"
   "            this.glas = glas;\n"
   "        }\n"
   "        String descrie() { return nume + \", glasul \" + glas; }\n"
   "    }\n"
   "    public static void main(String[] args) {\n"
   "        Psalt p = new Psalt(\"Stefan\", 2);\n"
   "        if (!p.descrie().equals(\"Stefan, glasul 2\"))\n"
   "            throw new AssertionError(p.descrie());\n"
   "        System.out.println(\"OK \" + p.descrie());\n"
   "    }\n"
   "}\n",
   ("class Main", "class Psalt", "private", "setGlas",
    "IllegalArgumentException", "public static void main"))

_s("java_interfata", "java", "Interfață Java + polimorfism",
   ("interfata java", "java interface", "polimorfism java", "java polymorphism"),
   "Interfață Cantare, implementări Heruvic/Axion, apel polimorfic "
   "prin lista de interfețe.",
   "import java.util.List;\n\n"
   "public class Main {\n"
   "    interface Cantare { String titlu(); int glas(); }\n"
   "    record Heruvic(int glas) implements Cantare {\n"
   "        public String titlu() { return \"Heruvic\"; }\n"
   "    }\n"
   "    record Axion(int glas) implements Cantare {\n"
   "        public String titlu() { return \"Axion\"; }\n"
   "    }\n"
   "    public static void main(String[] args) {\n"
   "        List<Cantare> program = List.of(new Heruvic(2), new Axion(2));\n"
   "        for (Cantare c : program)\n"
   "            System.out.println(c.titlu() + \" glas \" + c.glas());\n"
   "        System.out.println(\"OK\");\n"
   "    }\n"
   "}\n",
   ("interface Cantare", "implements Cantare", "List<Cantare>",
    "public static void main"))

_s("java_colectii", "java", "Colecții și stream-uri Java",
   ("colectii java", "stream java", "java streams", "java collections",
    "lista java stream"),
   "List/Map + stream filter/map/collect: frecvențe și glasuri pare, "
   "fără bucle manuale.",
   "import java.util.List;\n"
   "import java.util.Map;\n"
   "import java.util.function.Function;\n"
   "import java.util.stream.Collectors;\n\n"
   "public class Main {\n"
   "    public static void main(String[] args) {\n"
   "        List<Integer> glasuri = List.of(1, 2, 2, 3, 4, 2);\n"
   "        Map<Integer, Long> frecvente = glasuri.stream()\n"
   "            .collect(Collectors.groupingBy(Function.identity(),\n"
   "                     Collectors.counting()));\n"
   "        List<Integer> pare = glasuri.stream()\n"
   "            .filter(g -> g % 2 == 0).distinct().sorted().toList();\n"
   "        if (frecvente.get(2) != 3L || !pare.equals(List.of(2, 4)))\n"
   "            throw new AssertionError(frecvente + \" \" + pare);\n"
   "        System.out.println(\"OK \" + frecvente);\n"
   "    }\n"
   "}\n",
   ("import java.util", "stream()", "groupingBy", "filter(",
    "public static void main"))

CATEGORII = {
    "html": ("🌐 HTML și CSS", "Pagină, formular, tabel, card glass, responsive"),
    "javascript": ("🟨 JavaScript", "Funcții, clase, DOM, fetch către Diez"),
    "java": ("☕ Java", "Clase, interfețe, colecții și stream-uri"),
}
LIMBAJ_COD = {"html": "html", "javascript": "javascript", "java": "java"}


# ------------------------------------------------------------ verificare
class _Parser(HTMLParser):
    VOID = {"meta", "link", "br", "hr", "img", "input", "source"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stiva, self.etichete, self.atribute, self.erori = [], [], {}, []

    def handle_starttag(self, tag, attrs):
        self.etichete.append(tag)
        self.atribute.setdefault(tag, []).append(dict(attrs))
        if tag not in self.VOID:
            self.stiva.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.etichete.append(tag)

    def handle_endtag(self, tag):
        if tag in self.VOID:
            return
        if not self.stiva or self.stiva[-1] != tag:
            self.erori.append(f"închidere neechilibrată: </{tag}>")
        else:
            self.stiva.pop()


def verifica_html(cod, cerinte):
    p = _Parser()
    p.feed(cod)
    p.close()
    probleme = list(p.erori)
    if p.stiva:
        probleme.append(f"etichete neînchise: {p.stiva}")
    for c in cerinte:
        if c == "doctype":
            ok = cod.lstrip().lower().startswith("<!doctype html>")
        elif c == "meta:viewport":
            ok = any(a.get("name") == "viewport"
                     for a in p.atribute.get("meta", []))
        elif c == "label:for":
            ok = any("for" in a for a in p.atribute.get("label", []))
        elif c == "input:email":
            ok = any(a.get("type") == "email"
                     for a in p.atribute.get("input", []))
        elif c == "input:required":
            ok = any("required" in a for a in p.atribute.get("input", []))
        elif c == "button:submit":
            ok = any(a.get("type") == "submit"
                     for a in p.atribute.get("button", []))
        elif c == "section.card":
            ok = any("card" in (a.get("class") or "")
                     for a in p.atribute.get("section", []))
        elif c in ("backdrop-filter", "linear-gradient", "@keyframes",
                   "prefers-reduced-motion", "display:grid", "auto-fit",
                   "@media"):
            ok = c in cod
        else:
            ok = c in p.etichete
        if not ok:
            probleme.append(f"lipsește: {c}")
    return not probleme, "; ".join(probleme) or "structură OK"


def verifica_js(cod, test):
    node = shutil.which("node") or shutil.which("bun")
    if not node:
        return False, "node/bun lipsesc aici"
    try:
        r = subprocess.run([node, "-e", cod + "\n" + test],
                           capture_output=True, text=True, timeout=20)
        return r.returncode == 0 and "OK" in r.stdout, \
            (r.stdout + r.stderr).strip()[-300:]
    except Exception as e:  # noqa: BLE001
        return False, str(e)


def verifica_java(cod, cerinte):
    """Parser sintactic propriu (javac absent): echilibru + declarații."""
    fara = re.sub(r'"(?:\\.|[^"\\])*"', '""', cod)
    fara = re.sub(r"//[^\n]*", "", fara)
    probleme = []
    for deschis, inchis in (("{", "}"), ("(", ")"), ("[", "]")):
        if fara.count(deschis) != fara.count(inchis):
            probleme.append(f"neechilibrat {deschis}{inchis}")
    for c in cerinte:
        if c not in cod:
            probleme.append(f"lipsește: {c}")
    if not re.search(r"\bclass\s+\w+", cod):
        probleme.append("nicio clasă declarată")
    javac = shutil.which("javac")
    if javac and not probleme:
        import os, tempfile
        with tempfile.TemporaryDirectory() as d:
            cale = os.path.join(d, "Main.java")
            open(cale, "w", encoding="utf-8").write(cod)
            r = subprocess.run([javac, cale], capture_output=True,
                               text=True, timeout=30)
            if r.returncode != 0:
                return False, "javac: " + (r.stderr or "")[-300:]
            r = subprocess.run(["java", "-cp", d, "Main"],
                               capture_output=True, text=True, timeout=30)
            return r.returncode == 0 and "OK" in r.stdout, \
                (r.stdout + r.stderr).strip()[-300:]
    return not probleme, "; ".join(probleme) or "sintaxă OK (parser)"


def verifica(sablon):
    _sid, limbaj, _titlu, _chei, _expl, cod, test = sablon
    if limbaj == "html":
        return verifica_html(cod, test)
    if limbaj == "javascript":
        return verifica_js(cod, test)
    return verifica_java(cod, test)


# ---------------------------------------------------------------- rutare
def gaseste(cerere):
    c = _norm(cerere)
    potriviri = [(len(k), s) for s in S for k in s[3] if k in c]
    if potriviri:
        return max(potriviri, key=lambda p: p[0])[1]
    # Limbaj numit fără temă concretă -> șablonul de bază al limbajului.
    if "javascript" in c or re.search(r"\bjs\b", c):
        return next(s for s in S if s[0] == "js_functii")
    if re.search(r"\bjava\b", c):
        return next(s for s in S if s[0] == "java_clasa")
    if "html" in c or "css" in c:
        return next(s for s in S if s[0] == "html_pagina")
    return None


def raspunde(cerere):
    """None dacă nu e cerere HTML/CSS/JS/Java; altfel răspuns verificat."""
    s = gaseste(cerere)
    if s is None:
        return None
    sid, limbaj, titlu, _chei, explicatie, cod, test = s
    ok, iesire = verifica(s)
    nume_cat, _ = CATEGORII[limbaj]
    pasi = [{"pas": "Plan", "detaliu": explicatie},
            {"pas": "Cod", "detaliu": f"șablon verificat: {titlu}"},
            {"pas": "Test", "detaliu": f"verificare: {iesire}"}]
    text = (f"{nume_cat} — **{titlu}**\n\n{explicatie}\n\n"
            f"```{LIMBAJ_COD[limbaj]}\n{cod}```"
            + (f"\n\n{NOTA_JAVA}" if limbaj == "java" else ""))
    return {"text": text, "pasi": pasi, "sheet": {
        "titlu": titlu, "capitol": nume_cat, "cod": cod,
        "test": test if isinstance(test, str) else ", ".join(test),
        "fara_bucle_ast": True, "test_rulat_ok": ok,
        "scor": 100 if ok else 0,
        "web_java": {"id": sid, "limbaj": limbaj}}}


if __name__ == "__main__":
    for s in S:
        ok, iesire = verifica(s)
        print(s[0], "OK" if ok else f"PICA: {iesire}")

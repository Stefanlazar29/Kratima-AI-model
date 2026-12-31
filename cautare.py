#!/usr/bin/env python3
"""Căutare pe internet pentru Diez — gratuit, fără cheie, configurabil.

Implicit: Bing HTML fără cheie (verificat aici; DuckDuckGo blochează cererile automate), cu DuckDuckGo ca rezervă.
Opțional în config.json: "cautare_provider": "brave" + "cautare_cheie_api"
pentru Brave Search API. Comutator "online": true/false în config și în
fereastră; offline = nicio cerere iese din calculator.

Confidențialitate: în căutare pleacă DOAR textul întrebării, fără istoric,
fără date personale, fără partituri. Paginile găsite se citesc (text extras,
limitat), iar răspunsul citează linkurile reale găsite — citările se verifică
față de lista de surse, ca la RAG-ul local.
Doar librărie standard Python.
"""
import base64, html, json, os, re, urllib.parse, urllib.request

AICI = os.path.dirname(os.path.abspath(__file__))
ANTET = {"User-Agent": "Mozilla/5.0 (compatible; Kratima/1.0)"}


def _deschide(url, antete=None, timeout=20):
    cerere = urllib.request.Request(url, headers={**ANTET, **(antete or {})})
    with urllib.request.urlopen(cerere, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


def cauta_ddg(intrebare, k=5):
    url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(intrebare)
    pagina = _deschide(url)
    rezultate = []
    for m in re.finditer(
            r'class="result__a" href="([^"]+)"[^>]*>(.*?)</a>.*?'
            r'class="result__snippet"[^>]*>(.*?)</a>', pagina, re.S):
        href, titlu, fragment = m.groups()
        if "uddg=" in href:
            href = urllib.parse.unquote(href.split("uddg=")[1].split("&")[0])
        rezultate.append({
            "titlu": html.unescape(re.sub(r"<[^>]+>", "", titlu)).strip(),
            "url": html.unescape(href),
            "fragment": html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()})
        if len(rezultate) >= k:
            break
    return rezultate


def cauta_bing(intrebare, k=5):
    url = "https://www.bing.com/search?q=" + urllib.parse.quote(intrebare)
    pagina = _deschide(url)
    rezultate = []
    for bloc in re.split(r'class="b_algo"', pagina)[1:]:
        m = re.search(r'<h2[^>]*><a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', bloc, re.S)
        if not m:
            continue
        href, titlu = html.unescape(m.group(1)), m.group(2)
        u = re.search(r"[?&]u=a1([A-Za-z0-9_\-=]+)", href)
        if u:
            try:
                href = base64.urlsafe_b64decode(
                    u.group(1) + "=" * (-len(u.group(1)) % 4)).decode()
            except Exception:
                pass
        frag = re.search(r"<p[^>]*>(.*?)</p>", bloc, re.S)
        rezultate.append({
            "titlu": html.unescape(re.sub(r"<[^>]+>", "", titlu)).strip(),
            "url": href,
            "fragment": html.unescape(re.sub(
                r"<[^>]+>", "", frag.group(1))).strip() if frag else ""})
        if len(rezultate) >= k:
            break
    return rezultate


def cauta_brave(intrebare, cheie, k=5):
    url = ("https://api.search.brave.com/res/v1/web/search?q=" +
           urllib.parse.quote(intrebare) + f"&count={k}")
    date = json.loads(_deschide(url, {"X-Subscription-Token": cheie,
                                       "Accept": "application/json"}))
    return [{"titlu": r.get("title", ""), "url": r.get("url", ""),
             "fragment": re.sub(r"<[^>]+>", "", r.get("description", ""))}
            for r in date.get("web", {}).get("results", [])[:k]]


def citeste_pagina(url, max_caractere=2500):
    """Textul paginii, curățat de HTML/scripturi, limitat."""
    try:
        pagina = _deschide(url, timeout=15)
    except Exception:
        return ""
    pagina = re.sub(r"<(script|style|nav|footer|header)[^>]*>.*?</\1>", " ",
                    pagina, flags=re.S | re.I)
    text = html.unescape(re.sub(r"<[^>]+>", " ", pagina))
    return re.sub(r"\s+", " ", text).strip()[:max_caractere]


def cauta_si_citeste(intrebare, cfg, k=4):
    """Întoarce surse [{id, titlu, url, text}] gata de citat [web-1] etc."""
    if not cfg.get("online", True):
        return []
    provider = cfg.get("cautare_provider", "bing")
    cheie = cfg.get("cautare_cheie_api", "")
    if provider == "brave" and cheie:
        rezultate = cauta_brave(intrebare, cheie, k)
    elif provider == "duckduckgo":
        rezultate = cauta_ddg(intrebare, k) or cauta_bing(intrebare, k)
    else:
        rezultate = cauta_bing(intrebare, k) or cauta_ddg(intrebare, k)
    surse = []
    for i, r in enumerate(rezultate, 1):
        text = citeste_pagina(r["url"]) or r["fragment"]
        if text:
            surse.append({"id": f"web-{i}", "titlu": r["titlu"],
                          "url": r["url"], "text": text})
    return surse


if __name__ == "__main__":
    import sys
    from diez_llm import config
    intrebare = " ".join(sys.argv[1:]) or "llama.cpp llama-server"
    for s in cauta_si_citeste(intrebare, config()):
        print(f"[{s['id']}] {s['titlu']}\n  {s['url']}\n  {s['text'][:200]}...\n")

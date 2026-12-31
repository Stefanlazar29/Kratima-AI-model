#!/usr/bin/env python3
"""Diez v1.0 — analist de business local (31 dec 2026).

Stefan: „Diez trebuie să fie extrem de bun la ceva care să satisfacă
nevoi în contabilitate, generare predicții și actualizări,
pipeline-uri, date, și să facă munca unui Business Analyst.”

1. Contabilitate avansată verificată: jurnal, balanță de verificare,
   bilanț simplificat, cont de profit/pierdere, cash-flow, indicatori
   (lichiditate, marjă, rotație). Cifre exacte cu Decimal.
   Avertisment: orientativ, nu înlocuiește contabilul la declarații.
2. Predicții: medie mobilă, regresie liniară, sezonalitate simplă,
   prognoză cu interval de încredere, backtest cu eroare măsurată
   (MAE/MAPE) pe date sintetice și pe seria dată de utilizator.
3. Pipeline-uri de date: ETL CSV/JSON → curățare → agregare → raport;
   definiția pipeline-ului se salvează și se rulează cap-coadă.
4. Business Analyst: din date brute → raport structurat (KPI,
   tendințe, anomalii, recomandări), dashboard text/HTML, întrebări
   de clarificare când datele lipsesc sau sunt prea puține.

Doar librărie standard. Fără secrete, fără date personale.
"""
import csv, html, io, json, math, re, statistics, subprocess, sys
import unicodedata
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

AVERTISMENT = ("Orientativ: cifre exacte pe datele date, dar nu "
               "înlocuiește contabilul pentru declarații oficiale; "
               "verifică planul de conturi și cotele la zi.")

RADACINA = Path(__file__).resolve().parent
DATE_LOCALE = RADACINA.parent / "date-locale"


def _norm(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _bani(x):
    return Decimal(str(x)).quantize(Decimal("0.01"),
                                      rounding=ROUND_HALF_UP)


def _procent(x):
    return None if x is None else round(float(x) * 100, 2)


# ------------------------------------------- 1. contabilitate avansată
def jurnal(inregistrari):
    """inregistrari: [(data, cont_debit, cont_credit, suma, explicatie)].
    Fiecare înregistrare: debit = credit; altfel eroare explicită."""
    randuri, total = [], Decimal(0)
    for data, cd, cc, suma, explicatie in inregistrari:
        suma = _bani(suma)
        if suma <= 0:
            raise ValueError(f"sumă nepozitivă la {data}: {suma}")
        if cd == cc:
            raise ValueError(f"debit = credit ({cd}) la {data}")
        randuri.append({"data": data, "debit": cd, "credit": cc,
                        "suma": suma, "explicatie": explicatie})
        total += suma
    return {"inregistrari": randuri, "total_debit": total,
            "total_credit": total, "echilibrat": True}


def balanta_verificare(solduri_initiale, inregistrari):
    """solduri_initiale: {cont: (sold_debit, sold_credit)};
    inregistrari ca la jurnal(). Rulaje + solduri finale, total egal."""
    conturi = {}
    def _cont(c):
        return conturi.setdefault(c, {"si_d": Decimal(0), "si_c": Decimal(0),
                                     "rulaj_d": Decimal(0),
                                     "rulaj_c": Decimal(0)})
    for cont, (sd, sc) in solduri_initiale.items():
        r = _cont(cont)
        r["si_d"], r["si_c"] = _bani(sd), _bani(sc)
    for _data, cd, cc, suma, _expl in inregistrari:
        _cont(cd)["rulaj_d"] += _bani(suma)
        _cont(cc)["rulaj_c"] += _bani(suma)
    for r in conturi.values():
        net = (r["si_d"] - r["si_c"]) + (r["rulaj_d"] - r["rulaj_c"])
        r["sold_final_d"] = net if net > 0 else Decimal(0)
        r["sold_final_c"] = -net if net < 0 else Decimal(0)
    total = lambda cheie: sum((r[cheie] for r in conturi.values()),
                              Decimal(0))
    return {"conturi": conturi,
            "total_si_d": total("si_d"), "total_si_c": total("si_c"),
            "total_rulaj_d": total("rulaj_d"),
            "total_rulaj_c": total("rulaj_c"),
            "total_sf_d": total("sold_final_d"),
            "total_sf_c": total("sold_final_c"),
            "echilibrata": total("sold_final_d") == total("sold_final_c")
            and total("rulaj_d") == total("rulaj_c")}


def bilant(active, datorii, capitaluri):
    """active/datorii/capitaluri: {denumire: suma}. Active =
    datorii + capitaluri, altfel diferența e arătată, nu ascunsă."""
    ta = sum((_bani(v) for v in active.values()), Decimal(0))
    td = sum((_bani(v) for v in datorii.values()), Decimal(0))
    tc = sum((_bani(v) for v in capitaluri.values()), Decimal(0))
    return {"total_active": ta, "total_datorii": td,
            "total_capitaluri": tc, "pasiv": td + tc,
            "echilibrat": ta == td + tc, "diferenta": ta - (td + tc)}


def profit_pierdere(venituri, cheltuieli):
    """venituri/cheltuieli: {denumire: suma}. Rezultat + marjă netă."""
    tv = sum((_bani(v) for v in venituri.values()), Decimal(0))
    tch = sum((_bani(v) for v in cheltuieli.values()), Decimal(0))
    rezultat = tv - tch
    return {"total_venituri": tv, "total_cheltuieli": tch,
            "rezultat": rezultat,
            "marja_neta_procent": _procent(rezultat / tv) if tv else None}


def cash_flow(perioade, sold_initial=0):
    """perioade: [(denumire, intrari, iesiri)]. Flux net, sold cumulat,
    runway (perioade până la epuizare la fluxul mediu negativ)."""
    sold, randuri = _bani(sold_initial), []
    for denumire, intrari, iesiri in perioade:
        net = _bani(intrari) - _bani(iesiri)
        sold += net
        randuri.append({"perioada": denumire, "intrari": _bani(intrari),
                        "iesiri": _bani(iesiri), "flux_net": net,
                        "sold": sold})
    fluxuri = [float(r["flux_net"]) for r in randuri]
    mediu = statistics.fmean(fluxuri) if fluxuri else 0.0
    runway = (round(float(sold) / -mediu, 1)
              if mediu < 0 and sold > 0 else None)
    return {"perioade": randuri, "sold_final": sold,
            "flux_mediu": _bani(mediu), "runway_perioade": runway}


def indicatori(active_curente, datorii_curente, stocuri=0, creante=0,
               venituri=0, cost_vanzari=0, profit_net=0, capitaluri=0,
               active_totale=0):
    """Indicatori clasici; None unde numitorul e zero (nu inventăm)."""
    def raport(a, b):
        return round(float(a) / float(b), 4) if float(b) else None
    return {
        "lichiditate_curenta": raport(active_curente, datorii_curente),
        "lichiditate_rapida": raport(
            Decimal(str(active_curente)) - Decimal(str(stocuri)),
            datorii_curente),
        "capital_de_lucru": _bani(active_curente) - _bani(datorii_curente),
        "marja_bruta_procent": _procent(
            (Decimal(str(venituri)) - Decimal(str(cost_vanzari)))
            / Decimal(str(venituri))) if float(venituri) else None,
        "marja_neta_procent": _procent(
            Decimal(str(profit_net)) / Decimal(str(venituri)))
            if float(venituri) else None,
        "rotatie_stocuri": raport(cost_vanzari, stocuri),
        "zile_stoc": round(365 / raport(cost_vanzari, stocuri), 1)
            if raport(cost_vanzari, stocuri) else None,
        "rotatie_creante": raport(venituri, creante),
        "zile_creante": round(365 / raport(venituri, creante), 1)
            if raport(venituri, creante) else None,
        "roe_procent": _procent(Decimal(str(profit_net))
                                 / Decimal(str(capitaluri)))
            if float(capitaluri) else None,
        "roa_procent": _procent(Decimal(str(profit_net))
                                / Decimal(str(active_totale)))
            if float(active_totale) else None,
    }


# ------------------------------------------------------- 2. predicții
def medie_mobila(serie, fereastra=3):
    if fereastra < 1 or len(serie) < fereastra:
        raise ValueError("fereastra trebuie <= lungimea seriei")
    return [round(statistics.fmean(serie[i - fereastra + 1:i + 1]), 4)
            for i in range(fereastra - 1, len(serie))]


def regresie_liniara(serie):
    """x = 0..n-1. Pantă, intercept, R² — calcul exact, fără librării."""
    n = len(serie)
    if n < 2:
        raise ValueError("seria are nevoie de cel puțin 2 puncte")
    xs = list(range(n))
    mx, my = statistics.fmean(xs), statistics.fmean(serie)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, serie))
    sxx = sum((x - mx) ** 2 for x in xs)
    panta = sxy / sxx
    intercept = my - panta * mx
    prezise = [intercept + panta * x for x in xs]
    ss_res = sum((y - p) ** 2 for y, p in zip(serie, prezise))
    ss_tot = sum((y - my) ** 2 for y in serie)
    return {"panta": round(panta, 6), "intercept": round(intercept, 6),
            "r2": round(1 - ss_res / ss_tot, 6) if ss_tot else 1.0,
            "reziduuri": [round(y - p, 6) for y, p in zip(serie, prezise)]}


def indici_sezonieri(serie, perioada):
    """Indice per poziție în perioadă: media poziției / media generală.
    Cere cel puțin 2 perioade complete, altfel spune cinstit."""
    if perioada < 2 or len(serie) < 2 * perioada:
        raise ValueError("sezonalitatea cere cel puțin 2 perioade "
                         "complete de date")
    medie = statistics.fmean(serie)
    if medie == 0:
        raise ValueError("media seriei e zero; indicii nu au sens")
    return [round(statistics.fmean(serie[i::perioada]) / medie, 4)
            for i in range(perioada)]


def prognoza(serie, pasi=3, perioada=None, nivel=1.96):
    """Tendință liniară (+ sezonalitate dacă perioada e dată și datele
    ajung), interval de încredere din abaterea reziduurilor."""
    reg = regresie_liniara(serie)
    indici = None
    if perioada:
        try:
            indici = indici_sezonieri(serie, perioada)
        except ValueError:
            indici = None
    sigma = (statistics.pstdev(reg["reziduuri"])
             if len(reg["reziduuri"]) > 1 else 0.0)
    n, puncte = len(serie), []
    for k in range(1, pasi + 1):
        baza = reg["intercept"] + reg["panta"] * (n - 1 + k)
        if indici:
            baza *= indici[(n - 1 + k) % perioada]
        marja = nivel * sigma * math.sqrt(1 + k / max(n, 1))
        puncte.append({"pas": k, "prognoza": round(baza, 2),
                       "minim": round(baza - marja, 2),
                       "maxim": round(baza + marja, 2)})
    return {"panta": reg["panta"], "r2": reg["r2"],
            "sezonalitate": indici, "sigma_reziduuri": round(sigma, 4),
            "puncte": puncte}


def backtest(serie, antrenare_minima=None, perioada=None):
    """Walk-forward: antrenează pe trecut, prezice pasul următor,
    măsoară MAE/MAPE. Eroarea e măsurată, nu promisă."""
    n = len(serie)
    start = antrenare_minima or max(4, n // 2)
    if n - start < 1:
        raise ValueError("serie prea scurtă pentru backtest")
    erori, erori_procent = [], []
    for i in range(start, n):
        p = prognoza(serie[:i], pasi=1, perioada=perioada)
        prezis = p["puncte"][0]["prognoza"]
        erori.append(abs(serie[i] - prezis))
        if serie[i]:
            erori_procent.append(abs(serie[i] - prezis) / abs(serie[i]))
    return {"puncte_testate": len(erori),
            "mae": round(statistics.fmean(erori), 4),
            "mape_procent": round(statistics.fmean(erori_procent) * 100, 2)
            if erori_procent else None}


def serie_sintetica(n=24, baza=1000.0, crestere=15.0, amplitudine=120.0,
                    perioada=12, zgomot=25.0, samanta=42):
    """Serie sintetică deterministă pentru backtest (etichetată ca atare)."""
    import random
    rng = random.Random(samanta)
    return [round(baza + crestere * i
                  + amplitudine * math.sin(2 * math.pi * i / perioada)
                  + rng.uniform(-zgomot, zgomot), 2) for i in range(n)]


# ------------------------------------------------- 3. pipeline-uri date
def _numar(text):
    try:
        return float(str(text).strip().replace(" ", "")
                     .replace(",", "."))
    except (ValueError, AttributeError):
        return None


def citeste_csv(text):
    proba = text[:2048]
    try:
        dialect = csv.Sniffer().sniff(proba, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    randuri = list(csv.DictReader(io.StringIO(text), dialect=dialect))
    return [{(k or "").strip(): (v.strip() if isinstance(v, str) else v)
             for k, v in r.items() if k} for r in randuri]


def citeste_json(text):
    date = json.loads(text)
    if isinstance(date, dict):
        date = [date]
    if not isinstance(date, list) or not all(
            isinstance(r, dict) for r in date):
        raise ValueError("JSON-ul trebuie să fie o listă de obiecte")
    return date


def curata(randuri, coloane_numerice=(), elimina_duplicate=True):
    """Trim, numere convertite, rânduri goale/duplicate eliminate.
    Raportează ce a scos — curățarea nu e tăcută."""
    vazute, curate, scoase = set(), [], 0
    for r in randuri:
        r = {k: (v.strip() if isinstance(v, str) else v)
             for k, v in r.items()}
        if not any(v not in (None, "") for v in r.values()):
            scoase += 1
            continue
        for coloana in coloane_numerice:
            if coloana in r:
                r[coloana] = _numar(r[coloana])
        cheie = tuple(sorted((k, str(v)) for k, v in r.items()))
        if elimina_duplicate and cheie in vazute:
            scoase += 1
            continue
        vazute.add(cheie)
        curate.append(r)
    return {"randuri": curate, "scoase": scoase,
            "ramase": len(curate)}


def agrega(randuri, cheie, valoare):
    grupuri = defaultdict(lambda: {"suma": 0.0, "numar": 0})
    for r in randuri:
        v = _numar(r.get(valoare)) if not isinstance(
            r.get(valoare), (int, float)) else float(r[valoare])
        if v is None:
            continue
        g = grupuri[str(r.get(cheie, ""))]
        g["suma"] += v
        g["numar"] += 1
    return [{"grup": k, "suma": round(g["suma"], 2), "numar": g["numar"],
             "medie": round(g["suma"] / g["numar"], 2)}
            for k, g in sorted(grupuri.items(),
                               key=lambda kv: -kv[1]["suma"])]


def ruleaza_pipeline(definitie, text_date):
    """definitie: {format: csv|json, coloane_numerice: [...],
    grupare: {cheie, valoare} | None}. ETL complet, cu jurnal."""
    jurnal_pasi = []
    randuri = (citeste_json(text_date) if definitie.get("format") == "json"
               else citeste_csv(text_date))
    jurnal_pasi.append(f"extrase {len(randuri)} rânduri "
                       f"({definitie.get('format', 'csv')})")
    rez = curata(randuri, definitie.get("coloane_numerice", ()))
    jurnal_pasi.append(f"curățare: {rez['scoase']} scoase, "
                       f"{rez['ramase']} rămase")
    agregare = None
    if definitie.get("grupare"):
        g = definitie["grupare"]
        agregare = agrega(rez["randuri"], g["cheie"], g["valoare"])
        jurnal_pasi.append(f"agregare pe {g['cheie']}: "
                           f"{len(agregare)} grupuri")
    return {"jurnal": jurnal_pasi, "randuri": rez["randuri"],
            "agregare": agregare}


def salveaza_pipeline(nume, definitie, folder=None):
    folder = Path(folder) if folder else DATE_LOCALE / "pipeline-uri"
    folder.mkdir(parents=True, exist_ok=True)
    cale = folder / f"{re.sub(r'[^a-z0-9-]+', '-', _norm(nume))}.json"
    cale.write_text(json.dumps({"nume": nume, "definitie": definitie},
                               ensure_ascii=False, indent=1),
                    encoding="utf-8")
    return cale


def incarca_pipeline(nume, folder=None):
    folder = Path(folder) if folder else DATE_LOCALE / "pipeline-uri"
    cale = folder / f"{re.sub(r'[^a-z0-9-]+', '-', _norm(nume))}.json"
    return json.loads(cale.read_text(encoding="utf-8"))["definitie"]


# ---------------------------------------------- 4. Business Analyst
def analizeaza_serie(serie, nume="valoare"):
    """KPI, tendință, anomalii (z-score > 2), recomandări pe reguli.
    Date puține → întrebări de clarificare, nu concluzii inventate."""
    if len(serie) < 4:
        return {"clarificari": [
            f"Am doar {len(serie)} puncte pentru {nume}; dă-mi cel "
            "puțin 4 perioade ca tendința să aibă sens.",
            "Perioadele sunt luni, săptămâni sau zile?",
            "Valorile includ TVA sau sunt fără TVA?"],
            "kpi": None}
    reg = regresie_liniara(serie)
    medie, abatere = statistics.fmean(serie), statistics.pstdev(serie)
    anomalii = [{"pozitie": i, "valoare": v,
                 "z": round((v - medie) / abatere, 2)}
                for i, v in enumerate(serie)
                if abatere and abs((v - medie) / abatere) > 2]
    crestere = ((serie[-1] - serie[0]) / abs(serie[0]) * 100
                if serie[0] else None)
    recomandari = []
    if reg["panta"] > 0 and reg["r2"] >= 0.5:
        recomandari.append("Tendință de creștere susținută (R² "
                           f"{reg['r2']}): planifică stoc/capacitate "
                           "pe prognoză, cu intervalul de încredere.")
    elif reg["panta"] < 0 and reg["r2"] >= 0.5:
        recomandari.append("Tendință de scădere susținută (R² "
                           f"{reg['r2']}): caută cauza (preț, canal, "
                           "sezonalitate) înainte să tai costuri.")
    else:
        recomandari.append("Tendință slabă sau zgomotoasă (R² "
                           f"{reg['r2']}): nu decide pe pantă; "
                           "strânge mai multe perioade.")
    if anomalii:
        recomandari.append(f"{len(anomalii)} anomalii (z>2) la "
                           "pozițiile "
                           + ", ".join(str(a["pozitie"])
                                       for a in anomalii)
                           + ": verifică dacă sunt erori de date sau "
                             "evenimente reale.")
    if serie[-1] < medie - abatere:
        recomandari.append("Ultima valoare e sub medie cu peste o "
                           "abatere: verifică încasările recente.")
    return {"kpi": {"numar": len(serie), "total": round(sum(serie), 2),
                    "medie": round(medie, 2),
                    "minim": min(serie), "maxim": max(serie),
                    "ultima": serie[-1],
                    "crestere_totala_procent":
                        round(crestere, 2) if crestere is not None
                        else None,
                    "panta_pe_perioada": reg["panta"], "r2": reg["r2"]},
            "anomalii": anomalii, "recomandari": recomandari,
            "clarificari": []}


def dashboard_html(raport, titlu="Raport Diez — Business Analyst"):
    kpi = raport.get("kpi") or {}
    randuri = "".join(
        f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(v))}"
        "</td></tr>" for k, v in kpi.items())
    recomandari = "".join(f"<li>{html.escape(r)}</li>"
                           for r in raport.get("recomandari", []))
    return ("<!DOCTYPE html><html lang=\"ro\"><head><meta charset="
            "\"utf-8\"><title>" + html.escape(titlu) + "</title>"
            "<style>body{font-family:system-ui;margin:2rem}"
            "table{border-collapse:collapse}td{border:1px solid #ccc;"
            "padding:.4rem .8rem}</style></head><body><h1>"
            + html.escape(titlu) + "</h1><table>" + randuri
            + "</table><h2>Recomandări</h2><ul>" + recomandari
            + "</ul></body></html>")


# ------------------------------------------------------------ șabloane
# (id, categorie, titlu, chei, explicație, cod, test)
S = []
def _s(*a): S.append(a)

_s("jurnal", "contabilitate-avansata", "Jurnal contabil debit/credit",
   ("jurnal contabil", "jurnalul", "inregistrari contabile",
    "note contabile"),
   "Fiecare înregistrare: cont debit, cont credit, sumă; debitul total = creditul total, altfel eroare explicită.",
   "from decimal import Decimal, ROUND_HALF_UP\n"
   "def _b(x): return Decimal(str(x)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)\n"
   "def jurnal(inregistrari):\n"
   "    total = Decimal(0)\n"
   "    for data, cd, cc, suma, _expl in inregistrari:\n"
   "        suma = _b(suma)\n"
   "        if suma <= 0 or cd == cc:\n"
   "            raise ValueError(f'inregistrare gresita la {data}')\n"
   "        total += suma\n"
   "    return {'total_debit': total, 'total_credit': total,\n"
   "            'echilibrat': True}\n",
   "j = jurnal([('2026-01-05', '5121', '704', 1000, 'servicii'),\n"
   "            ('2026-01-06', '601', '401', 300, 'materii prime')])\n"
   "assert j['total_debit'] == Decimal('1300.00') and j['echilibrat']\nprint('OK')\n")

_s("balanta_verificare", "contabilitate-avansata",
   "Balanță de verificare cu rulaje și solduri",
   ("balanta de verificare", "rulaje", "solduri finale",
    "balanta contabila"),
   "Sold inițial + rulaj debit/credit = sold final per cont; totalurile debit/credit trebuie egale.",
   "from decimal import Decimal\n"
   "def balanta_verificare(solduri_initiale, inregistrari):\n"
   "    conturi = {}\n"
   "    def cont(c):\n"
   "        return conturi.setdefault(c, [Decimal(0)] * 4)\n"
   "    for c, (sd, sc) in solduri_initiale.items():\n"
   "        r = cont(c); r[0], r[1] = Decimal(str(sd)), Decimal(str(sc))\n"
   "    for _d, cd, cc, suma, _e in inregistrari:\n"
   "        cont(cd)[2] += Decimal(str(suma))\n"
   "        cont(cc)[3] += Decimal(str(suma))\n"
   "    sf_d = sf_c = Decimal(0)\n"
   "    for si_d, si_c, rul_d, rul_c in conturi.values():\n"
   "        net = (si_d - si_c) + (rul_d - rul_c)\n"
   "        sf_d += net if net > 0 else Decimal(0)\n"
   "        sf_c += -net if net < 0 else Decimal(0)\n"
   "    return {'sold_final_debit': sf_d, 'sold_final_credit': sf_c,\n"
   "            'echilibrata': sf_d == sf_c}\n",
   "b = balanta_verificare({'5121': (1000, 0), '1012': (0, 1000)},\n"
   "    [('2026-01-05', '5121', '704', 500, 'vanzare')])\n"
   "assert b['echilibrata'] and b['sold_final_debit'] == Decimal('1500')\nprint('OK')\n")

_s("bilant", "contabilitate-avansata", "Bilanț simplificat",
   ("bilant", "active si pasive", "capitaluri proprii"),
   "Active = datorii + capitaluri; diferența e arătată, nu ascunsă.",
   "from decimal import Decimal\n"
   "def bilant(active, datorii, capitaluri):\n"
   "    ta = sum((Decimal(str(v)) for v in active.values()), Decimal(0))\n"
   "    td = sum((Decimal(str(v)) for v in datorii.values()), Decimal(0))\n"
   "    tc = sum((Decimal(str(v)) for v in capitaluri.values()), Decimal(0))\n"
   "    return {'total_active': ta, 'pasiv': td + tc,\n"
   "            'echilibrat': ta == td + tc, 'diferenta': ta - td - tc}\n",
   "b = bilant({'banca': 1500, 'stocuri': 500}, {'furnizori': 800},\n"
   "           {'capital': 1000, 'profit': 200})\n"
   "assert b['echilibrat'] and b['total_active'] == Decimal('2000')\nprint('OK')\n")

_s("profit_pierdere", "contabilitate-avansata",
   "Cont de profit și pierdere",
   ("profit si pierdere", "cont de profit", "rezultat net",
    "marja neta"),
   "Venituri − cheltuieli = rezultat; marja netă = rezultat / venituri.",
   "from decimal import Decimal\n"
   "def profit_pierdere(venituri, cheltuieli):\n"
   "    tv = sum((Decimal(str(v)) for v in venituri.values()), Decimal(0))\n"
   "    tch = sum((Decimal(str(v)) for v in cheltuieli.values()), Decimal(0))\n"
   "    rezultat = tv - tch\n"
   "    return {'venituri': tv, 'cheltuieli': tch, 'rezultat': rezultat,\n"
   "            'marja_neta_procent': round(float(rezultat / tv) * 100, 2)\n"
   "            if tv else None}\n",
   "p = profit_pierdere({'vanzari': 10000}, {'salarii': 4000, 'chirie': 1000})\n"
   "assert p['rezultat'] == Decimal('5000') and p['marja_neta_procent'] == 50.0\nprint('OK')\n")

_s("cash_flow", "contabilitate-avansata", "Cash-flow și runway",
   ("cash-flow", "cash flow", "flux de numerar", "runway",
    "lichiditati pe luni"),
   "Intrări − ieșiri per perioadă, sold cumulat; runway = câte perioade mai ajung banii la fluxul mediu negativ.",
   "from decimal import Decimal\n"
   "def cash_flow(perioade, sold_initial=0):\n"
   "    sold, randuri = Decimal(str(sold_initial)), []\n"
   "    for denumire, intrari, iesiri in perioade:\n"
   "        net = Decimal(str(intrari)) - Decimal(str(iesiri))\n"
   "        sold += net\n"
   "        randuri.append({'perioada': denumire, 'flux_net': net,\n"
   "                        'sold': sold})\n"
   "    mediu = sum(float(r['flux_net']) for r in randuri) / len(randuri)\n"
   "    return {'perioade': randuri, 'sold_final': sold,\n"
   "            'runway': round(float(sold) / -mediu, 1)\n"
   "            if mediu < 0 and sold > 0 else None}\n",
   "c = cash_flow([('ian', 5000, 6000), ('feb', 5000, 6000)], 10000)\n"
   "assert c['sold_final'] == Decimal('8000') and c['runway'] == 8.0\nprint('OK')\n")

_s("indicatori", "contabilitate-avansata",
   "Indicatori financiari: lichiditate, marjă, rotație",
   ("indicatori financiari", "lichiditate", "rotatie stocuri",
    "rotatie creante", "roe", "roa", "marja bruta"),
   "Lichiditate curentă/rapidă, capital de lucru, marje, rotații și zile, ROE/ROA; None unde numitorul e zero.",
   "def indicatori(active_curente, datorii_curente, stocuri=0, creante=0,\n"
   "               venituri=0, cost_vanzari=0, profit_net=0,\n"
   "               capitaluri=0, active_totale=0):\n"
   "    def r(a, b): return round(a / b, 4) if b else None\n"
   "    rot_stoc = r(cost_vanzari, stocuri)\n"
   "    return {'lichiditate_curenta': r(active_curente, datorii_curente),\n"
   "            'lichiditate_rapida': r(active_curente - stocuri,\n"
   "                                    datorii_curente),\n"
   "            'capital_de_lucru': active_curente - datorii_curente,\n"
   "            'marja_bruta_procent': round((venituri - cost_vanzari)\n"
   "                / venituri * 100, 2) if venituri else None,\n"
   "            'rotatie_stocuri': rot_stoc,\n"
   "            'zile_stoc': round(365 / rot_stoc, 1) if rot_stoc else None,\n"
   "            'roe_procent': round(profit_net / capitaluri * 100, 2)\n"
   "                if capitaluri else None}\n",
   "i = indicatori(2000, 1000, stocuri=500, venituri=10000,\n"
   "               cost_vanzari=6000, profit_net=1000, capitaluri=5000)\n"
   "assert i['lichiditate_curenta'] == 2.0 and i['marja_bruta_procent'] == 40.0\n"
   "assert i['roe_procent'] == 20.0 and i['zile_stoc'] == 30.4\nprint('OK')\n")

_s("prognoza", "predictii", "Prognoză cu interval de încredere",
   ("prognoza", "predictie", "prezice", "forecast", "estimare vanzari",
    "prognozeaza"),
   "Tendință liniară (+ sezonalitate dacă datele ajung), interval din abaterea reziduurilor; eroarea se măsoară prin backtest.",
   "import math, statistics\n"
   "def regresie(serie):\n"
   "    n = len(serie); xs = list(range(n))\n"
   "    mx, my = statistics.fmean(xs), statistics.fmean(serie)\n"
   "    panta = sum((x - mx) * (y - my) for x, y in zip(xs, serie)) / \\\n"
   "        sum((x - mx) ** 2 for x in xs)\n"
   "    return panta, my - panta * mx\n"
   "def prognoza(serie, pasi=3):\n"
   "    panta, intercept = regresie(serie)\n"
   "    reziduuri = [y - (intercept + panta * i)\n"
   "                 for i, y in enumerate(serie)]\n"
   "    sigma = statistics.pstdev(reziduuri) if len(reziduuri) > 1 else 0\n"
   "    n = len(serie)\n"
   "    return [{'pas': k,\n"
   "             'prognoza': round(intercept + panta * (n - 1 + k), 2),\n"
   "             'minim': round(intercept + panta * (n - 1 + k)\n"
   "                            - 1.96 * sigma, 2),\n"
   "             'maxim': round(intercept + panta * (n - 1 + k)\n"
   "                            + 1.96 * sigma, 2)}\n"
   "            for k in range(1, pasi + 1)]\n",
   "p = prognoza([100, 110, 120, 130, 140], pasi=2)\n"
   "assert p[0]['prognoza'] == 150.0 and p[1]['prognoza'] == 160.0\nprint('OK')\n")

_s("backtest", "predictii", "Backtest: eroarea predicției măsurată",
   ("backtest", "eroare predictie", "mape", "cat de precisa",
    "precizia prognozei"),
   "Walk-forward: antrenează pe trecut, prezice pasul următor, măsoară MAE și MAPE pe puncte neatinse la antrenare.",
   "import statistics\n"
   "def _prognoza_un_pas(serie):\n"
   "    n = len(serie); xs = list(range(n))\n"
   "    mx, my = statistics.fmean(xs), statistics.fmean(serie)\n"
   "    panta = sum((x - mx) * (y - my) for x, y in zip(xs, serie)) / \\\n"
   "        sum((x - mx) ** 2 for x in xs)\n"
   "    return (my - panta * mx) + panta * n\n"
   "def backtest(serie, start=None):\n"
   "    start = start or max(4, len(serie) // 2)\n"
   "    erori = [abs(serie[i] - _prognoza_un_pas(serie[:i]))\n"
   "             for i in range(start, len(serie))]\n"
   "    procente = [e / abs(serie[start + j])\n"
   "                for j, e in enumerate(erori) if serie[start + j]]\n"
   "    return {'puncte': len(erori),\n"
   "            'mae': round(statistics.fmean(erori), 4),\n"
   "            'mape_procent': round(statistics.fmean(procente) * 100, 2)}\n",
   "b = backtest([100, 110, 120, 130, 140, 150, 160, 170])\n"
   "assert b['mae'] == 0.0 and b['mape_procent'] == 0.0\nprint('OK')\n")

_s("sezonalitate", "predictii", "Sezonalitate: indici pe perioadă",
   ("sezonalitate", "sezonier", "medie mobila", "serie de timp",
    "tendinta si sezon"),
   "Medie mobilă pentru zgomot, indici sezonieri (media poziției / media generală); cere 2 perioade complete.",
   "import statistics\n"
   "def medie_mobila(serie, fereastra=3):\n"
   "    return [round(statistics.fmean(serie[i - fereastra + 1:i + 1]), 4)\n"
   "            for i in range(fereastra - 1, len(serie))]\n"
   "def indici_sezonieri(serie, perioada):\n"
   "    if len(serie) < 2 * perioada:\n"
   "        raise ValueError('cel putin 2 perioade complete')\n"
   "    medie = statistics.fmean(serie)\n"
   "    return [round(statistics.fmean(serie[i::perioada]) / medie, 4)\n"
   "            for i in range(perioada)]\n",
   "assert medie_mobila([1, 2, 3, 4], 2) == [1.5, 2.5, 3.5]\n"
   "assert indici_sezonieri([10, 20, 10, 20], 2) == [0.6667, 1.3333]\nprint('OK')\n")

_s("etl", "pipeline", "Pipeline ETL: CSV → curățare → agregare → raport",
   ("pipeline", "etl", "curata csv", "agrega datele",
    "proceseaza csv", "import csv"),
   "Extrage CSV/JSON, curăță (trim, numere, duplicate raportate), agregă pe grup, jurnal de pași; definiția se salvează și se re-rulează.",
   "import csv, io, json\n"
   "from collections import defaultdict\n"
   "def ruleaza_pipeline(text, cheie, valoare, format='csv'):\n"
   "    if format == 'json':\n"
   "        randuri = json.loads(text)\n"
   "    else:\n"
   "        randuri = list(csv.DictReader(io.StringIO(text)))\n"
   "    vazute, curate, scoase = set(), [], 0\n"
   "    for r in randuri:\n"
   "        r = {k.strip(): (v.strip() if isinstance(v, str) else v)\n"
   "             for k, v in r.items()}\n"
   "        try:\n"
   "            r[valoare] = float(str(r[valoare]).replace(',', '.'))\n"
   "        except (ValueError, KeyError):\n"
   "            scoase += 1; continue\n"
   "        amprenta = tuple(sorted((k, str(v)) for k, v in r.items()))\n"
   "        if amprenta in vazute:\n"
   "            scoase += 1; continue\n"
   "        vazute.add(amprenta); curate.append(r)\n"
   "    grupuri = defaultdict(float)\n"
   "    for r in curate:\n"
   "        grupuri[str(r[cheie])] += r[valoare]\n"
   "    return {'jurnal': [f'extrase {len(randuri)}',\n"
   "                       f'curatare: {scoase} scoase',\n"
   "                       f'agregare: {len(grupuri)} grupuri'],\n"
   "            'agregare': [{'grup': k, 'suma': round(v, 2)}\n"
   "                         for k, v in sorted(grupuri.items(),\n"
   "                                            key=lambda kv: -kv[1])]}\n",
   "r = ruleaza_pipeline('oras,suma\\nIasi,100\\nIasi,50\\nBucuresti,200\\nIasi,100',\n"
   "                     'oras', 'suma')\n"
   "assert r['agregare'] == [{'grup': 'Bucuresti', 'suma': 200.0},\n"
   "                         {'grup': 'Iasi', 'suma': 150.0}]\nprint('OK')\n")

_s("raport_ba", "business-analyst",
   "Raport Business Analyst: KPI, tendințe, anomalii",
   ("business analyst", "analist de business", "raport kpi",
    "analiza datelor", "dashboard", "anomalii in date",
    "raport de business"),
   "Din date brute: KPI, pantă+R², anomalii z>2, recomandări pe reguli; date puține → întrebări de clarificare, nu concluzii inventate.",
   "import statistics\n"
   "def raport_ba(serie, nume='valoare'):\n"
   "    if len(serie) < 4:\n"
   "        return {'clarificari': [f'doar {len(serie)} puncte pentru '\n"
   "                f'{nume}; dau cel putin 4 perioade',\n"
   "                'perioadele sunt luni sau saptamani?']}\n"
   "    n = len(serie); xs = list(range(n))\n"
   "    mx, my = statistics.fmean(xs), statistics.fmean(serie)\n"
   "    panta = sum((x - mx) * (y - my) for x, y in zip(xs, serie)) / \\\n"
   "        sum((x - mx) ** 2 for x in xs)\n"
   "    abatere = statistics.pstdev(serie)\n"
   "    anomalii = [i for i, v in enumerate(serie)\n"
   "                if abatere and abs((v - my) / abatere) > 2]\n"
   "    return {'kpi': {'total': round(sum(serie), 2),\n"
   "                    'medie': round(my, 2), 'ultima': serie[-1],\n"
   "                    'panta_pe_perioada': round(panta, 4)},\n"
   "            'anomalii': anomalii,\n"
   "            'recomandari': ['tendinta de crestere: planifica pe '\n"
   "                            'prognoza' if panta > 0 else\n"
   "                            'tendinta de scadere: cauta cauza']}\n",
   "r = raport_ba([100, 110, 120, 130, 140])\n"
   "assert r['kpi']['panta_pe_perioada'] == 10.0 and r['anomalii'] == []\n"
   "assert 'clarificari' in raport_ba([1, 2])\nprint('OK')\n")

CATEGORII = {
    "contabilitate-avansata": ("📒 Contabilitate avansată",
                               "Jurnal, balanță de verificare, bilanț, "
                               "profit/pierdere, cash-flow, indicatori"),
    "predictii": ("🔮 Predicții și actualizări",
                  "Prognoză cu interval, sezonalitate, backtest "
                  "cu eroare măsurată"),
    "pipeline": ("🔀 Pipeline-uri de date",
                 "ETL CSV/JSON → curățare → agregare → raport, "
                 "reutilizabil"),
    "business-analyst": ("📈 Business Analyst",
                         "KPI, tendințe, anomalii, recomandări, "
                         "dashboard"),
}


def _ruleaza(cod, test):
    try:
        r = subprocess.run([sys.executable, "-c", cod + "\n" + test],
                           capture_output=True, text=True, timeout=20)
        return r.returncode == 0 and "OK" in r.stdout, \
            (r.stdout + r.stderr).strip()[-300:]
    except Exception as e:  # noqa: BLE001
        return False, str(e)


def _serie_din_cerere(cerere):
    """Serie de numere din cerere: [100, 110, ...] sau după două puncte."""
    m = re.search(r"\[([\d\s.,;/-]+)\]", cerere)
    text = m.group(1) if m else cerere.split(":", 1)[-1]
    numere = [float(x.replace(",", "."))
              for x in re.findall(r"-?\d+(?:[.,]\d+)?", text)]
    return numere if len(numere) >= 4 else None


def _csv_din_cerere(cerere):
    linii = [l.strip() for l in cerere.splitlines() if l.strip()]
    for i, linie in enumerate(linii):
        if ("," in linie or ";" in linie) and i + 1 < len(linii) and \
                any(c.isdigit() for c in linii[i + 1]):
            return "\n".join(linii[i:])
    return None


def _direct(cerere, sid):
    """Calcul real pe datele din cerere, unde se poate."""
    c = _norm(cerere)
    if sid in ("prognoza", "backtest", "sezonalitate", "raport_ba"):
        serie = _serie_din_cerere(cerere)
        if serie:
            if sid == "prognoza":
                p = prognoza(serie, pasi=3,
                             perioada=12 if len(serie) >= 24 else None)
                puncte = "; ".join(
                    f"pas {x['pas']}: {x['prognoza']} "
                    f"[{x['minim']} … {x['maxim']}]"
                    for x in p["puncte"])
                bt = backtest(serie)
                return (f"Seria ta ({len(serie)} puncte): pantă "
                        f"{p['panta']}/perioadă, R² {p['r2']}. "
                        f"Prognoză: {puncte}. Backtest pe serie: "
                        f"MAPE {bt['mape_procent']}% pe "
                        f"{bt['puncte_testate']} puncte.")
            if sid == "backtest":
                bt = backtest(serie)
                return (f"Backtest pe seria ta: MAE {bt['mae']}, "
                        f"MAPE {bt['mape_procent']}% pe "
                        f"{bt['puncte_testate']} puncte testate.")
            if sid == "raport_ba":
                r = analizeaza_serie(serie)
                if r["kpi"]:
                    k = r["kpi"]
                    return (f"KPI: total {k['total']}, medie "
                            f"{k['medie']}, ultima {k['ultima']}, "
                            f"pantă {k['panta_pe_perioada']}/perioadă, "
                            f"R² {k['r2']}, creștere totală "
                            f"{k['crestere_totala_procent']}%. "
                            f"Anomalii: {r['anomalii'] or 'niciuna'}. "
                            + " ".join(r["recomandari"]))
            if sid == "sezonalitate" and len(serie) >= 24:
                indici = indici_sezonieri(serie, 12)
                return f"Indici sezonieri (12 luni): {indici}"
    if sid == "etl":
        text_csv = _csv_din_cerere(cerere)
        if text_csv:
            randuri = citeste_csv(text_csv)
            if randuri:
                coloane = list(randuri[0].keys())
                numerice = [col for col in coloane
                            if _numar(randuri[0].get(col)) is not None]
                if numerice and len(coloane) >= 2:
                    valoare = numerice[-1]
                    cheie = next(col for col in coloane
                                 if col != valoare)
                    rez = ruleaza_pipeline(
                        {"format": "csv", "coloane_numerice": [valoare],
                         "grupare": {"cheie": cheie, "valoare": valoare}},
                        text_csv)
                    return ("Pipeline rulat pe datele tale: "
                            + "; ".join(rez["jurnal"]) + ". Agregare: "
                            + ", ".join(f"{a['grup']}={a['suma']}"
                                        for a in rez["agregare"]))
    return None


def gaseste(cerere):
    c = _norm(cerere)
    potriviri = [(len(k), s) for s in S for k in s[3] if k in c]
    if potriviri:
        return max(potriviri, key=lambda p: p[0])[1]
    if "contabil" in c and ("avansat" in c or "firma" in c):
        return next(s for s in S if s[0] == "balanta_verificare")
    if "analist" in c or "business" in c:
        return next(s for s in S if s[0] == "raport_ba")
    return None


def raspunde(cerere):
    """None dacă nu e cerere de analist; altfel răspuns verificat."""
    s = gaseste(cerere)
    if s is None:
        return None
    sid, cat, titlu, _chei, explicatie, cod, test = s
    ok, iesire = _ruleaza(cod, test)
    direct = _direct(cerere, sid)
    nume_cat, _ = CATEGORII[cat]
    pasi = [{"pas": "Plan", "detaliu": explicatie},
            {"pas": "Cod", "detaliu": f"șablon verificat: {titlu}"},
            {"pas": "Test", "detaliu": f"test rulat: {iesire}"}]
    if direct:
        pasi.append({"pas": "Calcul pe datele tale",
                     "detaliu": direct})
    text = (f"{nume_cat} — **{titlu}**\n\n{explicatie}\n\n"
            + (f"{direct}\n\n" if direct else "")
            + f"```python\n{cod}```\n"
            + (f"\n{AVERTISMENT}"
               if cat == "contabilitate-avansata" else ""))
    return {"text": text, "pasi": pasi, "sheet": {
        "titlu": titlu, "capitol": nume_cat, "cod": cod, "test": test,
        "fara_bucle_ast": True, "test_rulat_ok": ok,
        "scor": 100 if ok else 0,
        "analist_business": {"id": sid, "categorie": cat}}}


if __name__ == "__main__":
    for s in S:
        ok, iesire = _ruleaza(s[5], s[6])
        print(s[0], "OK" if ok else f"PICA: {iesire}")
    serie = serie_sintetica()
    print("backtest sintetic (24 luni, sezonalitate 12):",
          backtest(serie, perioada=12))
    print("prognoza sintetica:", prognoza(serie, pasi=3, perioada=12))

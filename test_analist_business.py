#!/usr/bin/env python3
"""Test analist de business Diez: cereri parafrazate (test neatins)
prin API + backtest sintetic măsurat + pipeline salvat/re-rulat.
Scrie rezultate-analist-business.json."""
import json, os, subprocess, sys, tempfile, time, urllib.request

AICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AICI)
import analist_business as ab  # noqa: E402

PORT = 11497
env = dict(os.environ, KRATIMA_PORT=str(PORT),
           KRATIMA_MEMORIE_ACTIVA=tempfile.mkdtemp(prefix="diez-ba-"))
proc = subprocess.Popen(
    [sys.executable, os.path.join(AICI, "fereastra_kratima.py")],
    env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

CERERI = [
    ("jurnal", "scrie jurnalul contabil cu note contabile debit credit",
     "jurnal", None),
    ("balanta_verificare",
     "balanta de verificare cu rulaje si solduri finale pe conturi",
     "balanta_verificare", None),
    ("bilant", "fa un bilant cu active si pasive si capitaluri proprii",
     "bilant", None),
    ("profit", "cont de profit si pierdere cu marja neta",
     "profit_pierdere", None),
    ("cashflow", "flux de numerar cash-flow pe luni si runway",
     "cash_flow", None),
    ("indicatori", "indicatori financiari lichiditate si rotatie stocuri",
     "indicatori", None),
    ("prognoza_serie",
     "prognoza vanzari pentru seria [1000, 1100, 1050, 1200, 1300, "
     "1250, 1400, 1500]", "prognoza", "Backtest"),
    ("backtest_serie",
     "backtest si eroare predictie mape pentru "
     "[100, 110, 120, 130, 140, 150, 160, 170]",
     "backtest", "MAPE 0.0%"),
    ("sezonalitate", "sezonalitate si medie mobila pe serie de timp",
     "sezonalitate", None),
    ("etl_csv",
     "pipeline etl curata csv si agrega datele:\n"
     "oras,suma\nIasi,100\nIasi,50\nBucuresti,200\nIasi,100",
     "etl", "Bucuresti=200"),
    ("raport_ba",
     "raport business analyst kpi anomalii pentru "
     "[500, 520, 510, 540, 560, 555, 590, 610]",
     "raport_ba", "KPI:"),
    # Regresie: specializările vechi și glasul nu se strică.
    ("regresie_tva", "cat TVA platesc la o baza de 2000 lei?",
     None, "420.00"),
    ("regresie_glas2", "cum se compune glasul 2?", None, "glas"),
]


def cere(text):
    corp = json.dumps({"model": "diez-v1.0", "stream": False,
                       "messages": [{"role": "user",
                                     "content": text}]}).encode()
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/v1/chat/completions", data=corp,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


try:
    for _ in range(50):
        try:
            urllib.request.urlopen(
                f"http://127.0.0.1:{PORT}/api/version", timeout=2)
            break
        except Exception:
            time.sleep(0.2)
    rezultate, corecte = {}, 0
    for nume, cerere, asteptat, fragment in CERERI:
        d = cere(cerere)
        sheet = d.get("kratima_sheet") or {}
        ba = sheet.get("analist_business") or {}
        text = d["choices"][0]["message"]["content"]
        if asteptat:
            ok = (ba.get("id") == asteptat
                  and sheet.get("test_rulat_ok")
                  and (fragment is None or fragment in text))
        else:
            ok = fragment in text.lower() or fragment in text
        corecte += ok
        rezultate[nume] = {"asteptat": asteptat, "primit": ba.get("id"),
                           "scor": sheet.get("scor"), "ok": bool(ok)}
        print(nume, rezultate[nume])

    # Backtest pe date sintetice etichetate: eroare măsurată.
    serie = ab.serie_sintetica()
    bt = ab.backtest(serie, perioada=12)
    prog = ab.prognoza(serie, pasi=3, perioada=12)
    rezultate["backtest_sintetic"] = {
        "serie": "sintetica 24 luni, tendinta+sezonalitate 12+zgomot",
        **bt, "prognoza_3_pasi": prog["puncte"], "r2": prog["r2"]}
    print("backtest_sintetic", bt)

    # Pipeline salvat și re-rulat cap-coadă.
    with tempfile.TemporaryDirectory() as tmp:
        definitie = {"format": "csv", "coloane_numerice": ["suma"],
                     "grupare": {"cheie": "oras", "valoare": "suma"}}
        ab.salveaza_pipeline("vanzari-oras", definitie, folder=tmp)
        incarcat = ab.incarca_pipeline("vanzari-oras", folder=tmp)
        rez = ab.ruleaza_pipeline(
            incarcat, "oras,suma\nIasi,100\nIasi,50\nBucuresti,200")
        ok_pipe = rez["agregare"][0] == {"grup": "Bucuresti",
                                         "suma": 200.0, "numar": 1,
                                         "medie": 200.0}
    rezultate["pipeline_salvat"] = {"ok": ok_pipe,
                                    "jurnal": rez["jurnal"]}
    print("pipeline_salvat", rezultate["pipeline_salvat"])

    # Dashboard HTML + clarificări pe date puține.
    raport = ab.analizeaza_serie([500, 520, 510, 540, 560, 555, 590, 610])
    html_doc = ab.dashboard_html(raport)
    clarificari = ab.analizeaza_serie([10, 20])["clarificari"]
    rezultate["dashboard"] = {"html_ok": "<table>" in html_doc
                              and "Recomandări" in html_doc,
                              "clarificari_date_putine":
                                  len(clarificari)}
    print("dashboard", rezultate["dashboard"])

    total_ok = (corecte == len(CERERI) and ok_pipe
                and rezultate["dashboard"]["html_ok"])
    rezultate["total"] = {"corecte": corecte, "din": len(CERERI),
                          "procent": round(100 * corecte
                                           / len(CERERI), 1)}
    with open(os.path.join(AICI, "rezultate-analist-business.json"),
              "w", encoding="utf-8") as f:
        json.dump(rezultate, f, ensure_ascii=False, indent=1)
    print("TOATE OK" if total_ok else "EȘEC")
    sys.exit(0 if total_ok else 1)
finally:
    proc.terminate()

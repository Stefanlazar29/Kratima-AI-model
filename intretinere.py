#!/usr/bin/env python3
"""Întreținere Kratima local — comenzi simple, un singur folder.

  python intretinere.py sanatate     verifică motor, model, config, spațiu
  python intretinere.py actualizeaza descarcă modelul/motorul din config
                                     (blocat dacă scorul înregistrat scade)
  python intretinere.py backup       copie de siguranță config+scoruri+loguri
  python intretinere.py rollback     revine la ultimul backup
  python intretinere.py curata       șterge cache .part și loguri vechi
  python intretinere.py loguri       ultimele linii de jurnal
Adaptatorul LoRA și datele reale trăiesc în ../date-locale (locale);
backup/rollback le acoperă dacă există.
"""
import json, os, shutil, sys, time

AICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AICI)
from diez_llm import MODELE, asigura_motor, cale_server, config, log  # noqa: E402

BACKUP = os.path.join(AICI, "backup")
DATE_LOCALE = os.path.join(os.path.dirname(AICI), "date-locale")


def scor_curent():
    cale = os.path.join(AICI, "rezultate-llm.json")
    if os.path.exists(cale):
        try:
            return json.load(open(cale, encoding="utf-8")).get("scor_promovare")
        except Exception:
            return None
    return None


def sanatate():
    cfg = config()
    nume, marime, _ = MODELE[cfg["model"]]
    cale_model = os.path.join(AICI, "motor", nume)
    liber = shutil.disk_usage(AICI).free // (1 << 30)
    print(f"Config: model {cfg['model']}, port fereastră {cfg['port_fereastra']}, "
          f"port llama {cfg['port_llama']}, context {cfg['context']}")
    print(f"Motor llama.cpp: {'OK ' + cale_server() if cale_server() else 'LIPSEȘTE (se descarcă la pornire)'}")
    if os.path.exists(cale_model):
        print(f"Model {nume}: {os.path.getsize(cale_model)//1048576} MB "
              f"(așteptat {marime//1048576} MB)")
    else:
        part = cale_model + ".part"
        extra = f", descărcat parțial {os.path.getsize(part)//1048576} MB (se reia)" \
            if os.path.exists(part) else ""
        print(f"Model {nume}: LIPSEȘTE{extra} (se descarcă la pornire)")
    print(f"Spațiu liber pe disc: {liber} GB")
    print(f"Scor promovare înregistrat: {scor_curent()}")
    print(f"Date locale (adaptor/curriculum): "
          f"{'există' if os.path.isdir(DATE_LOCALE) else 'nu există încă'}")
    return 0


def actualizeaza():
    cfg = config()
    inainte = scor_curent()
    server, model = asigura_motor(cfg)
    dupa = scor_curent()
    if inainte is not None and dupa is not None and dupa < inainte:
        log(f"Actualizare BLOCATĂ: scorul ar scădea {inainte} -> {dupa}")
        print("Actualizare blocată: scorul înregistrat scade. "
              "Rulează rollback sau verifică rezultate-llm.json.")
        return 1
    log(f"Actualizare OK: {server} + {model}")
    print(f"Gata: motor și model {cfg['model']} prezente. Offline de acum.")
    return 0


def backup():
    tinta = os.path.join(BACKUP, time.strftime("%Y%m%d-%H%M%S"))
    os.makedirs(tinta, exist_ok=True)
    for nume in ("config.json", "rezultate-llm.json", "rezultate-cod.json",
                 "rezultate.json"):
        cale = os.path.join(AICI, nume)
        if os.path.exists(cale):
            shutil.copy2(cale, tinta)
    if os.path.isdir(DATE_LOCALE):
        shutil.copytree(DATE_LOCALE, os.path.join(tinta, "date-locale"),
                        ignore=shutil.ignore_patterns("*.gguf", "*.part"))
    log(f"Backup creat: {tinta}")
    print(f"Backup: {tinta}")
    return 0


def rollback():
    if not os.path.isdir(BACKUP) or not os.listdir(BACKUP):
        print("Niciun backup. Rulează întâi: python intretinere.py backup")
        return 1
    ultimul = sorted(os.listdir(BACKUP))[-1]
    sursa = os.path.join(BACKUP, ultimul)
    for nume in os.listdir(sursa):
        cale = os.path.join(sursa, nume)
        if os.path.isfile(cale):
            shutil.copy2(cale, os.path.join(AICI, nume))
    dl = os.path.join(sursa, "date-locale")
    if os.path.isdir(dl):
        shutil.copytree(dl, DATE_LOCALE, dirs_exist_ok=True)
    log(f"Rollback la backup {ultimul}")
    print(f"Revenit la backup {ultimul}. Repornește fereastra.")
    return 0


def curata():
    sterse = 0
    for radacina, _, fisiere in os.walk(os.path.join(AICI, "motor")):
        for f in fisiere:
            if f.endswith(".part") or f.endswith((".zip", ".tar.gz")):
                os.remove(os.path.join(radacina, f)); sterse += 1
    jurnal = os.path.join(AICI, "loguri", "kratima.log")
    if os.path.exists(jurnal) and os.path.getsize(jurnal) > 5_000_000:
        os.replace(jurnal, jurnal + ".vechi"); sterse += 1
    print(f"Curățat: {sterse} fișiere cache/log vechi. Modelul nu a fost atins.")
    return 0


def loguri():
    cale = os.path.join(AICI, "loguri", "kratima.log")
    if not os.path.exists(cale):
        print("Niciun jurnal încă.")
        return 0
    print("\n".join(open(cale, encoding="utf-8").read().splitlines()[-40:]))
    return 0


if __name__ == "__main__":
    comenzi = {"sanatate": sanatate, "actualizeaza": actualizeaza,
               "backup": backup, "rollback": rollback, "curata": curata,
               "loguri": loguri}
    if len(sys.argv) < 2 or sys.argv[1] not in comenzi:
        print(__doc__); sys.exit(2)
    sys.exit(comenzi[sys.argv[1]]())

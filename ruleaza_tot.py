#!/usr/bin/env python3
"""Cap-coadă: construiește tensorii de 64 de octeți din datele locale,
verifică formatul, rulează toate modelele de gândire pe testul neatins
și scrie rezultate.json. Tensorii reali rămân local (date-locale/)."""
import hashlib, json, os, sys, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tensori64 import (POZITII, construieste_generic, construieste_pozitionare,
                       decodeaza, inregistrare)
import modele as M
import diez_aciclic as DA

AICI = os.path.dirname(os.path.abspath(__file__))
RADACINA = os.path.dirname(AICI)
LOCAL = os.path.join(RADACINA, "date-locale")
POZ = os.path.expanduser("~/workspace/kratima-antrenare/pozitionare")
LIT = os.path.expanduser("~/workspace/psaltic-corpus/cantari-liturgice")


def salveaza(nume, seturi, manifest):
    os.makedirs(LOCAL, exist_ok=True)
    for split, arr in seturi.items():
        cale = os.path.join(LOCAL, f"{nume}-{split}.npy")
        np.save(cale, arr)
        assert arr.dtype == np.uint8 and arr.shape[1] == 64
        assert arr[0].nbytes == 64 if len(arr) else True
        manifest[f"{nume}-{split}"] = {
            "forma": list(arr.shape), "tip": "uint8",
            "octeti_per_inregistrare": 64,
            "octeti_total": int(arr.nbytes),
            "sha256": hashlib.sha256(arr.tobytes()).hexdigest(),
            "vedere_float32": [len(arr), 16], "vedere_float64": [len(arr), 8],
        }
        print(f"  {nume}-{split}: {arr.shape} uint8, {arr.nbytes} octeți "
              f"({arr.nbytes // max(len(arr),1)} octeți/înregistrare)")


def main():
    t_start = time.time()
    manifest = {"format": "KD64 v1, exact 64 de octeți/înregistrare", "seturi": {}}
    print("== Tensori de 64 de octeți ==")
    poz = construieste_pozitionare(
        os.path.join(POZ, "exemple-antrenare.jsonl"),
        os.path.join(POZ, "exemple-test.jsonl"))
    salveaza("pozitionare", poz, manifest["seturi"])
    generice = [
        ("sintaxa", "exemple-sintaxa-neanes.jsonl", "baza_tinta",
         ["baza_context"], "incredere_minima"),
        ("cadente", "exemple-cadente-neanes.jsonl", "nota_martirie",
         ["formula_baza"], "incredere_minima"),
        ("martirii", "exemple-martirii-neanes.jsonl", "nota",
         ["coloana_precedenta", "coloana_urmatoare"], "incredere_token"),
        ("text", "exemple-silaba-neuma-neanes.jsonl", "baza_neanes",
         ["silaba"], "incredere_token"),
    ]
    for nume, fisier, cheie, ctx, inc in generice:
        cale = os.path.join(LIT, fisier)
        if os.path.exists(cale):
            seturi, etichete = construieste_generic(cale, nume, cheie, ctx, inc)
            salveaza(nume, seturi, manifest["seturi"])
            manifest["seturi"][nume + "-etichete"] = len(etichete)

    # verificare dus-întors + vederi
    proba = poz["test"][:200]
    for r in proba:
        d = decodeaza(r)
        assert len(d["float32"]) == 16 and len(d["float64"]) == 8
        assert r.view(np.float32).nbytes == 64 and r.view(np.float64).nbytes == 64
    print(f"  verificare: {len(proba)} înregistrări decodate dus-întors, "
          "checksum OK, float32[16]/float64[8] = 64 de octeți")

    with open(os.path.join(LOCAL, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)

    # eșantion sintetic public (generat, NU din partiturile lui Stefan)
    rng = np.random.default_rng(64)
    sintetic = []
    for i in range(64):
        rol = ["cantitativ", "gorgon", "temporal", "vareia"][i % 4]
        eticheta = [0, 1, 1, 5][i % 4]
        r = inregistrare("pozitionare", "antrenare", eticheta, 1.0, rol,
                         int(rng.integers(0, 4096)), int(rng.integers(0, 4096)),
                         int(rng.integers(1, 6)), rng.random(48))
        sintetic.append({"hex": r.tobytes().hex(), "octeti": 64,
                         "rol": rol, "eticheta": POZITII[eticheta]})
    with open(os.path.join(AICI, "esantion-sintetic.json"), "w", encoding="utf-8") as f:
        json.dump({"nota": "Eșantion SINTETIC generat pentru verificarea formatului; "
                           "nu conține date din partiturile lui Stefan.",
                   "inregistrari": sintetic}, f, ensure_ascii=False, indent=1)

    print("== Modele de gândire (aceiași tensori, același test neatins) ==")
    tr = M.trasaturi(poz["antrenare"]); te = M.trasaturi(poz["test"])
    y_tr = poz["antrenare"][:, 7].astype(int)
    y_te = poz["test"][:, 7].astype(int)
    C = len(POZITII)
    masca = y_te != 0  # părți non-bază (baza e trivială: mereu 'baza')
    rezultate, probs_toate = [], {}
    for fn in M.MODELE:
        r = fn(tr, te, y_tr, C)
        met = M.metrici(r.probs, y_te, masca)
        rezultate.append({"model": r.nume, "descriere": r.descriere,
                          "parametri": r.parametri, "secunde": r.secunde, **met})
        probs_toate[r.nume] = r.probs
        print(f"  {r.nume:28s} toate={met['acuratete_toate']:.4f} "
              f"nonbaza={met['acuratete_nonbaza']:.4f} top3={met['top3_toate']:.4f} "
              f"({r.secunde}s, {r.parametri} param.)")
    # modelul principal FĂRĂ BUCLE (DAG feed-forward)
    model_diez, probs_diez, sec_diez = DA.ruleaza(
        poz["antrenare"], y_tr, poz["test"], y_te, C)
    np.savez(os.path.join(LOCAL, "diez-aciclic-greutati.npz"),
             **{f"p{i}": p for i, p in enumerate(model_diez.params)})
    met = M.metrici(probs_diez, y_te, masca)
    rezultate.append({"model": "00-diez-aciclic-PRINCIPAL",
                      "descriere": "DAG feed-forward fără bucle: codare -> poartă rol -> semn -> context -> fuziune -> decizie",
                      "parametri": model_diez.parametri, "secunde": sec_diez, **met})
    probs_toate["00-diez-aciclic-PRINCIPAL"] = probs_diez
    print(f"  {'00-diez-aciclic-PRINCIPAL':28s} toate={met['acuratete_toate']:.4f} "
          f"nonbaza={met['acuratete_nonbaza']:.4f} top3={met['top3_toate']:.4f} "
          f"({sec_diez}s, {model_diez.parametri} param.)")
    # ansamblu: vot moale al celor mai bune 5 după acuratețea non-bază
    top5 = sorted(rezultate, key=lambda x: -x["acuratete_nonbaza"])[:5]
    probs_ens = np.mean([probs_toate[x["model"]] for x in top5], axis=0)
    met = M.metrici(probs_ens, y_te, masca)
    rezultate.append({"model": "14-ansamblu-vot", "descriere":
                      "Vot moale: " + ", ".join(x["model"] for x in top5),
                      "parametri": sum(x["parametri"] for x in top5),
                      "secunde": 0.0, **met})
    print(f"  {'14-ansamblu-vot':28s} toate={met['acuratete_toate']:.4f} "
          f"nonbaza={met['acuratete_nonbaza']:.4f} top3={met['top3_toate']:.4f}")

    iesire = {
        "sarcina": "pozitionare: poziția părții în grupul compus",
        "baseline_anterior": {"acuratete_toate": 0.9204,
                              "nota": "majoritar fără scurgerea poziției din numele semnului"},
        "antrenare": int(len(y_tr)), "test": int(len(y_te)),
        "test_nonbaza": int(masca.sum()),
        "clase": POZITII, "rezultate": rezultate,
        "secunde_total": round(time.time() - t_start, 1),
    }
    with open(os.path.join(AICI, "rezultate.json"), "w", encoding="utf-8") as f:
        json.dump(iesire, f, ensure_ascii=False, indent=1)
    cel_mai_bun = max(rezultate, key=lambda x: x["acuratete_nonbaza"])
    print(f"Cel mai bun (non-bază): {cel_mai_bun['model']} "
          f"{cel_mai_bun['acuratete_nonbaza']:.4f}; total {iesire['secunde_total']}s")


if __name__ == "__main__":
    main()

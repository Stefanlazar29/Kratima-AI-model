#!/usr/bin/env python3
"""Tensorii KD64 cresc cu cunoștințele noi ale lui Diez.

Când memoria activă stochează un exemplu nou verificat prin test, aici se
adaugă un rând nou de exact 64 de octeți (format KD64, sarcina 6 = cod)
în `../date-locale/tensori-memorie.kd64` (local, niciodată în repo-ul
public). Contorul e vizibil în sheet/stare: „tensori KD64: N → N+1”.

Periodic (la pragul de rânduri noi, config/env), modelul aciclic se
reantrenează pe tensorii măriți: split determinist după amprentă (20%
test neatins, niciodată în antrenare), candidat evaluat pe test și
promovat doar dacă scorul nu scade față de modelul promovat anterior.
Cinstit: cresc datele/tensorii locali, nu parametrii LLM-ului; dacă
numpy lipsește pe calculator, tensorii tot cresc, reantrenarea se amână
și se spune ca atare.
"""
import hashlib, json, os, re, threading, time, unicodedata

import memorie_activa

_LACAT = threading.Lock()
SARCINA_COD = 6
ROL_ALTUL = 17


def _cale(nume):
    return os.path.join(memorie_activa.folder(), nume)


def _hash(text, spatiu=4096):
    return int.from_bytes(
        hashlib.sha1(text.encode("utf-8")).digest()[:2], "little") % spatiu


def total():
    cale = _cale("tensori-memorie.kd64")
    return os.path.getsize(cale) // 64 if os.path.exists(cale) else 0


def _stare():
    cale = _cale("tensori-stare.json")
    if os.path.exists(cale):
        try:
            return json.load(open(cale, encoding="utf-8"))
        except Exception:
            pass
    return {"amprente": [], "etichete": {}, "ultima_crestere": None,
            "reantrenare": None, "randuri_la_ultima_reantrenare": 0}


def _scrie_stare(stare):
    os.makedirs(memorie_activa.folder(), exist_ok=True)
    tmp = _cale("tensori-stare.json") + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(stare, f, ensure_ascii=False, indent=1)
    os.replace(tmp, _cale("tensori-stare.json"))


def _inregistrare(cerere, titlu, cod, eticheta):
    """Un rând KD64 de 64 de octeți, fără numpy (format tensori64.py)."""
    r = bytearray(64)
    r[0:4] = b"KD64"
    r[4] = 1                      # versiune format
    r[5] = SARCINA_COD
    r[6] = 0                      # split antrenare; testul se taie la reantrenare
    r[7] = min(int(eticheta), 254)
    r[8] = 255                    # încredere 1.0: cod verificat prin test
    r[9] = ROL_ALTUL
    r[10:12] = (_hash(cerere) % 65536).to_bytes(2, "little")
    r[12:14] = (_hash(titlu) % 65536).to_bytes(2, "little")
    r[14] = min(cod.count("\n") + 1, 255)
    text = unicodedata.normalize("NFKD", (cerere + " " + cod).lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    for tok in re.findall(r"[a-z_][a-z0-9_]{2,}", text):
        r[16 + _hash(tok, 48)] = 255
    chk = 0
    for i, b in enumerate(r):
        if i != 15:
            chk ^= b
    r[15] = chk
    assert len(r) == 64
    return bytes(r)


def _adauga(stare, cerere, titlu, cod, amprenta):
    etichete = stare["etichete"]
    if titlu not in etichete:
        etichete[titlu] = len(etichete) % 255
    os.makedirs(memorie_activa.folder(), exist_ok=True)
    with open(_cale("tensori-memorie.kd64"), "ab") as f:
        f.write(_inregistrare(cerere, titlu, cod, etichete[titlu]))
    stare["amprente"].append(amprenta)


def sincronizeaza():
    """Exemplele vechi din memoria activă primesc și ele rând de tensor."""
    with _LACAT:
        stare = _stare()
        cunoscute = set(stare["amprente"])
        inainte = total()
        for e in memorie_activa.exemple():
            if e.get("amprenta") and e["amprenta"] not in cunoscute:
                _adauga(stare, e.get("cerere", ""), e.get("titlu", ""),
                        e.get("cod", ""), e["amprenta"])
        if total() != inainte:
            stare["ultima_crestere"] = {
                "data": time.strftime("%Y-%m-%d %H:%M:%S"),
                "de_la": inainte, "la": total(),
                "motiv": "sincronizare cu memoria activă"}
            _scrie_stare(stare)
        return total()


def creste(cerere, sheet):
    """Un exemplu nou verificat = un rând KD64 nou. Întoarce contorul."""
    with _LACAT:
        stare = _stare()
        inainte = total()
        amprenta = hashlib.sha256(
            (cerere.strip() + "\n" + (sheet.get("cod", "")).strip()
             ).encode()).hexdigest()
        if amprenta in stare["amprente"]:
            return {"inainte": inainte, "dupa": inainte, "crescut": False,
                    "mesaj": f"tensori KD64: {inainte} (exemplul era deja "
                             "în tensori)"}
        _adauga(stare, cerere, sheet.get("titlu", ""), sheet.get("cod", ""),
                amprenta)
        dupa = total()
        stare["ultima_crestere"] = {
            "data": time.strftime("%Y-%m-%d %H:%M:%S"),
            "de_la": inainte, "la": dupa, "cerere": cerere[:80]}
        _scrie_stare(stare)
        rezultat = {"inainte": inainte, "dupa": dupa, "crescut": True,
                    "mesaj": f"tensori KD64: {inainte} → {dupa}"}
    reantrenare = reantreneaza_daca_e_cazul()
    if reantrenare:
        rezultat["reantrenare"] = reantrenare
        rezultat["mesaj"] += "; " + reantrenare["mesaj"]
    return rezultat


def stare_publica():
    stare = _stare()
    return {"total": total(), "octeti_per_rand": 64,
            "ultima_crestere": stare.get("ultima_crestere"),
            "reantrenare": stare.get("reantrenare")}


def _prag():
    return int(os.environ.get("KRATIMA_TENSORI_PRAG_REANTRENARE", "10"))


def reantreneaza_daca_e_cazul(fortat=False):
    """Candidat aciclic pe tensorii măriți; promovat doar fără scădere."""
    with _LACAT:
        stare = _stare()
        n = total()
        noi = n - stare.get("randuri_la_ultima_reantrenare", 0)
        if not fortat and noi < _prag():
            return None
        rezultat = {"data": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "tensori": n, "promovat": False}
        try:
            import numpy as np
            from diez_aciclic import DiezAciclic
        except Exception as e:
            rezultat["mesaj"] = (f"reantrenare amânată ({type(e).__name__}: "
                                 "numpy/model indisponibil local); tensorii "
                                 "au crescut oricum")
            stare["reantrenare"] = rezultat
            stare["randuri_la_ultima_reantrenare"] = n
            _scrie_stare(stare)
            return rezultat
        rec = np.fromfile(_cale("tensori-memorie.kd64"),
                          dtype=np.uint8).reshape(-1, 64)
        y = rec[:, 7].astype(int)
        # Test neatins determinist: fiecare al 5-lea rând după amprentă.
        test = np.array([_hash(a, 5) == 0 for a in stare["amprente"][:len(rec)]])
        if test.sum() < 2 or (~test).sum() < 5 or len(set(y[~test])) < 2:
            rezultat["mesaj"] = ("reantrenare amânată: încă puțini tensori "
                                 f"pentru test neatins ({n} rânduri)")
            stare["reantrenare"] = rezultat
            stare["randuri_la_ultima_reantrenare"] = n
            _scrie_stare(stare)
            return rezultat
        C = int(y.max()) + 1
        candidat = DiezAciclic(C).antreneaza(rec[~test], y[~test], epoci=30)
        scor = float((candidat.prezice_probs(rec[test]).argmax(1)
                      == y[test]).mean())
        anterior = (stare.get("reantrenare") or {}).get("scor_promovat")
        rezultat.update({"scor_test_neatins": round(scor, 4),
                         "scor_anterior": anterior,
                         "test_neatins": int(test.sum())})
        if anterior is None or scor >= anterior:
            np.savez(_cale("tensori-aciclic-promovat.npz"),
                     *[p for p in candidat.params])
            rezultat["promovat"] = True
            rezultat["scor_promovat"] = round(scor, 4)
            rezultat["mesaj"] = (f"model aciclic reantrenat pe {n} tensori, "
                                 f"test neatins {scor:.0%}, promovat "
                                 "(scorul nu a scăzut)")
        else:
            rezultat["scor_promovat"] = anterior
            rezultat["mesaj"] = (f"candidat reantrenat pe {n} tensori, test "
                                 f"neatins {scor:.0%} < {anterior:.0%}; ținut "
                                 "separat, modelul promovat rămâne")
        stare["reantrenare"] = rezultat
        stare["randuri_la_ultima_reantrenare"] = n
        _scrie_stare(stare)
        return rezultat

#!/usr/bin/env python3
"""Conversații locale ale ferestrei Kratima.

Mai multe conversații salvate local (JSON în folderul de date locale,
implicit `../date-locale/conversatii.json`): listă, creare, redenumire,
ștergere, reluare după repornirea ferestrei. Istoricul rămâne pe
calculatorul lui Stefan; nu pleacă nicăieri. Doar librărie standard.
"""
import json, os, threading, time, uuid

import memorie_activa

_LACAT = threading.Lock()


def _cale():
    return os.path.join(memorie_activa.folder(), "conversatii.json")


def _citeste():
    cale = _cale()
    if not os.path.exists(cale):
        return []
    try:
        date = json.load(open(cale, encoding="utf-8"))
        return date if isinstance(date, list) else []
    except Exception:
        return []


def _scrie(conversatii):
    os.makedirs(memorie_activa.folder(), exist_ok=True)
    tmp = _cale() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(conversatii, f, ensure_ascii=False, indent=1)
    os.replace(tmp, _cale())


def _acum():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def listeaza():
    with _LACAT:
        return [{"id": c["id"], "titlu": c["titlu"],
                 "actualizat": c["actualizat"],
                 "nr_mesaje": len(c.get("mesaje", []))}
                for c in sorted(_citeste(),
                                key=lambda c: c["actualizat"], reverse=True)]


def creeaza(titlu="", mesaje=None):
    with _LACAT:
        conversatii = _citeste()
        conv = {"id": uuid.uuid4().hex[:12],
                "titlu": (titlu or "Conversație nouă")[:80],
                "creata": _acum(), "actualizat": _acum(),
                "mesaje": mesaje or []}
        conversatii.append(conv)
        _scrie(conversatii)
        return conv


def obtine(id_):
    with _LACAT:
        return next((c for c in _citeste() if c["id"] == id_), None)


def actualizeaza(id_, titlu=None, mesaje=None):
    with _LACAT:
        conversatii = _citeste()
        for c in conversatii:
            if c["id"] == id_:
                if titlu:
                    c["titlu"] = titlu[:80]
                if mesaje is not None:
                    c["mesaje"] = mesaje[-100:]
                    if c["titlu"] in ("", "Conversație nouă"):
                        prima = next((m["content"] for m in mesaje
                                      if m.get("role") == "user"), "")
                        if prima:
                            c["titlu"] = prima[:60]
                c["actualizat"] = _acum()
                _scrie(conversatii)
                return c
        return None


def sterge(id_):
    with _LACAT:
        conversatii = _citeste()
        ramase = [c for c in conversatii if c["id"] != id_]
        if len(ramase) == len(conversatii):
            return False
        _scrie(ramase)
        return True

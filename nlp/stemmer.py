#!/usr/bin/env python3
"""Stemmer/lematizare simplă pe reguli — română și engleză.

Nu e un lematizator complet: taie sufixele flexionare frecvente ca
„fișierele/fișierului/fișier” și „files/file” să ajungă la aceeași
rădăcină pentru vocabular, embeddings și clasificator. Cuvintele de
cod (cu _ sau -) și cele scurte rămân neatinse.
"""

# Lemme neregulate frecvente (pe formă normalizată, fără diacritice).
LEMME = {
    "ro": {"este": "fi", "sunt": "fi", "era": "fi", "fost": "fi",
           "are": "avea", "au": "avea", "avut": "avea",
           "scrie": "scrie", "scriu": "scrie", "scris": "scrie",
           "fisiere": "fisier", "fisierele": "fisier",
           "neume": "neuma", "neumele": "neuma",
           "glasuri": "glas", "glasul": "glas", "glasului": "glas",
           "martirii": "martirie", "martiriile": "martirie",
           "cadente": "cadenta", "cadentele": "cadenta"},
    "en": {"is": "be", "are": "be", "was": "be", "were": "be",
           "has": "have", "had": "have", "wrote": "write",
           "written": "write", "files": "file", "better": "good",
           "children": "child", "went": "go", "made": "make"},
}

# Sufixe, de la cel mai lung la cel mai scurt; rădăcina minimă 3 litere.
_SUFIXE = {
    "ro": ["ilor", "ilor", "elor", "ilor", "ului", "ele", "ile", "ilor",
           "ilor", "ati", "eti", "iti", "eaza", "eaza", "esti", "este",
           "ilor", "area", "erea", "irea", "arii", "erii", "irii",
           "atul", "etul", "itul", "ata", "eta", "ita", "ati", "eti",
           "and", "ind", "ati", "esc", "ezi", "aza", "ezi", "uri",
           "ile", "ele", "iei", "ii", "ei", "ul", "ua", "a", "e", "i"],
    "en": ["ational", "fulness", "iveness", "ization", "isation",
           "ously", "ively", "ingly", "edly", "ies", "ied", "ing",
           "edly", "ed", "ly", "es", "s"],
}
# Deduplică păstrând ordinea (cel mai lung întâi).
for _l in _SUFIXE:
    _vazute, _lista = set(), []
    for _s in sorted(_SUFIXE[_l], key=len, reverse=True):
        if _s not in _vazute:
            _vazute.add(_s)
            _lista.append(_s)
    _SUFIXE[_l] = _lista


def radacina(cuvant, limba="ro"):
    """Rădăcina unui token normalizat (fără diacritice)."""
    c = (cuvant or "").lower()
    if len(c) <= 3 or "_" in c or "-" in c or c.isdigit():
        return c
    lemma = LEMME.get(limba, {}).get(c)
    if lemma:
        return lemma
    if limba == "en" and c.endswith("ies") and len(c) > 4:
        return c[:-3] + "y"
    for sufix in _SUFIXE.get(limba, _SUFIXE["ro"]):
        if c.endswith(sufix) and len(c) - len(sufix) >= 3:
            return c[:-len(sufix)]
    return c


def radacini(tokeni, limba="ro"):
    return [radacina(t, limba) for t in tokeni]

#!/usr/bin/env python3
"""Format fix de antrenament Kratima: exact 64 de octeți per exemplu.

Înregistrare uint8[64]:
  [0:4]   magic b'KD64'
  [4]     versiune format (=1)
  [5]     sarcină (task id)
  [6]     split: 0=antrenare, 1=test
  [7]     etichetă (clasă, 0..254; 255=necunoscută)
  [8]     încredere * 255
  [9]     rol / tip parte
  [10:12] cod bază (uint16 LE, vocabular local sau hash)
  [12:14] cod familie semn (uint16 LE, fără sufixe de poziție: anti-scurgere)
  [14]    număr părți / lungime context
  [15]    checksum XOR al octeților 0..14 și 16..63
  [16:64] 48 de octeți de trăsături cuantizate (0..255)

Vederi ale aceleiași înregistrări: float32[16] și float64[8] (tot 64 de octeți).
"""
import hashlib, json, re
import numpy as np

MAGIC = b"KD64"
VERSIUNE = 1
SARCINI = {"pozitionare": 1, "sintaxa": 2, "cadente": 3, "martirii": 4, "text": 5}
POZITII = ["baza", "deasupra", "dedesubt", "stanga", "dreapta", "stanga-deasupra",
           "stanga-dedesubt", "dreapta-sus", "stanga-sus", "conectat-dedesubt",
           "conectat", "nespecificat", "mijloc", "mijloc-sus", "secundar",
           "orizontal", "vertical"]
ROLURI = ["cantitativ", "gorgon", "gorgon-secundar", "temporal", "expresie",
          "martirie-nota", "martirie-radacina", "bara-stanga", "bara-dreapta",
          "ison", "vareia", "masura", "fthora", "fthora-secundara",
          "accidental", "legatura", "koronis", "altul"]
_SUFIXE_POZITIE = re.compile(
    r"(Above|Below|Left|Right|Top|Bottom|DottedLeft|DottedRight|_Top|_Bottom)+$")


def familie(semn: str) -> str:
    """Familia semnului fără informația de poziție (previne scurgerea etichetei)."""
    s = _SUFIXE_POZITIE.sub("", semn or "")
    return s or "necunoscut"


def cod_hash(text: str, spatiu: int = 4096) -> int:
    return int.from_bytes(hashlib.sha1(text.encode("utf-8")).digest()[:2], "little") % spatiu


def inregistrare(sarcina, split, eticheta, incredere, rol, cod_baza, cod_familie,
                 n_parti, trasaturi48) -> np.ndarray:
    r = np.zeros(64, dtype=np.uint8)
    r[0:4] = np.frombuffer(MAGIC, dtype=np.uint8)
    r[4] = VERSIUNE
    r[5] = SARCINI[sarcina] if isinstance(sarcina, str) else sarcina
    r[6] = 1 if split == "test" else 0
    r[7] = min(int(eticheta), 254)
    r[8] = int(round(max(0.0, min(1.0, float(incredere))) * 255))
    r[9] = ROLURI.index(rol) if rol in ROLURI else len(ROLURI) - 1
    r[10:12] = np.frombuffer(int(cod_baza % 65536).to_bytes(2, "little"), dtype=np.uint8)
    r[12:14] = np.frombuffer(int(cod_familie % 65536).to_bytes(2, "little"), dtype=np.uint8)
    r[14] = min(int(n_parti), 255)
    t = np.asarray(trasaturi48, dtype=np.float64).ravel()
    t = np.pad(t, (0, max(0, 48 - len(t))))[:48]
    r[16:64] = np.clip(np.round(t * 255), 0, 255).astype(np.uint8)
    r[15] = int(np.bitwise_xor.reduce(np.concatenate([r[:15], r[16:]])))
    assert r.nbytes == 64
    return r


def decodeaza(r: np.ndarray) -> dict:
    assert r.shape == (64,) and r.dtype == np.uint8 and r.nbytes == 64
    assert bytes(r[0:4]) == MAGIC, "magic greșit"
    chk = int(np.bitwise_xor.reduce(np.concatenate([r[:15], r[16:]])))
    assert chk == int(r[15]), "checksum greșit"
    return {
        "versiune": int(r[4]), "sarcina": int(r[5]),
        "split": "test" if r[6] == 1 else "antrenare",
        "eticheta": int(r[7]), "incredere": int(r[8]) / 255,
        "rol": ROLURI[min(int(r[9]), len(ROLURI) - 1)],
        "cod_baza": int.from_bytes(bytes(r[10:12]), "little"),
        "cod_familie": int.from_bytes(bytes(r[12:14]), "little"),
        "n_parti": int(r[14]),
        "trasaturi": (r[16:64].astype(np.float64) / 255).tolist(),
        "float32": r.view(np.float32).tolist(),   # 16 valori, 64 de octeți
        "float64": r.view(np.float64).tolist(),   # 8 valori, 64 de octeți
    }


def trasaturi_pozitionare(d: dict, parte: dict, idx: int) -> list:
    parti = d.get("parti", [])
    roluri = [p.get("rol", "") for p in parti]
    f = [0.0] * 48
    f[0] = min(len(parti), 12) / 12
    f[1] = idx / 12
    f[2] = min(float(d.get("latime_pt") or 0), 60) / 60
    f[3] = min(float(d.get("spatiu_dupa_mm") or 0), 4) / 4
    f[4] = min(len(d.get("silaba") or ""), 6) / 6
    f[5] = 1.0 if d.get("silaba") else 0.0
    f[6] = (int(d.get("element_index") or 0) % 64) / 64
    f[7] = (int(d.get("pagina") or 0) % 32) / 32
    for i, rol in enumerate(ROLURI[:17]):
        f[8 + i] = min(roluri.count(rol), 3) / 3
    # context: rolul părții anterioare/următoare (one-hot redus, hash)
    for j, k in ((25, idx - 1), (33, idx + 1)):
        if 0 <= k < len(parti):
            f[j + cod_hash(parti[k].get("rol", ""), 8)] = 1.0
    f[41] = 1.0 if idx == 0 else 0.0
    f[42] = 1.0 if idx == len(parti) - 1 else 0.0
    f[43] = min(float(d.get("x_pt") or 0), 600) / 600
    return f


def construieste_pozitionare(cale_antrenare, cale_test):
    """O înregistrare per parte de grup; splitul existent, fără scurgere."""
    iesire = {"antrenare": [], "test": []}
    for split, cale in (("antrenare", cale_antrenare), ("test", cale_test)):
        for linie in open(cale, encoding="utf-8"):
            d = json.loads(linie)
            for idx, parte in enumerate(d.get("parti", [])):
                poz = parte.get("pozitie", "nespecificat")
                eticheta = POZITII.index(poz) if poz in POZITII else POZITII.index("nespecificat")
                iesire[split].append(inregistrare(
                    "pozitionare", split, eticheta, d.get("incredere", 1.0),
                    parte.get("rol", "altul"),
                    cod_hash(familie(d.get("baza") or "")),
                    cod_hash(familie(parte.get("semn") or "")),
                    len(d.get("parti", [])),
                    trasaturi_pozitionare(d, parte, idx)))
    return {k: np.stack(v) if v else np.zeros((0, 64), np.uint8)
            for k, v in iesire.items()}


def construieste_generic(cale, sarcina, cheie_eticheta, chei_context, cheie_incredere):
    """Tensori pentru sintaxă/cadențe/martirii/text: context hashat în trăsături."""
    iesire = {"antrenare": [], "test": []}
    etichete = {}
    for linie in open(cale, encoding="utf-8"):
        d = json.loads(linie)
        split = "test" if d.get("set") == "test" else "antrenare"
        tinta = d.get(cheie_eticheta)
        if tinta is None:
            continue
        tinta = str(tinta)
        if tinta not in etichete:
            if len(etichete) >= 254:
                continue
            etichete[tinta] = len(etichete)
        f = [0.0] * 48
        ctx = []
        for cheie in chei_context:
            v = d.get(cheie)
            if isinstance(v, list):
                ctx += [str(x) for x in v if x]
            elif v:
                ctx.append(str(v))
        for i, tok in enumerate(ctx[-12:]):
            f[cod_hash(familie(tok), 40)] = max(f[cod_hash(familie(tok), 40)], 0.4 + 0.05 * i)
        f[40] = min(len(ctx), 12) / 12
        f[41] = (int(d.get("pagina") or 0) % 32) / 32
        f[42] = (int(d.get("rand") or d.get("pozitie") or 0) % 32) / 32
        iesire[split].append(inregistrare(
            sarcina, split, etichete[tinta],
            d.get(cheie_incredere) or 0.8, "altul",
            cod_hash(familie(ctx[-1])) if ctx else 0,
            cod_hash(familie(ctx[-2])) if len(ctx) > 1 else 0,
            len(ctx), f))
    return ({k: np.stack(v) if v else np.zeros((0, 64), np.uint8)
             for k, v in iesire.items()}, etichete)

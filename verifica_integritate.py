#!/usr/bin/env python3
"""Sume de control SHA256 pentru fișierele de cod Diez — să nu se altereze
la descărcare.

- `python verifica_integritate.py --genereaza` scrie SHA256SUMS.txt
  (rulat înainte de compilarea instalatorului / la publicare).
- `python verifica_integritate.py` verifică fișierele locale contra
  SHA256SUMS.txt: spune exact ce fișier lipsește sau e alterat.
Doar librărie standard.
"""
import hashlib, os, sys

AICI = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(AICI, "SHA256SUMS.txt")
EXTENSII = {".py", ".md", ".json", ".jsonl", ".txt", ".bat", ".iss",
            ".yaml", ".yml", ".html"}
EXCLUSE_DIR = {"motor", "loguri", "backup", "date-stefan", "date-locale",
               "__pycache__", ".actualizare-staging", "Output"}
EXCLUSE_FISIERE = {"SHA256SUMS.txt", "config.json"}


def fisiere_cod(radacina=AICI):
    rezultate = []
    for dirpath, dirnames, filenames in os.walk(radacina):
        dirnames[:] = [d for d in dirnames if d not in EXCLUSE_DIR]
        for nume in sorted(filenames):
            if nume in EXCLUSE_FISIERE:
                continue
            if os.path.splitext(nume)[1].lower() not in EXTENSII:
                continue
            cale = os.path.join(dirpath, nume)
            rezultate.append(os.path.relpath(cale, radacina).replace(os.sep, "/"))
    return sorted(rezultate)


def sha256(cale):
    h = hashlib.sha256()
    with open(cale, "rb") as f:
        for bloc in iter(lambda: f.read(65536), b""):
            h.update(bloc)
    return h.hexdigest()


def genereaza(radacina=AICI, manifest=MANIFEST):
    linii = [f"{sha256(os.path.join(radacina, rel))}  {rel}"
             for rel in fisiere_cod(radacina)]
    with open(manifest, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(linii) + "\n")
    return len(linii)


def verifica(radacina=AICI, manifest=MANIFEST):
    """Întoarce (ok, probleme): probleme = listă de mesaje exacte."""
    if not os.path.exists(manifest):
        return False, ["SHA256SUMS.txt lipsește — nu pot verifica integritatea."]
    probleme = []
    with open(manifest, encoding="utf-8") as f:
        for linie in f:
            linie = linie.strip()
            if not linie:
                continue
            suma, _, rel = linie.partition("  ")
            cale = os.path.join(radacina, rel)
            if not os.path.exists(cale):
                probleme.append(f"LIPSEȘTE: {rel}")
            elif sha256(cale) != suma:
                probleme.append(f"ALTERAT: {rel}")
    return (not probleme), probleme


def main(argv):
    if "--genereaza" in argv:
        n = genereaza()
        print(f"SHA256SUMS.txt scris: {n} fișiere de cod.")
        return 0
    ok, probleme = verifica()
    if ok:
        print("Integritate OK: toate fișierele de cod corespund sumelor SHA256.")
        return 0
    print("Probleme de integritate:")
    for p in probleme:
        print(" -", p)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

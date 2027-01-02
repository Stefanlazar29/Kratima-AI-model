#!/usr/bin/env python3
"""Teste pachet descărcabil: tray, instalator .iss, integritate SHA256."""
import os, sys, tempfile

AICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AICI)


def test_tray_import_si_constante():
    import diez_tray
    assert diez_tray.PORT == 11435
    assert diez_tray.URL == "http://127.0.0.1:11435"
    # Pe non-Windows nu crapă: pornirea cu Windows e False, cinstit.
    if sys.platform != "win32":
        assert diez_tray.pornire_cu_windows() is False
        assert diez_tray.seteaza_pornire_cu_windows(True) is False
    sursa = open(os.path.join(AICI, "diez_tray.py"), encoding="utf-8").read()
    for cheie in ("Shell_NotifyIconW", "diez.ico", "fereastra_kratima.py",
                  "Pornire cu Windows", "Ieșire"):
        assert cheie in sursa, cheie


def test_iss():
    iss = open(os.path.join(AICI, "INSTALEAZA-DIEZ.iss"), encoding="utf-8").read()
    for cheie in ("{localappdata}\\Diez", "SetupIconFile=diez.ico",
                  "PrivilegesRequired=lowest", "date-locale",
                  "diez_tray.py", "{userdesktop}\\Diez",
                  "{userprograms}\\Diez", "SHA256SUMS.txt"):
        assert cheie in iss, cheie
    # Datele nu intră în pachet și nu se șterg fără întrebare.
    assert 'Source: "date-locale' not in iss
    assert "Păstrezi datele locale" in iss


def test_integritate_roundtrip():
    import verifica_integritate as vi
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "nlp"))
        os.makedirs(os.path.join(tmp, "date-locale"))
        with open(os.path.join(tmp, "cod.py"), "w") as f:
            f.write("x = 1\n")
        with open(os.path.join(tmp, "nlp", "a.json"), "w") as f:
            f.write("{}\n")
        with open(os.path.join(tmp, "date-locale", "secret.py"), "w") as f:
            f.write("nu intra in manifest\n")
        manifest = os.path.join(tmp, "SHA256SUMS.txt")
        n = vi.genereaza(tmp, manifest)
        assert n == 2, n  # date-locale exclus
        ok, probleme = vi.verifica(tmp, manifest)
        assert ok and not probleme, probleme
        with open(os.path.join(tmp, "cod.py"), "a") as f:
            f.write("# alterat la descarcare\n")
        ok, probleme = vi.verifica(tmp, manifest)
        assert not ok and any("ALTERAT: cod.py" in p for p in probleme), probleme
        os.remove(os.path.join(tmp, "nlp", "a.json"))
        ok, probleme = vi.verifica(tmp, manifest)
        assert any("LIPSEȘTE: nlp/a.json" in p for p in probleme), probleme


if __name__ == "__main__":
    test_tray_import_si_constante()
    test_iss()
    test_integritate_roundtrip()
    print("test_pachet: 3/3 OK")

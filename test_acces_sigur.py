#!/usr/bin/env python3
"""Teste acces sigur Diez: imagine generată, porți ecran/mail/coadă."""
import io, json, os, sys, tempfile

os.environ["KRATIMA_DATE_LOCALE"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acces_sigur as a  # noqa: E402


def imagine_generata():
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (400, 300), "white")
    d = ImageDraw.Draw(img)
    for y in range(40, 280, 40):  # rânduri ca o pagină de partitură
        d.line([(30, y), (370, y)], fill="black", width=3)
        d.ellipse([60, y - 8, 80, y + 8], fill="black")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def main():
    rezultate = {}
    # 1. Imagine generată -> analiză locală
    analiza = a.analiza_imagine(imagine_generata(), "partitura-test.png")
    assert analiza["format"] == "PNG" and analiza["latime"] == 400
    assert analiza["inaltime"] == 300 and analiza["alb_procent"] > 55
    assert "partitură" in analiza["tip_probabil"]
    rezultate["imagine"] = analiza
    # 2. Ecran fără aprobare -> refuz
    try:
        a.captura_ecran(aprobare_creator=False)
        raise AssertionError("captura fără aprobare trebuia refuzată")
    except a.ApropareNecesara:
        rezultate["ecran_fara_aprobare"] = "refuzat corect"
    # 3. Mail: fără cont/aprobare -> refuz; analiză sintetică merge
    conector = a.ConectorMesaje()
    for actiune in (lambda: conector.citeste(),
                    lambda: conector.trimite("x@local", "salut")):
        try:
            actiune()
            raise AssertionError("mail fără aprobare trebuia refuzat")
        except a.ApropareNecesara:
            pass
    analiza_m = a.analiza_mesaje(a.MESAJE_SINTETICE)
    assert len(analiza_m) == 3 and any(x["sarcina_extrasa"]
                                       for x in analiza_m)
    rezultate["mail_sintetic"] = analiza_m
    # 4. Coadă max 5 + decizie doar creator
    for i in range(5):
        assert a.adauga_sarcina(f"sarcina {i}", sursa="test")["ok"]
    assert not a.adauga_sarcina("a sasea", sursa="test")["ok"]
    try:
        a.decide_sarcina(1, True, aprobare_creator=False)
        raise AssertionError("decizia fără creator trebuia refuzată")
    except a.ApropareNecesara:
        pass
    assert a.decide_sarcina(1, False, aprobare_creator=True)["stare"] \
        == "respinsa"
    assert a.adauga_sarcina("dupa respingere", sursa="test")["ok"]
    rezultate["coada"] = {"max": a.MAX_COADA, "active": 5}
    # 5. Rutare prin raspunde()
    for cerere in ("Analizează imaginea aceasta",
                   "Fă o captură de ecran",
                   "Citește mail-urile noi",
                   "Sarcină de la distanță: scrie pare(xs) cu test"):
        r = a.raspunde(cerere)
        assert r and r["sheet"]["scor"] == 100, cerere
    assert a.raspunde("Scrie frecvente(xs) fără bucle") is None
    rezultate["rutare"] = "4/4"
    print(json.dumps(rezultate, ensure_ascii=False, indent=1))
    print("OK test_acces_sigur")
    return rezultate


if __name__ == "__main__":
    main()

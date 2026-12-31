#!/usr/bin/env python3
"""Generează pictograma Diez din imaginea trimisă de Stefan
(31 decembrie 2026: formă albă geometrică pe fundal negru).

Produce diez.ico (multi-mărime 16..256, pentru scurtăturile Windows
Desktop/Start și faviconul ferestrei) și diez.png (256).
Forma și fundalul negru se păstrează exact; decuparea e pătrată,
centrată pe formă, cu margine, iar nivelurile sunt curățate ca
mărimile mici să aibă colțuri curate, fără artefacte JPEG.

Folosire: python genereaza_iconita.py <imagine-sursa>
Cere Pillow; pe PC-ul lui Stefan pictograma vine deja împachetată
în instalator (base64 în INSTALEAZA-DIEZ.bat), scriptul e pentru
regenerare din sursă.
"""
import os
import sys

AICI = os.path.dirname(os.path.abspath(__file__))
MARIMI = [(16, 16), (24, 24), (32, 32), (48, 48),
          (64, 64), (128, 128), (256, 256)]


def imagine(sursa, marime=1024):
    from PIL import Image
    img = Image.open(sursa).convert("L")
    # Cutia formei albe (prag peste artefactele JPEG din negru).
    masca = img.point(lambda v: 255 if v > 80 else 0)
    cutie = masca.getbbox()
    if cutie is None:
        raise ValueError("nu am găsit forma albă în imagine")
    x0, y0, x1, y1 = cutie
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    # Pătrat centrat pe formă, margine ~12% din latura formei.
    latura = max(x1 - x0, y1 - y0) * 1.24
    patrat = Image.new("L", (round(latura), round(latura)), 0)
    patrat.paste(img, (round(latura / 2 - cx), round(latura / 2 - cy)))
    # Curățare niveluri: negrul rămâne negru, albul rămâne alb,
    # tranziția se strânge ca forma să rămână curată la 16 px.
    patrat = patrat.point(
        lambda v: 0 if v < 40 else 255 if v > 215
        else round((v - 40) * 255 / 175))
    patrat = patrat.resize((marime, marime), Image.LANCZOS)
    return patrat.convert("RGB")


def main():
    if len(sys.argv) < 2:
        print("Folosire: python genereaza_iconita.py <imagine-sursa>")
        return 1
    from PIL import Image
    img = imagine(sys.argv[1])
    img.resize((256, 256), Image.LANCZOS).save(
        os.path.join(AICI, "diez.png"))
    img.save(os.path.join(AICI, "diez.ico"), sizes=MARIMI)
    print("diez.ico + diez.png generate în", AICI, "din", sys.argv[1])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

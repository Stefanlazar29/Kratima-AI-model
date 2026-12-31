#!/usr/bin/env python3
"""Generează pictograma Diez: diez (♯) alb pe gradient curcubeu/mov.

Produce diez.ico (multi-mărime 16..256, pentru scurtăturile Windows)
și diez.png (256). Cere Pillow; pe PC-ul lui Stefan pictograma vine
deja împachetată în instalator, scriptul e pentru regenerare.
"""
import colorsys, os

AICI = os.path.dirname(os.path.abspath(__file__))


def imagine(marime=256):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGBA", (marime, marime), (0, 0, 0, 0))
    px = img.load()
    for y in range(marime):
        for x in range(marime):
            t = (x + y) / (2 * marime)          # diagonală curcubeu
            r, g, b = colorsys.hsv_to_rgb(0.78 - 0.78 * t, 0.72, 0.95)
            px[x, y] = (int(r * 255), int(g * 255), int(b * 255), 255)
    # Colțuri rotunjite (mască)
    masca = Image.new("L", (marime, marime), 0)
    ImageDraw.Draw(masca).rounded_rectangle(
        [0, 0, marime - 1, marime - 1], radius=marime // 5, fill=255)
    img.putalpha(masca)
    d = ImageDraw.Draw(img)
    font = None
    for cale in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf"):
        if os.path.exists(cale):
            font = ImageFont.truetype(cale, int(marime * 0.78))
            break
    if font is None:
        font = ImageFont.load_default()
    d.text((marime / 2, marime / 2), "♯", font=font, fill=(255, 255, 255, 255),
           anchor="mm", stroke_width=max(1, marime // 64),
           stroke_fill=(60, 0, 90, 160))
    return img


def main():
    img = imagine(256)
    img.save(os.path.join(AICI, "diez.png"))
    img.save(os.path.join(AICI, "diez.ico"),
             sizes=[(16, 16), (24, 24), (32, 32), (48, 48),
                    (64, 64), (128, 128), (256, 256)])
    print("diez.ico + diez.png generate în", AICI)


if __name__ == "__main__":
    main()

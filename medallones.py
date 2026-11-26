"""Compone los tres medallones aromáticos (y un spray) en una sola imagen recortada:
assets/recortes/03-medallones-set.png"""
import sys

import cv2  # noqa: F401
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# Zonas medidas sobre la foto a 1500x2000 (se escalan x2 a la original)
KEEP = {
    "03a-medallon-cuadros": [(80, 900), (330, 860), (450, 760), (450, 560), (650, 560), (650, 820),
                             (700, 870), (770, 850), (830, 940), (1000, 1620), (930, 1680), (700, 1680),
                             (560, 1580), (360, 1760), (250, 1740), (60, 1120)],
    "03b-medallon-escoces": [(20, 1430), (300, 1180), (300, 880), (330, 770), (560, 830), (700, 900),
                             (820, 780), (990, 790), (995, 960), (860, 1000), (850, 1080),
                             (1100, 1300), (1400, 1690), (1330, 1710), (1100, 1480), (860, 1600), (400, 1600),
                             (20, 1520)],
    "03c-medallon-copos": [(0, 1700), (0, 1550), (300, 1000), (500, 960), (500, 770), (1060, 770),
                           (1092, 900), (1130, 1050), (1110, 1300), (1300, 1450), (1440, 1640), (1380, 1700), (1180, 1640),
                           (960, 1500), (560, 1450), (420, 1700)],
    "spray": [(1062, 700), (1390, 700), (1390, 1000), (1300, 1000), (1300, 1700), (985, 1700), (985, 1080),
              (1035, 1080), (1040, 1000), (1062, 1000)],
}
DISC = {"03a-medallon-cuadros": (496, 1320, 305, 305), "03b-medallon-escoces": (585, 1320, 245, 270),
        "03c-medallon-copos": (720, 1243, 243, 236)}
STRING = {"03a-medallon-cuadros": [(460, 560), (640, 560), (640, 760), (560, 940), (470, 940), (480, 760)],
          "03b-medallon-escoces": [(580, 840), (690, 840), (690, 940), (580, 940)]}
COLOR_RIBBON = {"03a-medallon-cuadros", "03b-medallon-escoces"}  # cintas de color (la de copos es blanca)


def poly_mask(pts, size):
    m = Image.new("L", (1500, 2000), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return np.array(m.resize(size, Image.BILINEAR))


def piece(photo, key, full=False):
    import cv2
    cut = Image.open(f"assets/recortes/{photo}.png").convert("RGBA")
    src = np.array(Image.open(f"assets/fotos/{photo}.jpg").convert("RGB"))
    a0 = np.array(cut.getchannel("A"))
    a = np.minimum(a0, poly_mask(KEEP[key], cut.size))
    if key in COLOR_RIBBON:  # deja solo lo que tiene color (cinta), no el blanco de la caja
        hsv = cv2.cvtColor(src, cv2.COLOR_RGB2HSV)
        col = ((hsv[:, :, 1] > 90) | (hsv[:, :, 2] < 90)).astype(np.uint8) * 255
        col = cv2.morphologyEx(col, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
        a = np.minimum(a, col)
    if key == "03b-medallon-escoces":  # dentro de los bucles se ve el papel liso de la caja
        g = cv2.cvtColor(src, cv2.COLOR_RGB2GRAY).astype(np.float32)
        mu = cv2.blur(g, (21, 21))
        sd = np.sqrt(np.maximum(cv2.blur(g * g, (21, 21)) - mu * mu, 0))
        tex = cv2.morphologyEx(((sd > 11) * 255).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        tex = cv2.erode(tex, np.ones((3, 3), np.uint8))
        top = np.zeros_like(a)
        top[: 2 * 1010] = 1
        a = np.where(top == 1, np.minimum(a, tex), a)
    if key in STRING:
        a = np.maximum(a, np.minimum(a0, poly_mask(STRING[key], cut.size)))
    if key in DISC:
        cx, cy, rx, ry = DISC[key]
        e = Image.new("L", (1500, 2000), 0)
        ImageDraw.Draw(e).ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
        e = np.array(e.resize(cut.size, Image.BILINEAR).filter(ImageFilter.GaussianBlur(2)))
        a = np.maximum(a, e)
    n, lab, stats, _ = cv2.connectedComponentsWithStats((a > 40).astype(np.uint8), 8)
    if n > 1:  # solo la región principal
        big = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
        a[lab != big] = 0
    a = cv2.GaussianBlur(a, (3, 3), 0)
    out = Image.fromarray(np.dstack([src, a]))
    if full:
        return out
    return out.crop(out.getchannel("A").getbbox())


if __name__ == "__main__":
    debug = "--debug" in sys.argv
    if debug:
        m = Image.new("RGB", (1600, 700), (30, 90, 170))
        for i, k in enumerate(KEEP):
            ph = "03a-medallon-cuadros" if k == "spray" else k
            p = piece(ph, k)
            p.thumbnail((390, 680))
            bg = Image.new("RGBA", p.size, (30, 90, 170, 255))
            bg.alpha_composite(p)
            m.paste(bg.convert("RGB"), (i * 400, 10))
        m.save("build/med_debug.jpg")
        sys.exit()

    keys = ["03a-medallon-cuadros", "03b-medallon-escoces", "03c-medallon-copos"]
    D = 440  # diámetro común del disco en la composición
    items = []
    for k in keys:
        full = piece(k, k, full=True)
        bx0, by0, bx1, by1 = full.getchannel("A").getbbox()
        im = full.crop((bx0, by0, bx1, by1))
        cx, cy, rx, ry = DISC[k]
        f = D / (2 * 2 * rx)
        im = im.resize((int(im.width * f), int(im.height * f)), Image.LANCZOS)
        items.append((im, ((2 * cx - bx0) * f, (2 * cy - by0) * f)))

    Wc, Hc = 1900, 1900
    can = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))

    def put(i, x, y):
        im, (dx, dy) = items[i]
        px, py = int(x - dx), int(y - dy)
        a = im.getchannel("A").filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * 0.5))
        sh = Image.new("RGBA", im.size, (5, 0, 2, 0))
        sh.putalpha(a)
        can.alpha_composite(sh, (px + 12, py + 24))
        can.alpha_composite(im, (px, py))

    # pirámide: escocés detrás arriba; copos delante derecha; cuadros delante izquierda
    put(1, 950, 560)
    put(2, 1320, 1080)
    put(0, 560, 1080)
    can = can.crop(can.getchannel("A").getbbox())
    can.save("assets/recortes/03-medallones-set.png")
    print("ok", can.size)

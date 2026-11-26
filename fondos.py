"""Fondos navideños dibujados por código (1080x1920). Genera build/fondos/*.png."""
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

W, H = 1080, 1920
BASE = 1300
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "fondos")


# ------------------------------------------------------------ utilidades
def vgrad(stops, w=W, h=H):
    col = Image.new("RGB", (1, h))
    for y in range(h):
        p = y / (h - 1)
        for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
            if p0 <= p <= p1:
                k = (p - p0) / (p1 - p0 or 1)
                col.putpixel((0, y), tuple(int(c0[i] + (c1[i] - c0[i]) * k) for i in range(3)))
                break
    return col.resize((w, h)).convert("RGBA")


def glow(img, cx, cy, r, color, alpha):
    s = int(r * 5.2) + 8
    m = Image.new("L", (s, s), 0)
    ImageDraw.Draw(m).ellipse((s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r), fill=int(alpha))
    m = m.filter(ImageFilter.GaussianBlur(r * 0.45))
    g = Image.new("RGBA", (s, s), color + (0,))
    g.putalpha(m)
    paste(img, g, cx - s / 2, cy - s / 2)


def paste(dst, im, x, y):
    x, y = int(x), int(y)
    sx, sy = max(0, -x), max(0, -y)
    if sx >= im.width or sy >= im.height or x >= dst.width or y >= dst.height:
        return
    dst.alpha_composite(im, (x + sx, y + sy), (sx, sy, min(im.width, dst.width - x), min(im.height, dst.height - y)))


def bokeh(img, rnd, n, colors, rr, box, aa, edge=0.12):
    x0, y0, x1, y1 = box
    for _ in range(n):
        r = rnd.uniform(*rr)
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        s = int(r * 2 + 40)
        m = Image.new("L", (s, s), 0)
        a = rnd.uniform(*aa)
        d = ImageDraw.Draw(m)
        d.ellipse((20, 20, 20 + 2 * r, 20 + 2 * r), fill=int(a))
        d.ellipse((20 + r * 0.12, 20 + r * 0.12, 20 + 2 * r - r * 0.12, 20 + 2 * r - r * 0.12), fill=int(a * 0.82))
        m = m.filter(ImageFilter.GaussianBlur(max(1.2, r * edge)))
        c = Image.new("RGBA", (s, s), rnd.choice(colors) + (0,))
        c.putalpha(m)
        paste(img, c, x - s / 2, y - s / 2)


def bulbs(img, rnd, pts, colors, r=7):
    for (x, y) in pts:
        col = rnd.choice(colors)
        glow(img, x, y, r * 4.5, col, 120)
        glow(img, x, y, r * 1.6, col, 230)
        glow(img, x, y, r * 0.7, (255, 250, 235), 255)


def catenary(x0, y0, x1, y1, sag, n):
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)))
    return pts


def pine_tree(d, rnd, cx, base, h, w, color, snow=None, tiers=6):
    th = h / tiers
    for i in range(tiers):
        yb = base - i * th * 0.82
        half = w / 2 * (1 - i / (tiers + 0.6))
        apex = yb - th * 1.35
        pts = [(cx - half, yb)]
        for k in range(1, 6):  # borde inferior dentado
            pts.append((cx - half + 2 * half * k / 6, yb - rnd.uniform(0, th * 0.18)))
        pts += [(cx + half, yb), (cx, apex)]
        if snow:
            d.polygon([(x, y - th * 0.08) for x, y in pts], fill=snow)
        d.polygon(pts, fill=color)
    d.polygon([(cx - w * 0.04, base), (cx + w * 0.04, base), (cx, base - th)], fill=color)


def fir_branch(layer, rnd, x0, y0, ang, length, depth=0, dark=1.0):
    d = ImageDraw.Draw(layer)
    steps = int(length / 9)
    x, y = x0, y0
    a = ang
    bend = rnd.uniform(-0.25, 0.25) / max(steps, 1)
    pts = []
    for i in range(steps):
        x += math.cos(a) * 9
        y += math.sin(a) * 9
        a += bend
        pts.append((x, y, a, i / steps))
    d.line([(x0, y0)] + [(p[0], p[1]) for p in pts], fill=(58, 38, 22, 255), width=max(2, int(7 - depth * 3)))
    for x, y, a, p in pts:
        nl = (46 - 20 * p) * (0.75 if depth else 1)
        for side in (-1, 1):
            for _ in range(2):
                na = a + side * rnd.uniform(0.75, 1.15) + rnd.uniform(-0.1, 0.1)
                g = rnd.randint(70, 120)
                col = (int(rnd.randint(14, 34) * dark), int(g * dark), int(rnd.randint(36, 58) * dark), 255)
                l = nl * rnd.uniform(0.8, 1.15)
                d.line((x, y, x + math.cos(na) * l, y + math.sin(na) * l), fill=col, width=3)
        if depth == 0 and rnd.random() < 0.16 and p < 0.75:
            fir_branch(layer, rnd, x, y, a + rnd.choice([-1, 1]) * rnd.uniform(0.5, 0.9),
                       length * (1 - p) * 0.5, 1, dark)
    # punta
    for _ in range(6):
        na = a + rnd.uniform(-0.5, 0.5)
        d.line((x, y, x + math.cos(na) * 28, y + math.sin(na) * 28), fill=(30, 105, 50, 255), width=3)


def bauble(img, cx, cy, r, color, string_to=None):
    if string_to:
        ImageDraw.Draw(img).line((cx, cy - r, cx, string_to), fill=(200, 170, 110, 255), width=2)
    s = int(r * 2 + 20)
    ball = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    m = Image.new("L", (s * 3, s * 3), 0)
    ImageDraw.Draw(m).ellipse((30, 30, 30 + r * 6, 30 + r * 6), fill=255)
    m = m.resize((s, s), Image.LANCZOS)
    dark = tuple(int(c * 0.35) for c in color)
    body = Image.new("RGBA", (s, s), dark + (255,))
    lit = Image.new("L", (s, s), 0)
    ImageDraw.Draw(lit).ellipse((10 + r * 0.1, 10 + r * 0.05, 10 + r * 1.6, 10 + r * 1.55), fill=255)
    lit = lit.filter(ImageFilter.GaussianBlur(r * 0.35))
    body = Image.composite(Image.new("RGBA", (s, s), color + (255,)), body, lit)
    hl = Image.new("L", (s, s), 0)
    ImageDraw.Draw(hl).ellipse((10 + r * 0.45, 10 + r * 0.35, 10 + r * 0.85, 10 + r * 0.65), fill=230)
    hl = hl.filter(ImageFilter.GaussianBlur(r * 0.08))
    body = Image.composite(Image.new("RGBA", (s, s), (255, 250, 240, 255)), body, hl)
    ball.paste(body, (0, 0), m)
    paste(img, ball, cx - s / 2, cy - s / 2)
    cap = Image.new("RGBA", (int(r * 0.5), int(r * 0.32)), (214, 176, 96, 255))
    paste(img, cap, cx - cap.width / 2, cy - r - cap.height * 0.6)


def wood_floor(img, rnd, top, tone=(118, 66, 34)):
    fl = Image.new("RGBA", (W, H - top), tone + (255,))
    d = ImageDraw.Draw(fl)
    vp = (W / 2, -900)
    xs = list(range(-1400, W + 1500, 150))
    for i, xb in enumerate(xs):
        k = rnd.uniform(0.78, 1.12)
        col = tuple(int(c * k) for c in tone) + (255,)
        xb2 = xb + 150
        hh = H - top
        def at(xbot, y):
            t = (y + 900) / (hh + 900)
            return vp[0] + (xbot - vp[0]) * t
        d.polygon([(at(xb, 0), 0), (at(xb2, 0), 0), (xb2, hh), (xb, hh)], fill=col)
        for _ in range(10):  # vetas
            u = rnd.uniform(0.05, 0.95)
            xa = xb + 150 * u
            gcol = tuple(int(c * rnd.uniform(0.7, 0.9)) for c in col[:3]) + (110,)
            d.line((at(xa, 0), 0, xa, hh), fill=gcol, width=1)
        d.line((at(xb, 0), 0, xb, hh), fill=(40, 20, 10, 255), width=2)
    fl = fl.filter(ImageFilter.GaussianBlur(1.2))
    shade = vgrad([(0, (0, 0, 0)), (1, (0, 0, 0))], W, H - top)
    m = Image.linear_gradient("L").resize((W, H - top)).point(lambda v: int(150 - v * 0.35))
    shade.putalpha(m)
    fl.alpha_composite(shade)
    img.alpha_composite(fl, (0, top))
    # brillo del barniz detrás de la pieza
    glow(img, W / 2, top + 60, 380, (255, 190, 120), 45)


def snow_ground(img, rnd, top, c1=(232, 238, 250), c2=(150, 168, 205)):
    g = vgrad([(0, c1), (1, c2)], W, H - top)
    m = Image.new("L", (W, H - top), 0)
    d = ImageDraw.Draw(m)
    pts = [(0, 40)]
    for x in range(0, W + 60, 60):
        pts.append((x, 30 + 22 * math.sin(x / 170) + rnd.uniform(-6, 6)))
    pts += [(W, H), (0, H)]
    d.polygon(pts, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(3))
    g.putalpha(m)
    img.alpha_composite(g, (0, top - 40))
    for _ in range(140):  # destellos de nieve
        x, y = rnd.uniform(0, W), rnd.uniform(top, H)
        glow(img, x, y, rnd.uniform(1.5, 4), (255, 255, 255), rnd.uniform(120, 230))


def stars(img, rnd, n, box, col=(255, 250, 235)):
    for _ in range(n):
        x, y = rnd.uniform(box[0], box[2]), rnd.uniform(box[1], box[3])
        glow(img, x, y, rnd.uniform(1, 3), col, rnd.uniform(90, 230))


def star_shape(img, cx, cy, r, color, alpha=255):
    s = int(r * 2 + 8)
    m = Image.new("L", (s * 3, s * 3), 0)
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r * 3 if i % 2 == 0 else r * 3 * 0.42
        pts.append((s * 1.5 + math.cos(a) * rr, s * 1.5 + math.sin(a) * rr))
    ImageDraw.Draw(m).polygon(pts, fill=alpha)
    m = m.resize((s, s), Image.LANCZOS)
    c = Image.new("RGBA", (s, s), color + (0,))
    c.putalpha(m)
    paste(img, c, cx - s / 2, cy - s / 2)


# ------------------------------------------------------------ escenarios
def bosque_nevado():
    rnd = random.Random(1)
    img = vgrad([(0, (8, 14, 36)), (0.45, (24, 40, 78)), (0.66, (58, 82, 128)), (1, (40, 55, 90))])
    stars(img, rnd, 160, (0, 0, W, 900))
    glow(img, 800, 330, 260, (190, 210, 255), 70)
    glow(img, 800, 330, 70, (245, 248, 255), 255)
    layers = [((92, 112, 150), (150, 170, 205), 1060, (260, 380), 9, 5),
              ((52, 70, 108), (190, 205, 230), 1150, (380, 560), 7, 3),
              ((22, 34, 60), (235, 242, 252), 1240, (560, 820), 5, 1)]
    for col, snow, base, hr, n, blur in layers:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        xs = sorted(rnd.uniform(-80, W + 80) for _ in range(n))
        for x in xs:
            if base == 1240 and 260 < x < 820:  # deja hueco en el centro
                continue
            h = rnd.uniform(*hr)
            pine_tree(d, rnd, x, base + rnd.uniform(-10, 20), h, h * 0.55, col + (255,), snow + (255,))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur)))
        fog = Image.new("RGBA", (W, 240), (120, 140, 180, 0))
        fm = Image.linear_gradient("L").resize((W, 240)).point(lambda v: int(v * 0.25))
        fog.putalpha(fm)
        img.alpha_composite(fog, (0, base - 230))
    snow_ground(img, rnd, BASE - 50)
    return img


def arbol_luces():
    rnd = random.Random(2)
    img = vgrad([(0, (34, 16, 10)), (0.6, (58, 28, 16)), (1, (20, 8, 4))])
    # árbol grande desenfocado a la derecha
    tree = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pine_tree(ImageDraw.Draw(tree), rnd, 830, 1260, 1050, 760, (22, 52, 30, 255), None, 7)
    img.alpha_composite(tree.filter(ImageFilter.GaussianBlur(14)))
    for _ in range(95):
        y = rnd.uniform(260, 1240)
        half = (y - 210) / 1050 * 380
        x = 830 + rnd.uniform(-half, half)
        bokeh(img, rnd, 1, [(255, 196, 110), (255, 220, 160), (255, 120, 80), (255, 236, 200)], (14, 34),
              (x, y, x, y), (90, 200))
    glow(img, 830, 230, 60, (255, 220, 150), 200)
    # resplandor cálido a la izquierda (chimenea fuera de cuadro)
    glow(img, 60, 1000, 520, (255, 120, 50), 70)
    bokeh(img, rnd, 18, [(255, 190, 120), (255, 150, 90)], (40, 90), (0, 200, 500, 1150), (25, 60))
    wood_floor(img, rnd, BASE - 70)
    return img


def negro_oro():
    rnd = random.Random(3)
    img = vgrad([(0, (8, 7, 6)), (0.6, (24, 20, 14)), (1, (5, 4, 3))])
    glow(img, W / 2, 760, 560, (190, 150, 80), 60)
    bokeh(img, rnd, 40, [(232, 190, 110), (255, 220, 150), (200, 160, 90)], (18, 85), (0, 0, W, BASE), (30, 110))
    for _ in range(22):
        star_shape(img, rnd.uniform(40, W - 40), rnd.uniform(140, 1150), rnd.uniform(6, 16), (226, 188, 108),
                   int(rnd.uniform(90, 200)))
    # confeti dorado
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _ in range(260):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        r = rnd.uniform(1.5, 4)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(230, 190, 110, int(rnd.uniform(60, 200))))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.6)))
    # suelo negro brillante
    fl = vgrad([(0, (26, 22, 16)), (1, (2, 2, 2))], W, H - BASE + 40)
    img.alpha_composite(fl, (0, BASE - 40))
    glow(img, W / 2, BASE + 10, 420, (230, 190, 110), 40)
    return img


def ramas_abeto():
    rnd = random.Random(4)
    img = vgrad([(0, (10, 36, 22)), (0.5, (22, 62, 38)), (1, (6, 20, 12))])
    glow(img, W / 2, 820, 520, (255, 220, 150), 55)
    bokeh(img, rnd, 30, [(255, 214, 140), (255, 120, 90), (240, 240, 220)], (16, 70), (0, 0, W, H), (25, 90))
    far = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for x0, y0, a in [(-40, 700, -0.3), (W + 40, 820, math.pi + 0.35), (-40, 1250, 0.2), (W + 40, 1350, math.pi - 0.2)]:
        fir_branch(far, rnd, x0, y0, a, 420, dark=0.6)
    img.alpha_composite(far.filter(ImageFilter.GaussianBlur(6)))
    near = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for x0, y0, a, l in [(-60, 120, 0.35, 620), (W + 60, 60, math.pi - 0.4, 640), (-60, 330, 0.05, 420),
                         (W + 60, 300, math.pi - 0.05, 400), (-60, 1600, -0.35, 560), (W + 60, 1680, math.pi + 0.4, 580)]:
        fir_branch(near, rnd, x0, y0, a, l)
    near = near.filter(ImageFilter.GaussianBlur(1.1))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh.putalpha(near.getchannel("A").filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.5)))
    img.alpha_composite(sh, (0, 0))
    img.alpha_composite(near)
    for cx, cy, r, col, top in [(250, 470, 52, (196, 28, 36), 300), (880, 430, 46, (218, 172, 80), 260),
                                (130, 640, 34, (218, 172, 80), 430), (735, 560, 30, (196, 28, 36), 330),
                                (960, 650, 38, (196, 28, 36), 360)]:
        bauble(img, cx, cy, r, col, top)
    pts = catenary(-20, 250, W + 20, 230, 140, 16)
    ImageDraw.Draw(img).line(pts, fill=(40, 30, 20, 255), width=2)
    bulbs(img, rnd, pts[1:-1], [(255, 214, 140), (255, 236, 190)], 6)
    return img


def invierno_pastel():
    rnd = random.Random(5)
    img = vgrad([(0, (40, 44, 98)), (0.35, (104, 90, 158)), (0.58, (214, 160, 184)), (0.68, (246, 208, 196)),
                 (1, (200, 190, 220))])
    stars(img, rnd, 60, (0, 0, W, 500))
    glow(img, 300, 820, 330, (255, 225, 200), 80)
    for col, snow, base, hr, n, blur in [((150, 140, 190), (220, 215, 240), 1110, (200, 300), 8, 4),
                                         ((96, 92, 150), (240, 236, 252), 1200, (300, 450), 6, 2)]:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for _ in range(n):
            x = rnd.choice([rnd.uniform(-60, 250), rnd.uniform(830, W + 60)])
            h = rnd.uniform(*hr)
            pine_tree(d, rnd, x, base + rnd.uniform(-10, 20), h, h * 0.5, col + (255,), snow + (255,))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur)))
    # colinas
    hl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(hl)
    d.ellipse((-500, 1120, 700, 1700), fill=(226, 222, 244, 255))
    d.ellipse((350, 1150, 1600, 1750), fill=(214, 212, 238, 255))
    img.alpha_composite(hl.filter(ImageFilter.GaussianBlur(4)))
    snow_ground(img, rnd, BASE - 40, (240, 238, 252), (170, 168, 210))
    bokeh(img, rnd, 22, [(255, 240, 250), (255, 220, 235)], (10, 40), (0, 0, W, 1100), (30, 80))
    return img


def salon_guirnalda():
    rnd = random.Random(6)
    img = vgrad([(0, (40, 10, 16)), (0.55, (70, 18, 28)), (1, (22, 5, 9))])
    tree = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pine_tree(ImageDraw.Draw(tree), rnd, 190, 1270, 980, 640, (18, 54, 32, 255), None, 7)
    img.alpha_composite(tree.filter(ImageFilter.GaussianBlur(16)))
    for _ in range(70):
        y = rnd.uniform(330, 1250)
        half = (y - 290) / 980 * 320
        x = 190 + rnd.uniform(-half, half)
        bokeh(img, rnd, 1, [(255, 200, 120), (255, 90, 80), (255, 236, 200), (120, 200, 255)], (12, 30),
              (x, y, x, y), (100, 210))
    bokeh(img, rnd, 26, [(255, 200, 120), (255, 150, 110)], (30, 90), (500, 200, W, 1200), (25, 70))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for x0, y0, a, l in [(-60, 60, 0.12, 700), (W + 60, 40, math.pi - 0.12, 700)]:
        fir_branch(lay, rnd, x0, y0, a, l)
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.5)))
    pts = catenary(-20, 120, W + 20, 110, 150, 18)
    ImageDraw.Draw(img).line(pts, fill=(30, 22, 16, 255), width=2)
    bulbs(img, rnd, pts[1:-1], [(255, 210, 130), (255, 90, 80), (255, 236, 200)], 7)
    wood_floor(img, rnd, BASE - 70, (96, 52, 30))
    return img


SCENES = {
    "bosque_nevado": bosque_nevado,
    "arbol_luces": arbol_luces,
    "negro_oro": negro_oro,
    "ramas_abeto": ramas_abeto,
    "invierno_pastel": invierno_pastel,
    "salon_guirnalda": salon_guirnalda,
}


def get(name):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".png")
    if not os.path.exists(path):
        SCENES[name]().convert("RGB").save(path)
    return Image.open(path).convert("RGBA")


if __name__ == "__main__":
    for n in SCENES:
        p = os.path.join(OUT, n + ".png")
        if os.path.exists(p):
            os.remove(p)
        get(n)
        print("ok", n)

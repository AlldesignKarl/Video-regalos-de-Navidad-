"""Genera el vídeo promocional vertical (1080x1920) de regalos de Navidad.

Uso:  python3 render.py            -> build/video_regalos_navidad.mp4
      python3 render.py --preview  -> solo fotogramas de muestra en build/preview/
"""
import json
import math
import os
import subprocess
import sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
A = lambda *p: os.path.join(ROOT, "assets", *p)
W, H, FPS = 1080, 1920, 30
DUR = 38.0
XF = 0.6  # duración de los fundidos entre escenas

GOLD_STOPS = [(0.0, (246, 228, 172)), (0.45, (214, 172, 92)), (0.7, (190, 142, 62)), (1.0, (236, 204, 128))]
CREAM = (250, 243, 232)
SOFT = (226, 214, 200)
BURGUNDY = (58, 10, 22)

with open(os.path.join(ROOT, "contacto.json"), encoding="utf-8") as fh:
    CONTACT = json.load(fh)


def font(name, size):
    files = {
        "script": "great-vibes/great-vibes-latin-400-normal.woff",
        "serif": "playfair-display/playfair-display-latin-700-normal.woff",
        "serif600": "playfair-display/playfair-display-latin-600-normal.woff",
        "serif-it": "playfair-display/playfair-display-latin-400-italic.woff",
        "sans": "montserrat/montserrat-latin-400-normal.woff",
        "sans500": "montserrat/montserrat-latin-500-normal.woff",
        "sans600": "montserrat/montserrat-latin-600-normal.woff",
        "sans700": "montserrat/montserrat-latin-700-normal.woff",
    }
    return ImageFont.truetype(A("fonts", files[name]), size)


# ---------------------------------------------------------------- utilidades
def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def ease_io(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def gold_gradient(w, h):
    g = Image.new("RGB", (1, 256))
    for y in range(256):
        p = y / 255
        for (p0, c0), (p1, c1) in zip(GOLD_STOPS, GOLD_STOPS[1:]):
            if p0 <= p <= p1:
                k = (p - p0) / (p1 - p0)
                g.putpixel((0, y), tuple(int(c0[i] + (c1[i] - c0[i]) * k) for i in range(3)))
                break
    return g.resize((w, h), Image.BILINEAR)


def text_img(text, fnt, fill="gold", tracking=0, shadow=True, segments=None):
    """Devuelve RGBA recortado con el texto. segments=[(texto, color)] permite varios colores."""
    segs = segments or [(text, fill)]
    pad = 30
    widths = []
    for s, _ in segs:
        w = 0
        for ch in s:
            w += fnt.getlength(ch) + tracking
        widths.append(w)
    total = int(sum(widths) - tracking + 2 * pad) if segs else 1
    asc, desc = fnt.getmetrics()
    h = asc + desc + 2 * pad
    out = Image.new("RGBA", (max(total, 1), h), (0, 0, 0, 0))
    x = pad
    for (s, col), _w in zip(segs, widths):
        mask = Image.new("L", out.size, 0)
        d = ImageDraw.Draw(mask)
        xx = x
        for ch in s:
            d.text((xx, pad), ch, font=fnt, fill=255)
            xx += fnt.getlength(ch) + tracking
        if col == "gold":
            layer = gold_gradient(out.width, h).convert("RGBA")
        else:
            layer = Image.new("RGBA", out.size, col + (255,))
        layer.putalpha(mask)
        out = Image.alpha_composite(out, layer)
        x = xx
    if shadow:
        a = out.getchannel("A").filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * 0.55))
        sh = Image.new("RGBA", out.size, (10, 2, 4, 0))
        sh.putalpha(a)
        base = Image.new("RGBA", out.size, (0, 0, 0, 0))
        base.alpha_composite(sh, (0, 3))
        out = Image.alpha_composite(base, out)
    bbox = out.getbbox() or (0, 0, 1, 1)
    return out.crop(bbox)


def fit_text(text, name, size, max_w, **kw):
    while True:
        im = text_img(text, font(name, size), **kw)
        if im.width <= max_w or size < 20:
            return im
        size -= 2


def with_alpha(im, a):
    if a >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im


def paste(dst, im, x, y, a=1.0):
    """Composita im en dst (posición float, se recorta en los bordes)."""
    if a <= 0.003:
        return
    im = with_alpha(im, a)
    x, y = int(round(x)), int(round(y))
    sx, sy = max(0, -x), max(0, -y)
    if sx >= im.width or sy >= im.height or x >= dst.width or y >= dst.height:
        return
    dst.alpha_composite(im, (x + sx, y + sy), (sx, sy, min(im.width, dst.width - x), min(im.height, dst.height - y)))


def paste_c(dst, im, cx, y, a=1.0):
    paste(dst, im, cx - im.width / 2, y, a)


def reveal(dst, im, cx, y, t, start, dur=0.8, dy=34):
    p = ease_out((t - start) / dur)
    paste_c(dst, im, cx, y + (1 - p) * dy, p)


def cover(im, w, h):
    s = max(w / im.width, h / im.height)
    im = im.resize((math.ceil(im.width * s), math.ceil(im.height * s)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def rounded_mask(w, h, r, ss=3):
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1), r * ss, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def gold_line(w, thick=3):
    m = Image.new("L", (w, thick + 12), 0)
    d = ImageDraw.Draw(m)
    for x in range(w):  # se desvanece hacia los extremos
        v = int(255 * min(1, (1 - abs(2 * x / w - 1)) * 2.2))
        d.line((x, 6, x, 6 + thick - 1), fill=v)
    g = gold_gradient(w, thick + 12).convert("RGBA")
    g.putalpha(m)
    return g


def diamond(size=18):
    ss = 4
    m = Image.new("L", (size * ss, size * ss), 0)
    s = size * ss
    ImageDraw.Draw(m).polygon([(s / 2, 0), (s, s / 2), (s / 2, s), (0, s / 2)], fill=255)
    m = m.resize((size, size), Image.LANCZOS)
    g = gold_gradient(size, size).convert("RGBA")
    g.putalpha(m)
    return g


def divider(w=560):
    line = gold_line(w, 2)
    d = diamond(22)
    out = Image.new("RGBA", (w, 30), (0, 0, 0, 0))
    out.alpha_composite(line, (0, 15 - line.height // 2))
    clear = Image.new("RGBA", (60, 30), (0, 0, 0, 0))
    out.paste(clear, (w // 2 - 30, 0))
    out.alpha_composite(d, (w // 2 - 11, 4))
    return out


def radial_bg(c_in=(92, 16, 34), c_out=(22, 4, 10)):
    small = Image.new("RGB", (108, 192))
    px = small.load()
    for y in range(192):
        for x in range(108):
            dx, dy = (x - 54) / 70, (y - 80) / 120
            k = min(1, math.sqrt(dx * dx + dy * dy))
            k = k ** 1.4
            px[x, y] = tuple(int(c_in[i] + (c_out[i] - c_in[i]) * k) for i in range(3))
    return small.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(8)).convert("RGBA")


def blurred_bg(photo, dark=0.62):
    small = cover(photo, W // 4, H // 4).filter(ImageFilter.GaussianBlur(9))
    big = small.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(4))
    tint = Image.new("RGB", (W, H), (30, 6, 12))
    return Image.blend(big, tint, dark).convert("RGBA")


def vignette():
    m = Image.new("L", (108, 192), 0)
    px = m.load()
    for y in range(192):
        for x in range(108):
            dx, dy = (x - 54) / 54, (y - 96) / 96
            px[x, y] = int(min(255, max(0, (math.sqrt(dx * dx + dy * dy) - 0.55) * 380)))
    m = m.resize((W, H), Image.BICUBIC)
    v = Image.new("RGBA", (W, H), (8, 1, 3, 0))
    v.putalpha(m)
    return v


def frame_border():
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((34, 34, W - 35, H - 35), 22, outline=120, width=2)
    g = gold_gradient(W, H).convert("RGBA")
    g.putalpha(m)
    ov.alpha_composite(g)
    return ov


def glow_sprite(r):
    s = int(r * 6) + 2
    m = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(m)
    c = s / 2
    d.ellipse((c - r * 1.1, c - r * 1.1, c + r * 1.1, c + r * 1.1), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(r * 0.9))
    core = Image.new("L", (s, s), 0)
    ImageDraw.Draw(core).ellipse((c - r * 0.45, c - r * 0.45, c + r * 0.45, c + r * 0.45), fill=255)
    m = Image.composite(Image.new("L", (s, s), 255), m, core.filter(ImageFilter.GaussianBlur(max(0.6, r * 0.25))))
    spr = Image.new("RGBA", (s, s), (255, 226, 160, 0))
    spr.putalpha(m)
    return spr


def logo_badge(size):
    im = Image.open(A("logo-alldesign-karl.jpg")).convert("RGB")
    cx, cy, r = 540, 560, 492
    im = im.crop((cx - r, cy - r, cx + r, cy + r)).resize((size, size), Image.LANCZOS).convert("RGBA")
    im.putalpha(rounded_mask(size, size, size // 2))
    pad = 40
    out = Image.new("RGBA", (size + 2 * pad, size + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("L", out.size, 0)
    ImageDraw.Draw(sh).ellipse((pad, pad + 10, pad + size, pad + size + 10), fill=170)
    shl = Image.new("RGBA", out.size, (0, 0, 0, 0))
    shl.putalpha(sh.filter(ImageFilter.GaussianBlur(18)))
    out.alpha_composite(shl)
    ring = Image.new("L", (out.width * 3, out.height * 3), 0)
    ImageDraw.Draw(ring).ellipse(((pad - 6) * 3, (pad - 6) * 3, (pad + size + 6) * 3, (pad + size + 6) * 3),
                                 outline=255, width=9)
    g = gold_gradient(out.width, out.height).convert("RGBA")
    g.putalpha(ring.resize(out.size, Image.LANCZOS))
    out.alpha_composite(g)
    out.alpha_composite(im, (pad, pad))
    return out


# ---------------------------------------------------------------- iconos
def icon(kind, size=74):
    ss = 4
    S = size * ss
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    lw = int(S * 0.045)
    d.ellipse((lw, lw, S - lw, S - lw), outline=255, width=lw)
    c = S / 2
    u = S * 0.2
    if kind == "email":
        box = (c - u * 1.25, c - u * 0.85, c + u * 1.25, c + u * 0.85)
        d.rounded_rectangle(box, int(u * 0.18), outline=255, width=lw)
        d.line((box[0] + lw, box[1] + lw, c, c + u * 0.15, box[2] - lw, box[1] + lw), fill=255, width=lw, joint="curve")
    elif kind == "tienda":
        body = (c - u * 1.0, c - u * 0.45, c + u * 1.0, c + u * 1.2)
        d.rounded_rectangle(body, int(u * 0.2), outline=255, width=lw)
        d.arc((c - u * 0.55, c - u * 1.25, c + u * 0.55, c + u * 0.35), 180, 360, fill=255, width=lw)
    elif kind == "instagram":
        box = (c - u * 1.15, c - u * 1.15, c + u * 1.15, c + u * 1.15)
        d.rounded_rectangle(box, int(u * 0.6), outline=255, width=lw)
        d.ellipse((c - u * 0.52, c - u * 0.52, c + u * 0.52, c + u * 0.52), outline=255, width=lw)
        r = u * 0.13
        d.ellipse((c + u * 0.62 - r, c - u * 0.62 - r, c + u * 0.62 + r, c - u * 0.62 + r), fill=255)
    elif kind == "telefono":
        box = (c - u * 0.7, c - u * 1.25, c + u * 0.7, c + u * 1.25)
        d.rounded_rectangle(box, int(u * 0.3), outline=255, width=lw)
        d.line((c - u * 0.25, c + u * 0.9, c + u * 0.25, c + u * 0.9), fill=255, width=lw)
    m = m.resize((size, size), Image.LANCZOS)
    g = gold_gradient(size, size).convert("RGBA")
    g.putalpha(m)
    return g


# ---------------------------------------------------------------- escenas
BASE = 1300            # línea del "suelo" donde se apoyan las piezas
BOX_TOP, BOX_W = 290, 860
BOX_H = BASE - BOX_TOP


def load_cut(photo):
    im = Image.open(A("recortes", photo[:-4] + ".png")).convert("RGBA")
    a = im.getchannel("A").filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.7))
    a = a.point(lambda v: 0 if v < 12 else v)
    im.putalpha(a)
    return im.crop(a.getbbox())


def prep_sprite(cut, s, float_mode):
    img = cut.resize((max(1, int(cut.width * s)), max(1, int(cut.height * s))), Image.LANCZOS)
    sp = dict(img=img, float=float_mode)
    if float_mode:
        pad = 60
        a = Image.new("L", (img.width + 2 * pad, img.height + 2 * pad), 0)
        a.paste(img.getchannel("A"), (pad, pad))
        a = a.filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * 0.7))
        sh = Image.new("RGBA", a.size, (6, 0, 3, 0))
        sh.putalpha(a)
        sp["shadow"] = sh
    else:
        rh = min(130, img.height)
        fl = img.transpose(Image.FLIP_TOP_BOTTOM).crop((0, 0, img.width, rh))
        grad = Image.linear_gradient("L").resize((1, rh)).point(lambda v: int((255 - v) * 0.2))
        grad = grad.resize((img.width, rh))
        from PIL import ImageChops
        fl.putalpha(ImageChops.multiply(fl.getchannel("A"), grad))
        sp["refl"] = fl.filter(ImageFilter.GaussianBlur(1.5))
    return sp


def stage_bg(floor=True):
    bg = radial_bg(c_in=(112, 22, 40), c_out=(20, 3, 9))
    halo = Image.new("L", (1100, 1100), 0)
    ImageDraw.Draw(halo).ellipse((150, 150, 950, 950), fill=95)
    halo = halo.filter(ImageFilter.GaussianBlur(150))
    hl = Image.new("RGBA", halo.size, (255, 196, 120, 0))
    hl.putalpha(halo)
    bg.alpha_composite(hl, (W // 2 - 550, (800 if floor else 420) - 550))
    if floor:
        m = Image.new("L", (1, H), 0)
        for y in range(H):
            m.putpixel((0, y), int(min(1, max(0, (y - BASE + 30) / 380)) * 150))
        fl = Image.new("RGBA", (W, H), (10, 2, 5, 0))
        fl.putalpha(m.resize((W, H)))
        bg.alpha_composite(fl)
        spot = Image.new("L", (W, 400), 0)
        ImageDraw.Draw(spot).ellipse((90, 120, W - 90, 280), fill=70)
        spot = spot.filter(ImageFilter.GaussianBlur(45))
        sl = Image.new("RGBA", spot.size, (255, 200, 150, 0))
        sl.putalpha(spot)
        bg.alpha_composite(sl, (0, BASE - 200))
        line = gold_line(980, 2)
        bg.alpha_composite(with_alpha(line, 0.35), ((W - 980) // 2, BASE - line.height // 2))
    return bg


def bokeh_layer():
    import random
    rnd = random.Random(5)
    lay = Image.new("RGBA", (W + 560, H), (0, 0, 0, 0))
    for _ in range(34):
        r = rnd.uniform(22, 110)
        x, y = rnd.uniform(0, W + 560), rnd.uniform(-50, BASE + 80)
        col = rnd.choice([(255, 206, 130), (255, 206, 130), (255, 150, 120), (255, 238, 210)])
        m = Image.new("L", (int(r * 2 + 40), int(r * 2 + 40)), 0)
        ImageDraw.Draw(m).ellipse((20, 20, 20 + 2 * r, 20 + 2 * r), fill=int(rnd.uniform(28, 80)))
        m = m.filter(ImageFilter.GaussianBlur(max(2, r * 0.12)))
        c = Image.new("RGBA", m.size, col + (0,))
        c.putalpha(m)
        lay.alpha_composite(c, (int(x - r - 20), int(y - r - 20)) if x - r - 20 >= 0 and y - r - 20 >= 0 else (int(max(0, x)), int(max(0, y))))
    return lay.filter(ImageFilter.GaussianBlur(2))


def contact_shadow():
    m = Image.new("L", (400, 70), 0)
    ImageDraw.Draw(m).ellipse((20, 18, 380, 52), fill=210)
    m = m.filter(ImageFilter.GaussianBlur(12))
    c = Image.new("RGBA", m.size, (4, 0, 2, 0))
    c.putalpha(m)
    return c

PRODUCTS = [
    dict(file=["01-copo-amatista.jpg", "09-copo-rojo-negro.jpg"], label="ELIGE TU ESTILO", title="Pilarica de Piedras Preciosas", bg="bosque_nevado", fx="snow", plate=(8, 14, 34),
         sub=None, names=["Morado", "Rojo y negro"],
         z=(1.0, 1.07), c=((0.5, 0.52), (0.52, 0.47))),
    dict(file=["02a-vela-angel-lado.jpg", "02b-vela-angel-frente.jpg"], label="VELAS ARTESANALES", title="Vela Ángel", bg="arbol_luces", fx="bokeh", plate=(20, 8, 4), sub="Luz y calidez para tu hogar",
         z=(1.0, 1.07), c=((0.5, 0.55), (0.48, 0.45))),
    dict(file="08-vela-negra-oro.jpg", label="EDICIÓN DORADA", title="Vela Noche Dorada", bg="negro_oro", fx="bokeh", plate=(6, 5, 4), sub="Pan de oro y cristales",
         z=(1.0, 1.07), c=((0.5, 0.5), (0.5, 0.44))),
    dict(file="03-medallones-set.jpg", label="FRAGANCIAS PARA EL HOGAR", title="Medallones Aromáticos",
         bg="ramas_abeto", fx="none", plate=(6, 20, 12), sub="Ambientadores con lazo navideño",
         mode="float", z=(1.0, 1.07), c=None),
    dict(file=["04-osito-azul.jpg", "05-osito-rosa.jpg", "06-osito-verde.jpg"], label="ELIGE TU COLOR", bg="invierno_pastel", fx="snow", plate=(30, 28, 66),
         title="Osito en Globo", sub=None, names=["Azul", "Rosa", "Verde"], z=(1.0, 1.07), c=((0.5, 0.5), (0.5, 0.46))),
    dict(file="07-resina-rosas.jpg", label="PILARICA DE RESINA", title="Flores encapsuladas en resina", bg="salon_guirnalda", fx="bokeh", plate=(22, 5, 9), sub="Rosas naturales y pan de oro",
         z=(1.07, 1.0), c=((0.5, 0.44), (0.5, 0.5))),
]

# (tipo, índice, inicio, fin)
TIMELINE = [("intro", None, 0.0, 3.0)]
t0 = 3.0 - XF
for i, dur in enumerate([3.4, 3.2, 2.8, 2.8, 3.8, 2.8]):
    TIMELINE.append(("product", i, t0, t0 + dur))
    t0 += dur - XF
TIMELINE.append(("creadores", None, t0, t0 + 4.4))
t0 += 4.4 - XF
TIMELINE.append(("custom", None, t0, t0 + 3.6))
t0 += 3.6 - XF
TIMELINE.append(("b2b", None, t0, t0 + 7.0))   # tiendas: unos 7 s en pantalla
t0 += 7.0 - XF
TIMELINE.append(("outro", None, t0, DUR))

S = {}  # recursos precalculados (por proceso)


def build():
    if S:
        return
    S["radial"] = radial_bg()
    S["vign"] = vignette()
    S["border"] = frame_border()
    S["sprites"] = [glow_sprite(r) for r in (2, 3, 4, 5, 7)]
    S["contact"] = contact_shadow()
    S["header"] = text_img("Regalos de Navidad", font("script", 84))
    S["div"] = divider(520)
    S["div_s"] = divider(300)

    S["stage"] = stage_bg()
    S["plain"] = stage_bg(floor=False)
    S["bokeh"] = bokeh_layer()
    S["bokeh_soft"] = with_alpha(S["bokeh"], 0.55)
    S["snow_spr"] = []
    for r in (2, 3, 4, 6):
        sp = glow_sprite(r)
        wsp = Image.new("RGBA", sp.size, (255, 255, 255, 0))
        wsp.putalpha(sp.getchannel("A"))
        S["snow_spr"].append(wsp)
    import random as _r
    rr = _r.Random(23)
    S["snow"] = [dict(x=rr.uniform(0, W), y=rr.uniform(0, H), v=rr.uniform(60, 150), amp=rr.uniform(10, 40),
                      w=rr.uniform(0.4, 1.1), ph=rr.uniform(0, 6.28), s=rr.choice([0, 0, 1, 1, 2, 3]),
                      a=rr.uniform(0.45, 0.95)) for _ in range(110)]
    prods = []
    for p in PRODUCTS:
        files = p["file"] if isinstance(p["file"], list) else [p["file"]]
        float_mode = p.get("mode") == "float"
        bw_, bh_ = (900, 900) if float_mode else (BOX_W, BOX_H)
        zmax = max(p["z"])
        cuts = [load_cut(f) for f in files]
        s = min(min(bw_ / c.width, bh_ / c.height) for c in cuts) * zmax
        vars_ = [prep_sprite(c, s, float_mode) for c in cuts]
        el = dict(
            vars=vars_, zmax=zmax, float=float_mode, bg=scene_bg(p),
            label=text_img(p["label"], font("sans600", 28), tracking=7, shadow=True),
            title=fit_text(p["title"], "serif", 78, 900, fill=CREAM),
        )
        if p["sub"]:
            el["sub"] = [fit_text(p["sub"], "serif-it", 42, 900, fill=SOFT)]
        else:
            names = p["names"]
            subs = []
            for k in range(len(names)):
                segs = []
                for j, n in enumerate(names):
                    segs.append((n, "gold" if j == k else (160, 146, 136)))
                    if j < len(names) - 1:
                        segs.append(("   ·   ", (160, 146, 136)))
                subs.append(text_img("", font("sans600", 38), segments=segs, tracking=2))
            el["sub"] = subs
        prods.append(el)
    S["prods"] = prods

    # Personalización: los tres ositos recortados
    minis = []
    cuts = [load_cut(f) for f in ["04-osito-azul.jpg", "05-osito-rosa.jpg", "06-osito-verde.jpg"]]
    s = min(min(300 / c.width, 430 / c.height) for c in cuts)
    for c in cuts:
        minis.append(prep_sprite(c, s, False))
    S["minis"] = minis
    S["c_title"] = text_img("Personalizables", font("script", 150))
    # Creadores (madre e hijo)
    cr = Image.open(A("recortes", "creadores.png")).convert("RGBA")
    f = 1000 / cr.width
    S["cr_img"] = cr.resize((int(cr.width * f * 1.05), int(cr.height * f * 1.05)), Image.LANCZOS)
    crbg = scene_bg({"bg": "salon_guirnalda", "plate": (22, 5, 9)})
    m = Image.new("L", (1, H), 0)
    for yy in range(H):
        m.putpixel((0, yy), int(255 * 0.7 * min(1.0, max(0.0, (yy - 1080) / 220))))
    pl = Image.new("RGBA", (W, H), (22, 5, 9, 0))
    pl.putalpha(m.resize((W, H)))
    crbg.alpha_composite(pl)
    S["cr_bg"] = crbg
    S["cr_k"] = text_img("DETRÁS DE CADA PIEZA", font("sans600", 30), tracking=8, shadow=True)
    S["cr_t"] = text_img("Madre e hijo", font("script", 160))
    S["cr_s1"] = fit_text("Artesanía aragonesa,", "serif-it", 50, 940, fill=CREAM)
    S["cr_s2"] = fit_text("hecha a mano y con mucho mimo", "serif-it", 50, 940, fill=CREAM)
    # Diapositiva para tiendas: letra grande para que se lea bien en el móvil
    S["b_ico"] = icon("tienda", 130)
    S["b_q1"] = fit_text("¿Tienes una tienda?", "serif", 96, 960, fill=CREAM)
    S["b_q2a"] = fit_text("¿Quieres colaborar", "script", 128, 980)
    S["b_q2b"] = fit_text("con nosotros?", "script", 128, 980)
    S["b_items"] = [fit_text(t, "sans600", 48, 900, fill=CREAM) for t in
                    ["Precios especiales para tiendas", "Envíos a toda España y Europa"]]
    S["b_cta"] = text_img("ESCRÍBENOS", font("sans700", 34), tracking=8, shadow=False)
    tel = (CONTACT.get("telefono") or "").strip()
    S["b_tel"] = (icon("telefono", 86), fit_text(tel, "sans700", 62, 760, fill=CREAM)) if tel else None
    S["b_web"] = fit_text((CONTACT.get("tienda") or "") + "  ·  Mayoristas", "sans600", 42, 940, fill=SOFT)
    S["c_sub"] = fit_text("Cada pieza se crea a mano, a tu gusto", "serif-it", 44, 900, fill=CREAM)
    items = ["Colores a tu elección", "Piedras, flores y pan de oro", "Con nombre o dedicatoria"]
    S["c_items"] = [text_img(s, font("sans500", 40), fill=CREAM) for s in items]
    S["diamond"] = diamond(20)

    # Cierre
    S["o_top"] = text_img("HECHOS A MANO CON CARIÑO", font("sans600", 27), tracking=7, shadow=False)
    S["o_t1"] = text_img("El regalo perfecto", font("serif", 80), fill=CREAM)
    S["o_t2"] = text_img("para esta Navidad", font("script", 124))
    S["o_ped"] = text_img("PEDIDOS PERSONALIZADOS", font("sans600", 28), tracking=7, shadow=False)
    S["o_shop_lbl"] = text_img("TIENDA ONLINE", font("sans600", 28), tracking=7, shadow=False)
    shop = (CONTACT.get("tienda") or "").strip()
    S["o_shop"] = (icon("tienda", 92), fit_text(shop, "sans700", 66, 800, fill=CREAM)) if shop else None
    S["logo_big"] = logo_badge(330)
    S["logo_mid"] = logo_badge(270)
    rows = []
    for key in ("telefono", "email", "instagram"):
        val = (CONTACT.get(key) or "").strip()
        if val:
            big = key == "telefono"
            rows.append((icon(key, 92 if big else 74),
                         fit_text(val, "sans700" if big else "sans500", 68 if big else 46, 780, fill=CREAM)))
    S["o_rows"] = rows
    S["o_end"] = text_img("¡Felices Fiestas!", font("script", 120))

    # Intro
    S["i_top"] = text_img("COLECCIÓN ARTESANAL", font("sans600", 30), tracking=9, shadow=False)
    S["i_nav"] = text_img("Navidad", font("script", 250))
    S["i_year"] = text_img("2026", font("serif600", 44), tracking=18, fill=CREAM, shadow=False)
    S["i_l1"] = text_img("Regalos hechos a mano,", font("serif-it", 50), fill=CREAM)
    S["i_l2"] = text_img("únicos como quien los recibe", font("serif-it", 50), fill=CREAM)

    import random
    rnd = random.Random(11)
    S["parts"] = [dict(x=rnd.uniform(0, W), y=rnd.uniform(0, H), v=rnd.uniform(28, 75), amp=rnd.uniform(8, 30),
                       w=rnd.uniform(0.3, 0.9), ph=rnd.uniform(0, 6.28), s=rnd.choice([0, 0, 0, 1, 1, 2, 2, 3, 4]),
                       a=rnd.uniform(0.25, 0.8), tw=rnd.uniform(1.0, 3.0)) for _ in range(80)]


def place(fr, sp, cx, base, f=1.0, a=1.0, reflect=True):
    """Dibuja una pieza recortada con sombra de contacto y reflejo; f = escala relativa."""
    if a <= 0.003:
        return
    w, h = max(1, int(sp["img"].width * f)), max(1, int(sp["img"].height * f))
    if sp["float"]:
        top = base - h / 2
        sh = sp["shadow"].resize((int(sp["shadow"].width * f), int(sp["shadow"].height * f)), Image.BILINEAR)
        paste(fr, sh, cx - sh.width / 2, top + h / 2 - sh.height / 2 + 26 * f, a * 0.75)
    else:
        top = base - h
        cs = S["contact"].resize((int(w * 0.95), 70), Image.BILINEAR)
        paste(fr, cs, cx - cs.width / 2, base - 38, a * 0.85)
        if reflect:
            rf = sp["refl"].resize((w, max(1, int(sp["refl"].height * f))), Image.BILINEAR)
            paste(fr, rf, cx - w / 2, base - 2, a)
    im = sp["img"] if f >= 0.999 else sp["img"].resize((w, h), Image.BICUBIC)
    paste(fr, im, cx - w / 2, top, a)


def stage_frame(bg, fx="bokeh"):
    fr = bg.copy()
    if fx == "bokeh":
        off = int(40 + S.get("T", 0) * 9)
        fr.alpha_composite(with_alpha(S["bokeh"], 0.55) if "bokeh_soft" not in S else S["bokeh_soft"], (0, 0),
                           (off, 0, off + W, H))
    elif fx == "snow":
        snowfall(fr, S.get("T", 0))
    return fr


def scene_bg(p):
    import fondos
    bg = fondos.get(p["bg"])
    c = p["plate"]
    m = Image.new("L", (1, H), 0)
    for y in range(H):
        top = max(0.0, 1 - y / 300) * 0.55
        bot = min(1.0, max(0.0, (y - BASE + 15) / 95)) * 0.82
        m.putpixel((0, y), int(255 * max(top, bot)))
    pl = Image.new("RGBA", (W, H), c + (0,))
    pl.putalpha(m.resize((W, H)))
    bg.alpha_composite(pl)
    return bg


def snowfall(fr, t):
    for q in S["snow"]:
        y = (q["y"] + q["v"] * t) % (H + 60) - 30
        x = q["x"] + math.sin(t * q["w"] + q["ph"]) * q["amp"]
        spr = S["snow_spr"][q["s"]]
        paste(fr, spr, x - spr.width / 2, y - spr.height / 2, q["a"])


def scene_product(i, t, dur):
    p, el = PRODUCTS[i], S["prods"][i]
    fr = stage_frame(el["bg"], p["fx"])
    paste_c(fr, S["header"], W / 2, 92, ease_out(t / 1.0))
    k = ease_io(t / dur)
    z = p["z"][0] + (p["z"][1] - p["z"][0]) * k
    f = z / el["zmax"]
    ent = ease_out(t / 0.9)
    base = (BOX_TOP + BOX_H / 2) if el["float"] else BASE
    vars_ = el["vars"]
    n = len(vars_)
    if n == 1:
        place(fr, vars_[0], W / 2, base, f, ent)
    else:
        seg = dur / n
        j = min(int(t / seg), n - 1)
        tl = t - j * seg
        if j > 0 and tl < 0.6:
            q = ease_io(tl / 0.6)
            place(fr, vars_[j - 1], W / 2, base, f, 1 - q)
            place(fr, vars_[j], W / 2, base, f, q)
        else:
            place(fr, vars_[j], W / 2, base, f, ent)

    ty = BASE + 67
    reveal(fr, el["label"], W / 2, ty, t, 0.35)
    reveal(fr, el["title"], W / 2, ty + 40, t, 0.5)
    subs = el["sub"]
    if len(subs) == 1:
        reveal(fr, subs[0], W / 2, ty + 150, t, 0.7)
    else:
        seg = dur / len(subs)
        k = min(int(t / seg), len(subs) - 1)
        tl = t - k * seg
        base_a = ease_out((t - 0.7) / 0.8)
        if k > 0 and tl < 0.6:
            paste_c(fr, subs[k - 1], W / 2, ty + 154, base_a * (1 - ease_io(tl / 0.6)))
            paste_c(fr, subs[k], W / 2, ty + 154, base_a * ease_io(tl / 0.6))
        else:
            paste_c(fr, subs[k], W / 2, ty + 154 + (1 - ease_out((t - 0.7) / 0.8)) * 34, base_a)
    return fr


def scene_custom(t, dur):
    fr = stage_frame(S["plain"])
    xs = [W / 2 - 330, W / 2, W / 2 + 330]
    for j, m in enumerate(S["minis"]):
        p = ease_out((t - 0.2 - j * 0.18) / 0.9)
        place(fr, m, xs[j], 640 + (1 - p) * 50, 1.0, p, reflect=False)
    y = 690
    reveal(fr, S["c_title"], W / 2, y, t, 0.8, 0.9)
    reveal(fr, S["c_sub"], W / 2, y + 205, t, 1.1)
    bw = S["diamond"].width + 22 + max(it.width for it in S["c_items"])
    for j, it in enumerate(S["c_items"]):
        p = ease_out((t - 1.5 - j * 0.3) / 0.7)
        x0 = W / 2 - bw / 2 - (1 - p) * 40
        yy = y + 320 + j * 86
        paste(fr, S["diamond"], x0, yy + it.height / 2 - 10, p)
        paste(fr, it, x0 + S["diamond"].width + 22, yy, p)
    p = ease_out((t - 2.6) / 1.0)
    dv = S["div"]
    paste_c(fr, dv.crop((int(dv.width / 2 * (1 - p)), 0, int(dv.width / 2 * (1 + p)) or 1, dv.height)), W / 2,
            y + 600, p)
    return fr


def scene_outro(t, dur):
    fr = S["radial"].copy()
    lg = S["logo_mid"]
    p = ease_out((t - 0.1) / 1.0)
    paste_c(fr, lg, W / 2, 220 + (1 - p) * 30, p)
    y = 220 + lg.height + 10
    reveal(fr, S["o_t1"], W / 2, y, t, 0.5)
    reveal(fr, S["o_t2"], W / 2, y + 105, t, 0.8, 1.0)
    p = ease_out((t - 1.1) / 1.0)
    dv = S["div"]
    if p > 0:
        paste_c(fr, dv.crop((int(dv.width / 2 * (1 - p)), 0, max(int(dv.width / 2 * (1 + p)), 1), dv.height)),
                W / 2, y + 285, p)
    y += 345

    def row(ic, tx, yy, start, x0=None):
        p = ease_out((t - start) / 0.8)
        bw = ic.width + 28 + tx.width
        x0 = W / 2 - bw / 2 if x0 is None else x0
        off = (1 - p) * 40
        paste(fr, ic, x0 - off, yy, p)
        paste(fr, tx, x0 + ic.width + 28 - off, yy + ic.height / 2 - tx.height / 2 + 2, p)

    if S["o_shop"]:
        reveal(fr, S["o_shop_lbl"], W / 2, y, t, 1.3)
        row(*S["o_shop"], y + 50, 1.5)
        y += 50 + S["o_shop"][0].height + 50
    rows = S["o_rows"]
    if rows:
        reveal(fr, S["o_ped"], W / 2, y, t, 1.9)
        bw = max(ic.width + 28 + tx.width for ic, tx in rows)
        yy = y + 52
        for k, (ic, tx) in enumerate(rows):
            row(ic, tx, yy, 2.1 + k * 0.25, W / 2 - bw / 2)
            yy += ic.height + 28
        y = yy + 20
    reveal(fr, S["o_end"], W / 2, y, t, 3.0, 1.0)
    return fr


def scene_intro(t, dur):
    fr = S["radial"].copy()
    lg = S["logo_big"]
    p = ease_out((t - 0.2) / 1.1)
    sc = 0.9 + 0.1 * p
    l2 = lg.resize((int(lg.width * sc), int(lg.height * sc)), Image.LANCZOS)
    paste_c(fr, l2, W / 2, 250 + (lg.height - l2.height) / 2, p)
    o = 200
    reveal(fr, S["i_top"], W / 2, 560 + o, t, 0.8)
    p = ease_out((t - 1.0) / 1.4)
    nav = S["i_nav"]
    sc = 0.92 + 0.08 * p
    nv = nav.resize((int(nav.width * sc), int(nav.height * sc)), Image.LANCZOS)
    paste_c(fr, nv, W / 2, 630 + o + (nav.height - nv.height) / 2, p)
    reveal(fr, S["i_year"], W / 2, 930 + o, t, 1.6)
    p = ease_out((t - 1.8) / 1.0)
    dv = S["div"]
    if p > 0:
        paste_c(fr, dv.crop((int(dv.width / 2 * (1 - p)), 0, max(int(dv.width / 2 * (1 + p)), 1), dv.height)),
                W / 2, 1015 + o, p)
    reveal(fr, S["i_l1"], W / 2, 1080 + o, t, 2.1)
    reveal(fr, S["i_l2"], W / 2, 1150 + o, t, 2.35)
    return fr


def particles(fr, t, intensity=1.0):
    for q in S["parts"]:
        y = (q["y"] + q["v"] * t) % (H + 60) - 30
        x = q["x"] + math.sin(t * q["w"] + q["ph"]) * q["amp"]
        a = q["a"] * (0.6 + 0.4 * math.sin(t * q["tw"] + q["ph"])) * intensity
        spr = S["sprites"][q["s"]]
        paste(fr, spr, x - spr.width / 2, y - spr.height / 2, a)


def scene_creadores(t, dur):
    fr = stage_frame(S["cr_bg"], "bokeh")
    reveal(fr, S["cr_k"], W / 2, 330, t, 0.2)
    im = S["cr_img"]
    z = 1 / 1.05 + (1 - 1 / 1.05) * ease_io(t / dur)   # zoom muy suave
    w, h = int(im.width * z), int(im.height * z)
    img = im.resize((w, h), Image.BILINEAR)
    p = ease_out(t / 0.8)
    paste(fr, img, W / 2 - w / 2, 1130 - h + (1 - p) * 30, p)
    reveal(fr, S["cr_t"], W / 2, 1110, t, 0.5, 0.9)
    reveal(fr, S["cr_s1"], W / 2, 1320, t, 0.8)
    reveal(fr, S["cr_s2"], W / 2, 1392, t, 0.95)
    return fr


def scene_b2b(t, dur):
    fr = stage_frame(S["plain"])
    y = 330
    reveal(fr, S["b_ico"], W / 2, y, t, 0.2)
    y += S["b_ico"].height + 30
    reveal(fr, S["b_q1"], W / 2, y, t, 0.4)
    y += S["b_q1"].height + 30
    reveal(fr, S["b_q2a"], W / 2, y, t, 0.7, 0.9)
    y += S["b_q2a"].height - 10
    reveal(fr, S["b_q2b"], W / 2, y, t, 0.85, 0.9)
    y += S["b_q2b"].height + 40
    p = ease_out((t - 1.1) / 0.9)
    dv = S["div"]
    if p > 0:
        paste_c(fr, dv.crop((int(dv.width / 2 * (1 - p)), 0, max(int(dv.width / 2 * (1 + p)), 1), dv.height)),
                W / 2, y, p)
    y += 70
    bw = S["diamond"].width + 24 + max(it.width for it in S["b_items"])
    for j, it in enumerate(S["b_items"]):
        p = ease_out((t - 1.2 - j * 0.25) / 0.7)
        x0 = W / 2 - bw / 2 - (1 - p) * 40
        paste(fr, S["diamond"], x0, y + it.height / 2 - 10, p)
        paste(fr, it, x0 + S["diamond"].width + 24, y, p)
        y += it.height + 26
    y += 40
    reveal(fr, S["b_cta"], W / 2, y, t, 1.7)
    y += S["b_cta"].height + 24
    if S["b_tel"]:
        ic, tx = S["b_tel"]
        p = ease_out((t - 1.9) / 0.8)
        bw2 = ic.width + 28 + tx.width
        x0 = W / 2 - bw2 / 2
        paste(fr, ic, x0, y + (1 - p) * 30, p)
        paste(fr, tx, x0 + ic.width + 28, y + ic.height / 2 - tx.height / 2 + (1 - p) * 30, p)
        y += ic.height + 30
    reveal(fr, S["b_web"], W / 2, y, t, 2.1)
    return fr


def scene(kind, idx, t, dur):
    if kind == "intro":
        return scene_intro(t * 1.45, dur)
    if kind == "product":
        return scene_product(idx, t, dur)
    if kind == "creadores":
        return scene_creadores(t * 1.2, dur)
    if kind == "b2b":
        return scene_b2b(t * 1.2, dur)
    if kind == "custom":
        return scene_custom(t * 1.35, dur)
    return scene_outro(t * 1.3, dur)


def render_frame(fi):
    build()
    t = fi / FPS
    S["T"] = t
    active = [(k, i, s, e) for (k, i, s, e) in TIMELINE if s <= t < e or (k == "outro" and t >= s)]
    fr = None
    for k, i, s, e in active:
        im = scene(k, i, t - s, e - s)
        if fr is None:
            fr = im
        else:
            fr = Image.blend(fr, im, ease_io((t - s) / XF))
    particles(fr, t)
    fr.alpha_composite(S["vign"])
    fr.alpha_composite(S["border"])
    out = fr.convert("RGB")
    if t < 0.5:  # entrada desde negro
        out = Image.blend(Image.new("RGB", (W, H)), out, ease_io(t / 0.5))
    if t > DUR - 0.7:  # salida a negro
        out = Image.blend(out, Image.new("RGB", (W, H)), ease_io((t - (DUR - 0.7)) / 0.7))
    return out.tobytes()


def main():
    os.makedirs(os.path.join(ROOT, "build"), exist_ok=True)
    nframes = int(DUR * FPS)
    if "--preview" in sys.argv:
        pdir = os.path.join(ROOT, "build", "preview")
        os.makedirs(pdir, exist_ok=True)
        times = [float(x) for x in sys.argv[sys.argv.index("--preview") + 1:]] or [3.5, 7.5, 12, 16.5, 21, 27, 31, 37, 46]
        for tt in times:
            Image.frombytes("RGB", (W, H), render_frame(int(tt * FPS))).save(os.path.join(pdir, f"t{tt:05.1f}.jpg"), quality=88)
        print("preview ok")
        return
    wav = os.path.join(ROOT, "build", "musica.wav")
    subprocess.run([sys.executable, os.path.join(ROOT, "musica.py"), str(DUR), wav], check=True)
    out = os.path.join(ROOT, "build", "video_regalos_navidad.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(os.cpu_count()) as pool:
        for n, buf in enumerate(pool.imap(render_frame, range(nframes), chunksize=4)):
            ff.stdin.write(buf)
            if n % 150 == 0:
                print(f"frame {n}/{nframes}", flush=True)
    ff.stdin.close()
    ff.wait()
    print("ok", out)


if __name__ == "__main__":
    main()

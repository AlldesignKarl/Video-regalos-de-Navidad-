"""Fotos de producto para la tienda online: pieza recortada sobre fondo blanco (1600x2000)."""
from PIL import Image, ImageDraw, ImageFilter

W, H = 1600, 2000
FOTOS = {
    "pilarica-resina-rosas-amarillas": "07-resina-rosas",
    "pilarica-osito-azul": "04-osito-azul",
    "pilarica-osito-rosa": "05-osito-rosa",
    "pilarica-osito-verde": "06-osito-verde",
    "pilarica-pan-de-oro-morado": "01-copo-amatista",
    "pilarica-pan-de-oro-rojo-negro": "09-copo-rojo-negro",
    "pilarica-pan-de-oro-rosa": "10-pilarica-rosa",
    "pilarica-pan-de-oro-verde": "11-pilarica-verde",
    "vela-angelito-frente": "02b-vela-angel-frente",
    "vela-angelito-lado": "02a-vela-angel-lado",
    "vela-obsidiana-oro": "08-vela-negra-oro",
}
YA_NITIDAS = {"02a-vela-angel-lado", "02b-vela-angel-frente"}


def foto(src):
    im = Image.open(f"assets/recortes/{src}.png").convert("RGBA")
    a = im.getchannel("A").filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.7))
    a = a.point(lambda v: 0 if v < 12 else v)
    im.putalpha(a)
    im = im.crop(a.getbbox())
    s = min(1240 / im.width, 1560 / im.height)
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    if src not in YA_NITIDAS:
        rgb = im.convert("RGB").filter(ImageFilter.UnsharpMask(radius=1.6, percent=110, threshold=1))
        rgb.putalpha(im.getchannel("A"))
        im = rgb
    can = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    x = (W - im.width) // 2
    base = H - 200
    y = base - im.height
    # sombra de contacto suave
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).ellipse((x + im.width * 0.08, base - 26, x + im.width * 0.92, base + 26), fill=120)
    sh = sh.filter(ImageFilter.GaussianBlur(22))
    can.paste((60, 50, 45, 255), (0, 0), sh)
    # sombra proyectada muy ligera
    drop = im.getchannel("A").filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(v * 0.18))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dl = Image.new("RGBA", im.size, (40, 30, 25, 0))
    dl.putalpha(drop)
    layer.alpha_composite(dl, (x + 18, y + 22))
    can.alpha_composite(layer)
    can.alpha_composite(im, (x, y))
    return can.convert("RGB")


if __name__ == "__main__":
    for name, src in FOTOS.items():
        foto(src).save(f"tienda/{name}.jpg", quality=90, optimize=True)
        print("ok", name)

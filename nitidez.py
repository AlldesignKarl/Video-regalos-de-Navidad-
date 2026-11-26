"""Da más nitidez a las fotos originales: assets/originales/X.jpg -> assets/fotos/X.jpg"""
import sys
from PIL import Image, ImageEnhance, ImageFilter

for n in sys.argv[1:]:
    im = Image.open(f"assets/originales/{n}.jpg").convert("RGB")
    im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=170, threshold=1))
    im = im.filter(ImageFilter.UnsharpMask(radius=10, percent=45, threshold=2))
    im = im.point(lambda v: int(255 * (v / 255) ** 1.08))  # recupera detalle en los blancos
    im = ImageEnhance.Contrast(im).enhance(1.08)
    im = ImageEnhance.Color(im).enhance(1.05)
    im.save(f"assets/fotos/{n}.jpg", quality=95)
    print("ok", n, im.size)

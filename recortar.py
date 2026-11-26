"""Quita el fondo de las fotos (assets/fotos -> assets/recortes/*.png) con rembg."""
import glob, os, sys
from PIL import Image
from rembg import new_session, remove

model = sys.argv[1] if len(sys.argv) > 1 else "isnet-general-use"
out_dir = sys.argv[2] if len(sys.argv) > 2 else "assets/recortes"
sess = new_session(model)
for f in sorted(glob.glob("assets/fotos/*.jpg")):
    im = Image.open(f).convert("RGB")
    cut = remove(im, session=sess, post_process_mask=True)
    cut.save(os.path.join(out_dir, os.path.basename(f)[:-4] + ".png"))
    print("ok", f, flush=True)

# Vela del ángel: la base granate se confunde con el fondo; como el bloque es convexo,
# se rellena su silueta con la envolvente convexa de la parte inferior de la máscara.
import cv2
import numpy as np

f = os.path.join(out_dir, "02-vela-angel.png")
src = np.array(Image.open("assets/fotos/02-vela-angel.jpg").convert("RGB"))
cut = np.array(Image.open(f))
a = cut[:, :, 3]
ys, xs = np.nonzero(a[900:] > 128)
hull = cv2.convexHull(np.stack([xs, ys + 900], 1).astype(np.int32))
m = np.zeros_like(a)
cv2.fillConvexPoly(m, hull, 255)
m[:900] = 0
m = cv2.GaussianBlur(m, (5, 5), 0)
cut[:, :, :3] = src
cut[:, :, 3] = np.maximum(a, m)
Image.fromarray(cut).save(f)
print("ok envolvente vela ángel")

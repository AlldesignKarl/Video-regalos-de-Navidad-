"""Foto de los creadores: recorta a las personas (sin el fondo ni las flores) en un retrato
que termina justo encima del texto superpuesto, con un fundido suave abajo.
Salida: assets/recortes/creadores.png"""
import cv2
import numpy as np
from PIL import Image
from rembg import new_session, remove

src = np.array(Image.open("assets/originales/creadores.jpg").convert("RGB"))
r, g, b = [src[:, :, i].astype(np.int32) for i in range(3)]
# primera fila del texto en verde menta (zona central de la foto)
cut = remove(Image.fromarray(src), session=new_session("u2net_human_seg"), post_process_mask=True)
person = np.array(cut.getchannel("A")) > 200
person = cv2.erode(person.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
core = (g > 200) & (b > 190) & (g - r > 12) & (r > 150) & person
rows = np.where(core.sum(axis=1) > 25)[0]
top = int(rows.min()) if len(rows) else 1140
cut_y = top - 14
a = np.array(cut.getchannel("A")).astype(np.float32)
a = cv2.erode(a, np.ones((5, 5), np.uint8))           # quita el filo azul del fondo antiguo
a = cv2.GaussianBlur(a, (0, 0), 1.2)
# fundido hacia abajo, terminando antes del texto
fade = 220
ys = np.arange(a.shape[0], dtype=np.float32)[:, None]
k = np.clip((cut_y - ys) / fade, 0, 1)
a = a * (k ** 1.3)
rgb = np.array(cut.convert("RGB")).astype(np.float32)
inner = cv2.erode(a.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32)
edge = (a > 10) & (inner < 200)
w = inner / 255.0
blurred = cv2.blur(rgb * w[:, :, None], (15, 15)) / np.maximum(cv2.blur(w, (15, 15)), 1e-3)[:, :, None]
rgb[edge] = rgb[edge] * 0.35 + blurred[edge] * 0.65
out = Image.fromarray(np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), np.clip(a, 0, 255).astype(np.uint8)]))
out = out.crop(out.getchannel("A").getbbox())
out.save("assets/recortes/creadores.png")
print("ok texto empieza en", top, "tamaño", out.size)

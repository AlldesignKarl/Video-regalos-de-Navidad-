"""Crea las Pilaricas de piedras preciosas en rosa y en verde:
toma la Pilarica blanca con pan de oro (la de piedras rojas y negras) y sustituye la base
por las piedras rosas / verdes de las fotos de los ositos, adaptadas a su perspectiva.
Salida: assets/fotos/10-pilarica-rosa.jpg, 11-pilarica-verde.jpg (+ recortes .png)"""
import sys

import cv2
import numpy as np
from PIL import Image

DEBUG = "--debug" in sys.argv


def load(name):
    rgb = np.array(Image.open(f"assets/fotos/{name}.jpg").convert("RGB"))
    a = np.array(Image.open(f"assets/recortes/{name}.png").getchannel("A"))
    return rgb, a


def quad_of(mask):
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    c = max(cnts, key=cv2.contourArea)
    hull = cv2.convexHull(c)
    eps = 0.02 * cv2.arcLength(hull, True)
    for _ in range(40):
        ap = cv2.approxPolyDP(hull, eps, True)
        if len(ap) <= 4:
            break
        eps *= 1.2
    pts = ap.reshape(-1, 2).astype(np.float32)
    if len(pts) != 4:
        x, y, w, h = cv2.boundingRect(c)
        pts = np.float32([[x, y], [x + w, y], [x + w, y + h], [x, y + h]])
    # orden: arriba-izq, arriba-der, abajo-der, abajo-izq
    s = pts.sum(1)
    d = pts[:, 0] - pts[:, 1]
    return np.float32([pts[np.argmin(s)], pts[np.argmax(d)], pts[np.argmax(s)], pts[np.argmin(d)]])


def stone_mask_target(rgb, a):
    r, g, b = [rgb[:, :, i].astype(int) for i in range(3)]
    lum = (r * 3 + g * 6 + b) // 10
    m = (((r - g) > 45) | (lum < 70)) & (a > 128)
    m[:1100] = False
    m = m.astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    big = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
    return ((lab == big) * 255).astype(np.uint8)


def stone_mask_source(rgb, a, kind):
    r, g, b = [rgb[:, :, i].astype(int) for i in range(3)]
    if kind == "rosa":
        m = ((r - g) > 12) & ((b - g) > -12)
    else:
        m = ((g - r) > -3) & ((g - b) > 20)
    m = m & (a > 128)
    h = rgb.shape[0]
    m[: int(h * 0.53)] = False
    m = m.astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((11, 11), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    big = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
    return ((lab == big) * 255).astype(np.uint8)


trgb, ta = load("09-copo-rojo-negro")
tmask = stone_mask_target(trgb, ta)
tq = quad_of(tmask)
outs = {}
for kind, src_name, out_name in [("rosa", "05-osito-rosa", "10-pilarica-rosa"), ("verde", "06-osito-verde", "11-pilarica-verde")]:
    srgb, sa = load(src_name)
    smask = stone_mask_source(srgb, sa, kind)
    sq = quad_of(smask)
    # encoge un poco el cuadrilátero de origen para no coger los bordes del molde
    c = sq.mean(0)
    sq_in = c + (sq - c) * 0.9
    M = cv2.getPerspectiveTransform(sq_in, tq)
    warped = cv2.warpPerspective(srgb, M, (trgb.shape[1], trgb.shape[0]), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    # mezcla suave en el borde de la base
    soft = cv2.GaussianBlur(tmask, (0, 0), 2.0).astype(np.float32)[:, :, None] / 255.0
    comp = (trgb * (1 - soft) + warped * soft).astype(np.uint8)
    Image.fromarray(comp).save(f"assets/fotos/{out_name}.jpg", quality=95)
    cut = np.dstack([comp, ta])
    Image.fromarray(cut).save(f"assets/recortes/{out_name}.png")
    outs[kind] = (smask, sq, comp)
    print("ok", out_name, "src quad", sq.round().tolist())
print("target quad", tq.round().tolist())

if DEBUG:
    def vis(rgb, mask, q):
        v = rgb.copy()
        v[mask > 0] = (v[mask > 0] * 0.5 + np.array([0, 255, 255]) * 0.5).astype(np.uint8)
        cv2.polylines(v, [q.astype(np.int32)], True, (255, 0, 0), 8)
        return Image.fromarray(v).resize((384, 512))
    sheet = Image.new("RGB", (384 * 5, 512))
    sheet.paste(vis(trgb, tmask, tq), (0, 0))
    sheet.paste(vis(np.array(Image.open("assets/fotos/05-osito-rosa.jpg").convert("RGB")), outs["rosa"][0], outs["rosa"][1]), (384, 0))
    sheet.paste(vis(np.array(Image.open("assets/fotos/06-osito-verde.jpg").convert("RGB")), outs["verde"][0], outs["verde"][1]), (768, 0))
    sheet.paste(Image.fromarray(outs["rosa"][2]).resize((384, 512)), (1152, 0))
    sheet.paste(Image.fromarray(outs["verde"][2]).resize((384, 512)), (1536, 0))
    sheet.save("build/pilaricas_debug.jpg")

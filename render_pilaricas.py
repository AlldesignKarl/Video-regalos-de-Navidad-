"""Reel corto: Pilaricas de piedras preciosas en 4 colores. Usa las piezas de render.py.
Salida: build/video_pilaricas_colores.mp4"""
import os
import subprocess
import sys
from multiprocessing import Pool

from PIL import Image

import render as R

R.DUR = 22.0
R.PRODUCTS = [
    dict(file="09-copo-rojo-negro.jpg", label="PIEDRAS PRECIOSAS", title="Pilarica del Cachirulo", sub="Resina cerámica y pan de oro",
         bg="negro_oro", fx="bokeh", plate=(6, 5, 4), z=(1.0, 1.05), c=None),
    dict(file="10-pilarica-rosa.jpg", label="PIEDRAS PRECIOSAS", title="Pilarica Rosa", sub="Resina cerámica y pan de oro",
         bg="invierno_pastel", fx="snow", plate=(30, 28, 66), z=(1.0, 1.05), c=None),
    dict(file="11-pilarica-verde.jpg", label="PIEDRAS PRECIOSAS", title="Pilarica Verde", sub="Resina cerámica y pan de oro",
         bg="ramas_abeto", fx="none", plate=(6, 20, 12), z=(1.0, 1.05), c=None),
]
# Tipo de cuarzo de cada Pilarica (importante que se vea)
CUARZOS = ["Cuarzo cachirulo", "Cuarzo rosa", "Cuarzo agua viva"]
XF = R.XF
TL = [("p_intro", None, 0.0, 3.0)]
t0 = 3.0 - XF
for i in range(len(R.PRODUCTS)):
    TL.append(("product", i, t0, t0 + 2.8))
    t0 += 2.8 - XF
TL.append(("p_lineup", None, t0, t0 + 3.0))
t0 += 3.0 - XF
TL.append(("p_donde", None, t0, t0 + 3.4))
t0 += 3.4 - XF
TL.append(("p_b2b", None, t0, t0 + 4.6))   # tiendas: escríbenos al WhatsApp
t0 += 4.6 - XF
TL.append(("outro", None, t0, R.DUR))
R.TIMELINE = TL

_build, _scene = R.build, R.scene


def build():
    if R.S:
        return
    _build()
    S = R.S
    S["p_k"] = R.text_img("NUEVOS COLORES", R.font("sans600", 32), tracking=9, shadow=True)
    S["p_t"] = R.text_img("Pilaricas", R.font("script", 230))
    S["p_t2"] = R.fit_text("de Piedras Preciosas", "serif", 74, 960, fill=R.CREAM)
    S["p_s"] = R.fit_text("El regalo perfecto para esta Navidad", "serif-it", 52, 960, fill=R.CREAM)
    # Dónde comprar
    S["d_pin"] = pin_icon(120)
    S["d_k"] = R.text_img("YA DISPONIBLES EN", R.font("sans600", 34), tracking=9, shadow=True)
    S["d_shop"] = R.fit_text("Las Cosas de Monik", "serif", 96, 980, fill=R.CREAM)
    S["d_place"] = R.fit_text("Valdespartera · Zaragoza", "sans600", 48, 940, fill=R.SOFT)
    S["d_and"] = R.text_img("y en nuestra tienda online", R.font("script", 104))
    S["d_web"] = R.fit_text("alldesignkarl.com", "sans700", 76, 980, fill=R.CREAM)
    # Tiendas: escríbenos al WhatsApp
    S["w_ico"] = R.icon("tienda", 120)
    S["w_1"] = R.fit_text("Si tienes una tienda", "serif", 92, 980, fill=R.CREAM)
    S["w_2"] = R.fit_text("y quieres colaborar", "script", 132, 980)
    S["w_3"] = R.fit_text("con nosotros,", "script", 132, 980)
    S["w_k"] = R.text_img("ESCRÍBENOS AL WHATSAPP", R.font("sans700", 38), tracking=7, shadow=True)
    S["w_wa"] = whatsapp_icon(110)
    S["w_tel"] = R.fit_text((R.CONTACT.get("telefono") or "").strip(), "sans700", 96, 760, fill=R.CREAM)
    minis = []
    cuts = [R.load_cut(f) for f in ["09-copo-rojo-negro.jpg", "10-pilarica-rosa.jpg", "11-pilarica-verde.jpg"]]
    s = min(min(430 / c.width, 520 / c.height) for c in cuts)
    S["p_minis"] = [R.prep_sprite(c, s, False) for c in cuts]
    S["p_names"] = [R.text_img(n, R.font("sans600", 38)) for n in CUARZOS]
    for el, q in zip(S["prods"], CUARZOS):
        el["sub"] = [R.fit_text(q + " · pan de oro", "sans600", 46, 940)]
    S["p_choose"] = R.text_img("Elige tu color", R.font("script", 150))
    S["p_price2"] = R.fit_text("Hechas a mano · en caja de regalo", "sans500", 44, 940, fill=R.SOFT)


def pin_icon(size):
    from PIL import ImageDraw
    ss = 4
    S_ = size * ss
    m = Image.new("L", (S_, S_), 0)
    d = ImageDraw.Draw(m)
    lw = int(S_ * 0.045)
    d.ellipse((lw, lw, S_ - lw, S_ - lw), outline=255, width=lw)
    c = S_ / 2
    u = S_ * 0.2
    d.ellipse((c - u * 0.8, c - u * 1.25, c + u * 0.8, c + u * 0.35), outline=255, width=lw)
    d.line((c - u * 0.62, c - u * 0.05, c, c + u * 1.2), fill=255, width=lw)
    d.line((c + u * 0.62, c - u * 0.05, c, c + u * 1.2), fill=255, width=lw)
    d.ellipse((c - u * 0.25, c - u * 0.7, c + u * 0.25, c - u * 0.2), fill=255)
    m = m.resize((size, size), Image.LANCZOS)
    g = R.gold_gradient(size, size).convert("RGBA")
    g.putalpha(m)
    return g


def whatsapp_icon(size):
    from PIL import ImageDraw
    ss = 4
    S_ = size * ss
    m = Image.new("L", (S_, S_), 0)
    d = ImageDraw.Draw(m)
    lw = int(S_ * 0.045)
    d.ellipse((lw, lw, S_ - lw, S_ - lw), outline=255, width=lw)
    c = S_ / 2
    u = S_ * 0.2
    # bocadillo con colita
    d.ellipse((c - u * 1.2, c - u * 1.2, c + u * 1.2, c + u * 1.2), outline=255, width=lw)
    d.polygon([(c - u * 1.05, c + u * 0.6), (c - u * 1.35, c + u * 1.35), (c - u * 0.55, c + u * 1.05)], fill=255)
    # auricular
    d.arc((c - u * 0.6, c - u * 0.6, c + u * 0.6, c + u * 0.6), 100, 260, fill=255, width=int(lw * 1.3))
    d.ellipse((c - u * 0.62, c - u * 0.72, c - u * 0.3, c - u * 0.42), fill=255)
    d.ellipse((c - u * 0.62, c + u * 0.42, c - u * 0.3, c + u * 0.72), fill=255)
    m = m.resize((size, size), Image.LANCZOS)
    g = R.gold_gradient(size, size).convert("RGBA")
    g.putalpha(m)
    return g


def scene_b2b(t, dur):
    S = R.S
    fr = R.stage_frame(S["plain"])
    y = 480
    R.reveal(fr, S["w_ico"], R.W / 2, y, t, 0.1)
    y += S["w_ico"].height + 40
    R.reveal(fr, S["w_1"], R.W / 2, y, t, 0.25)
    y += S["w_1"].height + 30
    R.reveal(fr, S["w_2"], R.W / 2, y, t, 0.45, 0.8)
    y += S["w_2"].height - 10
    R.reveal(fr, S["w_3"], R.W / 2, y, t, 0.6, 0.8)
    y += S["w_3"].height + 40
    p = R.ease_out((t - 0.8) / 0.8)
    dv = S["div"]
    if p > 0:
        R.paste_c(fr, dv.crop((int(dv.width / 2 * (1 - p)), 0, max(int(dv.width / 2 * (1 + p)), 1), dv.height)), R.W / 2, y, p)
    y += 70
    R.reveal(fr, S["w_k"], R.W / 2, y, t, 0.9)
    y += S["w_k"].height + 34
    ic, tx = S["w_wa"], S["w_tel"]
    p = R.ease_out((t - 1.05) / 0.7)
    bw = ic.width + 30 + tx.width
    x0 = R.W / 2 - bw / 2
    R.paste(fr, ic, x0, y + (1 - p) * 30, p)
    R.paste(fr, tx, x0 + ic.width + 30, y + ic.height / 2 - tx.height / 2 + (1 - p) * 30, p)
    return fr


def scene_donde(t, dur):
    S = R.S
    fr = R.stage_frame(S["plain"])
    y = 540
    R.reveal(fr, S["d_pin"], R.W / 2, y, t, 0.1)
    y += S["d_pin"].height + 30
    R.reveal(fr, S["d_k"], R.W / 2, y, t, 0.25)
    y += S["d_k"].height + 30
    R.reveal(fr, S["d_shop"], R.W / 2, y, t, 0.4)
    y += S["d_shop"].height + 18
    R.reveal(fr, S["d_place"], R.W / 2, y, t, 0.55)
    y += S["d_place"].height + 60
    p = R.ease_out((t - 0.7) / 0.8)
    dv = S["div"]
    if p > 0:
        R.paste_c(fr, dv.crop((int(dv.width / 2 * (1 - p)), 0, max(int(dv.width / 2 * (1 + p)), 1), dv.height)), R.W / 2, y, p)
    y += 70
    R.reveal(fr, S["d_and"], R.W / 2, y, t, 0.8, 0.8)
    y += S["d_and"].height + 20
    R.reveal(fr, S["d_web"], R.W / 2, y, t, 1.0)
    return fr


def scene_intro(t, dur):
    S = R.S
    fr = R.stage_frame(S["plain"])
    lg = S["logo_mid"]
    p = R.ease_out((t - 0.1) / 0.8)
    R.paste_c(fr, lg, R.W / 2, 330 + (1 - p) * 30, p)
    R.reveal(fr, S["p_k"], R.W / 2, 720, t, 0.3)
    R.reveal(fr, S["p_t"], R.W / 2, 780, t, 0.45, 0.8)
    R.reveal(fr, S["p_t2"], R.W / 2, 1060, t, 0.7)
    R.reveal(fr, S["p_s"], R.W / 2, 1175, t, 0.9)
    return fr


def scene_lineup(t, dur):
    S = R.S
    fr = R.stage_frame(S["plain"])
    spots = [(R.W / 2, 700), (R.W / 2 - 260, 1255), (R.W / 2 + 260, 1255)]   # en triángulo
    for k, m in enumerate(S["p_minis"]):
        cx, base = spots[k]
        p = R.ease_out((t - 0.1 - k * 0.12) / 0.7)
        R.place(fr, m, cx, base + (1 - p) * 40, 1.0, p, reflect=False)
        R.reveal(fr, S["p_names"][k], cx, base + 8, t, 0.3 + k * 0.12, 0.6, 16)
    R.reveal(fr, S["p_choose"], R.W / 2, 1335, t, 0.6, 0.7)
    R.reveal(fr, S["p_price2"], R.W / 2, 1545, t, 0.9, 0.6)
    return fr


def scene(kind, idx, t, dur):
    if kind == "p_intro":
        return scene_intro(t, dur)
    if kind == "p_lineup":
        return scene_lineup(t * 1.25, dur)
    if kind == "p_donde":
        return scene_donde(t * 1.3, dur)
    if kind == "p_b2b":
        return scene_b2b(t * 1.5, dur)
    if kind == "outro":
        return R.scene_outro(t * 1.8, dur)
    return _scene(kind, idx, t, dur)


R.build, R.scene = build, scene


def main():
    W, H, FPS = R.W, R.H, R.FPS
    os.makedirs("build", exist_ok=True)
    if "--preview" in sys.argv:
        times = [float(x) for x in sys.argv[sys.argv.index("--preview") + 1:]]
        for tt in times:
            Image.frombytes("RGB", (W, H), R.render_frame(int(tt * FPS))).save(f"build/preview/p{tt:05.1f}.jpg", quality=88)
        print("preview ok")
        return
    wav = "build/musica_pilaricas.wav"
    subprocess.run([sys.executable, "musica.py", str(R.DUR), wav], check=True)
    out = "build/video_pilaricas_colores.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(os.cpu_count()) as pool:
        for buf in pool.imap(R.render_frame, range(int(R.DUR * FPS)), chunksize=4):
            ff.stdin.write(buf)
    ff.stdin.close()
    ff.wait()
    print("ok", out)


if __name__ == "__main__":
    main()

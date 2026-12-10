"""Reel corto: Pilaricas de piedras preciosas en 4 colores. Usa las piezas de render.py.
Salida: build/video_pilaricas_colores.mp4"""
import os
import subprocess
import sys
from multiprocessing import Pool

from PIL import Image

import render as R

R.DUR = 20.0
R.PRODUCTS = [
    dict(file="01-copo-amatista.jpg", label="PILARICA DE PIEDRAS PRECIOSAS", title="Morado", sub="Resina cerámica y pan de oro",
         bg="bosque_nevado", fx="snow", plate=(8, 14, 34), z=(1.0, 1.05), c=None),
    dict(file="09-copo-rojo-negro.jpg", label="PILARICA DE PIEDRAS PRECIOSAS", title="Rojo y negro", sub="Resina cerámica y pan de oro",
         bg="negro_oro", fx="bokeh", plate=(6, 5, 4), z=(1.0, 1.05), c=None),
    dict(file="10-pilarica-rosa.jpg", label="PILARICA DE PIEDRAS PRECIOSAS", title="Rosa", sub="Resina cerámica y pan de oro",
         bg="invierno_pastel", fx="snow", plate=(30, 28, 66), z=(1.0, 1.05), c=None),
    dict(file="11-pilarica-verde.jpg", label="PILARICA DE PIEDRAS PRECIOSAS", title="Verde", sub="Resina cerámica y pan de oro",
         bg="ramas_abeto", fx="none", plate=(6, 20, 12), z=(1.0, 1.05), c=None),
]
XF = R.XF
TL = [("p_intro", None, 0.0, 3.0)]
t0 = 3.0 - XF
for i in range(4):
    TL.append(("product", i, t0, t0 + 2.8))
    t0 += 2.8 - XF
TL.append(("p_lineup", None, t0, t0 + 3.8))
t0 += 3.8 - XF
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
    S["p_s"] = R.fit_text("Hechas a mano, con pan de oro", "serif-it", 48, 960, fill=R.SOFT)
    minis = []
    cuts = [R.load_cut(f) for f in ["01-copo-amatista.jpg", "09-copo-rojo-negro.jpg", "10-pilarica-rosa.jpg", "11-pilarica-verde.jpg"]]
    s = min(min(380 / c.width, 470 / c.height) for c in cuts)
    S["p_minis"] = [R.prep_sprite(c, s, False) for c in cuts]
    S["p_names"] = [R.text_img(n, R.font("sans600", 34), fill=R.CREAM) for n in ["Morado", "Rojo y negro", "Rosa", "Verde"]]
    S["p_choose"] = R.text_img("Elige tu color", R.font("script", 150))
    S["p_price"] = R.text_img("50,93 €", R.font("serif", 88), fill=R.CREAM)
    S["p_price2"] = R.fit_text("IVA incluido · en caja de regalo", "sans500", 40, 940, fill=R.SOFT)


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
    xs = [R.W / 2 - 250, R.W / 2 + 250]
    bases = [660, 1240]
    for k, m in enumerate(S["p_minis"]):
        cx, base = xs[k % 2], bases[k // 2]
        p = R.ease_out((t - 0.1 - k * 0.12) / 0.7)
        R.place(fr, m, cx, base + (1 - p) * 40, 1.0, p, reflect=False)
        R.reveal(fr, S["p_names"][k], cx, base + 8, t, 0.3 + k * 0.12, 0.6, 16)
    R.reveal(fr, S["p_choose"], R.W / 2, 1320, t, 0.6, 0.7)
    R.reveal(fr, S["p_price"], R.W / 2, 1520, t, 0.85, 0.6)
    R.reveal(fr, S["p_price2"], R.W / 2, 1640, t, 1.0, 0.6)
    return fr


def scene(kind, idx, t, dur):
    if kind == "p_intro":
        return scene_intro(t, dur)
    if kind == "p_lineup":
        return scene_lineup(t, dur)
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

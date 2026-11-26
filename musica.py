"""Música original (caja de música + campanas) para el vídeo. Genera musica.wav."""
import sys
import wave

import numpy as np

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 47.0
OUT = sys.argv[2] if len(sys.argv) > 2 else "build/musica.wav"

BEAT = 60 / 90          # 90 BPM, compás de 3/4
BAR = 3 * BEAT          # 2 s
rng = np.random.default_rng(7)
N = int(SR * (DUR + 3))
L = np.zeros(N)
R = np.zeros(N)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def add(sig, t0, pan=0.0, gain=1.0):
    i = int(t0 * SR)
    if i >= N:
        return
    sig = sig[: N - i] * gain
    L[i:i + len(sig)] += sig * np.sqrt((1 - pan) / 2)
    R[i:i + len(sig)] += sig * np.sqrt((1 + pan) / 2)


def music_box(m, length=2.5, tau=0.9):
    t = np.arange(int(length * SR)) / SR
    f = hz(m)
    s = (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / (tau * 0.5))
         + 0.06 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t / (tau * 0.3))
         + 0.05 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-t / 0.08))
    env = np.minimum(t / 0.003, 1) * np.exp(-t / tau)
    return s * env


def bell(m, length=4.0, tau=1.6):
    t = np.arange(int(length * SR)) / SR
    f = hz(m)
    s = (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / (tau * 0.6))
         + 0.18 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t / (tau * 0.35))
         + 0.08 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-t / 0.15))
    env = np.minimum(t / 0.004, 1) * np.exp(-t / tau)
    return s * env


def pad(notes, length):
    t = np.arange(int(length * SR)) / SR
    s = np.zeros_like(t)
    for m in notes:
        for d in (-0.12, 0.0, 0.12):
            s += np.sin(2 * np.pi * hz(m + d / 1) * t + rng.uniform(0, 6.28))
    a = np.minimum(t / 0.9, 1) * np.minimum((length - t) / 0.9, 1)
    return s * np.clip(a, 0, 1) / (3 * len(notes))


def bass(m, length=2.0):
    t = np.arange(int(length * SR)) / SR
    return np.sin(2 * np.pi * hz(m) * t) * np.minimum(t / 0.01, 1) * np.exp(-t / 0.9)


def jingle(length=0.35):
    n = int(length * SR)
    t = np.arange(n) / SR
    x = rng.standard_normal(n)
    x = np.diff(np.diff(x, prepend=0), prepend=0)  # paso alto
    # "cascabel": ruido modulado por algunos parciales metálicos
    mod = sum(np.sin(2 * np.pi * f * t) for f in (5200, 6900, 8300))
    return x * (0.4 + 0.6 * mod / 3) * np.exp(-t / 0.06) * 0.15


# Acordes (raíz, notas del arpegio) en Re mayor
CH = {
    "D": (50, [62, 69, 74, 78, 81, 78]),
    "Bm": (47, [59, 66, 71, 74, 78, 74]),
    "G": (43, [55, 62, 67, 71, 74, 71]),
    "A": (45, [57, 64, 69, 73, 76, 73]),
}
PAD = {"D": [62, 66, 69], "Bm": [59, 62, 66], "G": [59, 62, 67], "A": [61, 64, 69]}
# melodía por par de compases: (beat, duración en beats, midi)
MEL = {
    "D": [(0, 1, 81), (1, 1, 78), (2, 1, 81), (3, 3, 86)],
    "Bm": [(0, 1, 83), (1, 1, 81), (2, 1, 78), (3, 3, 78)],
    "G": [(0, 1, 79), (1, 1, 83), (2, 1, 86), (3, 2, 83), (5, 1, 81)],
    "A": [(0, 1, 81), (1, 1, 85), (2, 1, 88), (3, 3, 85)],
}

progression = ["D", "Bm", "G", "A", "D", "Bm", "G", "A", "D", "G", "A", "D"]
t = 0.0
for k, ch in enumerate(progression):
    root, arp = CH[ch]
    last = k == len(progression) - 1
    seg = 2 * BAR
    add(pad(PAD[ch], seg + (2.5 if last else 0.6)), t, gain=0.10)
    for bar in range(2):
        tb = t + bar * BAR
        add(bass(root), tb, gain=0.22 if k >= 1 else 0.12)
        if last and bar == 1:
            break
        for e in range(6):
            add(music_box(arp[e] + 12), tb + e * BEAT / 2, pan=0.35 * np.sin(e), gain=0.16)
        if k >= 4:
            for b in range(3):
                add(jingle(), tb + b * BEAT, pan=0.3, gain=1.0 if b == 0 else 0.6)
    for beat, d, m in MEL[ch]:
        if last and beat > 0:
            break
        add(bell(m, length=5 if last else 3.5, tau=2.5 if last else 1.4), t + beat * BEAT,
            pan=-0.15, gain=0.30 if k >= 1 else 0.24)
        if k >= 4:  # octava baja suave en la repetición
            add(bell(m - 12, tau=1.2), t + beat * BEAT, pan=0.15, gain=0.08)
    if last:
        add(bell(74, length=6, tau=2.5), t, pan=0.2, gain=0.18)
        add(bell(78, length=6, tau=2.5), t + 0.05, pan=-0.2, gain=0.14)
    t += seg

# Reverb por convolución con respuesta impulsional sintética
ir_len = int(2.4 * SR)
ti = np.arange(ir_len) / SR


def reverb(x, seed):
    r = np.random.default_rng(seed)
    ir = r.standard_normal(ir_len) * np.exp(-ti / 0.55)
    ir[:int(0.02 * SR)] = 0
    ir /= np.sqrt(np.sum(ir ** 2))
    n = 1 << int(np.ceil(np.log2(len(x) + ir_len)))
    y = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)[: len(x)]
    return y


wetL, wetR = reverb(L, 1), reverb(R, 2)
L = L + 0.35 * wetL
R = R + 0.35 * wetR

n_out = int(DUR * SR)
st = np.stack([L[:n_out], R[:n_out]], axis=1)
tt = np.arange(n_out) / SR
fade = np.minimum(tt / 1.2, 1) * np.clip((DUR - tt) / 2.5, 0, 1)
st *= fade[:, None]
st /= np.max(np.abs(st)) / 0.6
st = np.tanh(st * 1.1) / np.tanh(1.1)

with wave.open(OUT, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((st * 32767).astype("<i2").tobytes())
print("ok", OUT, DUR)

"""Diseño sonoro de «UN SOLO TRAZO». Todo sintetizado; los tiempos salen de cues.json (exportado de la animación)."""
import json, wave, os
import numpy as np

SR = 48000
DUR = 40.0
N = int(SR * DUR)
rng = np.random.default_rng(1971)
here = os.path.dirname(os.path.abspath(__file__))
C = json.load(open(os.path.join(here, 'cues.json')))

dry = np.zeros((2, N))
send = np.zeros((2, N))  # bus de reverb


def t_axis(d):
    return np.arange(int(d * SR)) / SR


def place(sig, t0, gain=1.0, pan=0.0, rev=0.0):
    i0 = int(t0 * SR)
    if i0 >= N:
        return
    if i0 < 0:
        sig = sig[-i0:]; i0 = 0
    sig = sig[: N - i0]
    l, r = np.sqrt((1 - pan) / 2), np.sqrt((1 + pan) / 2)
    for bus, g in ((dry, gain), (send, gain * rev)):
        bus[0, i0:i0 + len(sig)] += sig * g * l
        bus[1, i0:i0 + len(sig)] += sig * g * r


def band(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.clip((f - lo * .7) / (lo * .3 + 1e-9), 0, 1) * np.clip((hi * 1.3 - f) / (hi * .3), 0, 1)
    return np.fft.irfft(X * m, len(x))


def env(n, a, d, curve=6.0):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) * curve / max(d, 1e-4))
    return e


def norm(x):
    return x / (np.max(np.abs(x)) + 1e-9)


# ---------- instrumentos ----------
def thump(f0=55, f1=38, d=.45, click=.15):
    t = t_axis(d)
    f = f1 + (f0 - f1) * np.exp(-t * 18)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7 / d)
    c = band(rng.standard_normal(len(t)), 800, 4000) * np.exp(-t * 120)
    return s + click * norm(c)


def heartbeat():
    a = thump(62, 40, .35, .04)
    b = thump(55, 38, .4, .03) * .7
    out = np.zeros(int(.8 * SR)); out[:len(a)] += a
    o = int(.17 * SR); out[o:o + len(b)] += b
    return out


def step():
    d = .12; t = t_axis(d)
    n = band(rng.standard_normal(len(t)), 300, 3500) * np.exp(-t * 55)
    lo = np.sin(2 * np.pi * 90 * t) * np.exp(-t * 40)
    return norm(n) * .7 + lo * .6


def kick(f0=120, d=.5):
    t = t_axis(d)
    f = 42 + (f0 - 42) * np.exp(-t * 30)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6)
    c = band(rng.standard_normal(len(t)), 1500, 6000) * np.exp(-t * 200)
    return np.tanh(1.6 * (s + .25 * norm(c)))


def hat(d=.06):
    t = t_axis(d)
    return norm(band(rng.standard_normal(len(t)), 7000, 15000)) * np.exp(-t * 70)


def snare(d=.35):
    t = t_axis(d)
    n = norm(band(rng.standard_normal(len(t)), 1200, 9000)) * np.exp(-t * 18)
    b = np.sin(2 * np.pi * 185 * t) * np.exp(-t * 30)
    return n * .8 + b * .5


def whoosh(d=.5, lo=200, hi=5000, rise=True):
    n = int(d * SR); x = rng.standard_normal(n)
    out = np.zeros(n); hop = 512; win = np.hanning(2048)
    for i in range(0, n - 2048, hop):
        u = i / n; u = u if rise else 1 - u
        fc = lo * (hi / lo) ** u
        seg = band(x[i:i + 2048] * win, fc * .6, fc * 1.6)
        out[i:i + 2048] += seg
    e = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return norm(out) * e


def tone(freqs, d, a=.01, decay=3.0, harm=(1, .5, .25, .12)):
    t = t_axis(d); s = np.zeros(len(t))
    for f in freqs:
        for k, h in enumerate(harm, 1):
            s += h * np.sin(2 * np.pi * f * k * t + rng.random() * 6) * np.exp(-t * decay * k * .6)
    return s * np.minimum(1, t / a)


def pad(freqs, d, swell=2.0, release=2.0):
    t = t_axis(d); s = np.zeros(len(t))
    for f in freqs:
        for det in (-.6, 0, .6):
            s += np.sin(2 * np.pi * (f + det) * t + rng.random() * 6)
            s += .3 * np.sin(2 * np.pi * (f * 2 + det) * t + rng.random() * 6)
    e = np.minimum(1, t / swell) * np.minimum(1, (d - t) / release)
    return norm(s) * np.clip(e, 0, 1)


def riser(d, f0, f1):
    t = t_axis(d)
    f = f0 * (f1 / f0) ** (t / d)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) + .4 * np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR)
    n = whoosh(d, 400, 9000, True) * .6
    return (norm(s) * .5 + n) * (t / d) ** 2


# ---------- composición ----------
# 0–4 s: latidos sobre un silencio de papel
for i, h in enumerate(C['heart']):
    place(heartbeat(), h, .9 + .05 * i, 0, .15)
place(pad([55, 82.41], 4.4, 3.5, .6), 0, .10, 0, .2)

# 4–10.6 s: pisadas, respiración y pulso a tempo de zancada
for i, s_ in enumerate(C['steps']):
    place(step(), s_, .55 if s_ < 11 else .7, -.25 if i % 2 else .25, .05)
stride = C['steps'][2] - C['steps'][0]
beat0 = C['steps'][0]
t = beat0
while t < 10.9:
    k = int(round((t - beat0) / stride))
    place(kick(110, .45), t, .55 if k % 2 == 0 else .35, 0, .05)
    place(hat(), t + stride / 2, .12, .3, 0)
    if k % 4 == 2:
        place(snare(), t, .28, -.1, .15)
    t += stride
for i in range(9):  # respiración rítmica
    tb = 5.0 + i * stride * 2
    b = band(rng.standard_normal(int(.28 * SR)), 500, 2600) * np.sin(np.pi * np.linspace(0, 1, int(.28 * SR))) ** 2
    place(norm(b), tb, .09, .1, .1)
place(pad([55, 82.41, 110], 7.0, 2.5, 1.0), 4.0, .14, 0, .3)

# 10.15 – 18 s: el trazo sube; palabras con golpe de bombo
place(riser(.85, 120, 600), 10.15 - .3, .25, 0, .2)
for k_ in C['kicks']:
    place(kick(140, .9), k_ - .02, 1.0, 0, .25)
    place(thump(48, 30, 1.2, 0), k_ - .02, .5, 0, .3)
    place(snare(.4), k_ + .0, .25, 0, .4)
t = 11.67
while t < 17.9:  # pulso medio tiempo
    place(hat(.05), t, .10, -.3, 0); place(hat(.05), t + .4, .07, .3, 0)
    t += .8
place(pad([58.27, 87.31, 116.54], 7.3, 1.5, 1.0), 10.9, .16, 0, .3)

# 18 – 26 s: montaje que acelera
t, dt = 18.0, .36
while t < 23.2:
    place(kick(115, .4), t, .6, 0, .05)
    place(hat(), t + dt / 2, .14, .25, 0)
    t += dt; dt = max(.24, dt * .97)
for s_ in C['dribble']:
    place(thump(150, 90, .25, .5), s_, .65, .1, .1)
place(whoosh(.3, 800, 4000), C['release'] - .08, .25, .2, .1)
sw = norm(band(rng.standard_normal(int(.45 * SR)), 2500, 11000)) * np.sin(np.pi * np.linspace(0, 1, int(.45 * SR))) ** 1.5
place(sw, C['swish'], .5, .35, .3)
for i, c_ in enumerate(C['cuts']):
    place(kick(160, .5), c_, .95, 0, .15)
    place(snare(.3), c_ + .005, .45 + .05 * i, (-1) ** i * .3, .25)
    place(whoosh(.22, 600, 7000), c_ - .11, .25, (-1) ** i * .5, 0)
place(riser(2.8, 90, 900), 23.2, .28, 0, .3)
place(pad([61.74, 92.5, 123.47], 8.0, 3, .05), 18.0, .18, 0, .3)

# whooshes de los barridos de cámara
for w in C['whoosh']:
    place(whoosh(.45, 150, 6000), w - .25, .45, 0, .1)

# 26 s: corte seco. Silencio. Respiración. «ATLETA.»
freeze_i = int(C['freeze'] * SR)
fade = int(.012 * SR)
for bus in (dry, send):
    bus[:, freeze_i:freeze_i + fade] *= np.linspace(1, 0, fade)
    bus[:, freeze_i + fade:int(28.6 * SR)] = 0
br = band(rng.standard_normal(int(1.2 * SR)), 300, 3000) * np.sin(np.pi * np.linspace(0, 1, int(1.2 * SR))) ** 2
place(norm(br), C['breath'], .22, 0, .3)
place(thump(45, 28, 2.5, 0), C['atleta'], .7, 0, .5)
place(tone([55, 82.41], 2.4, .02, 1.2), C['atleta'], .18, 0, .6)
place(pad([55, 82.41, 130.81], 2.6, 1.2, 1.4), 29.6, .12, 0, .4)

# 32 – 35.2 s: el trazo dibuja el Swoosh
l0, l1 = C['lineDraw']
d = l1 - l0 + .3
scr = band(rng.standard_normal(int(d * SR)), 900, 6000)
tt = t_axis(d)
speed = np.clip(3 * (1 - np.clip(tt / (l1 - l0), 0, 1)) ** 2, 0, 1)  # velocidad del trazo (eoC derivada)
scr *= speed * (.7 + .3 * np.sin(tt * 60))
place(norm(scr), l0, .3, -.3, .2)
place(riser(2.0, 70, 520), C['impact'] - 2.0, .4, 0, .3)

# 35.2 s: impacto Volt
imp = C['impact']
place(thump(70, 26, 2.2, .3), imp, 1.0, 0, .4)
place(kick(170, 1.0), imp, .8, 0, .3)
place(norm(band(rng.standard_normal(int(1.5 * SR)), 300, 12000)) * np.exp(-t_axis(1.5) * 5), imp, .45, 0, .7)
place(pad([55, 82.41, 110, 138.59, 164.81], 4.8, .05, 2.4), imp, .26, 0, .7)

# 37.75 s: JUST DO IT. — golpe grave y eco que se apaga
tg = C['tagline']
place(thump(52, 30, 2.0, .1), tg, .8, 0, .6)
place(tone([110, 164.81], 2.2, .005, 2.0, (1, .4, .2, .1, .05)), tg, .16, 0, .7)
for i, dl in enumerate((.38, .76, 1.14)):
    place(thump(52, 30, 1.2, .05), tg + dl, .25 * (.5 ** i), (-1) ** i * .4, .6)

# ---------- reverb (convolución con respuesta impulsiva sintética) ----------
ir_len = int(2.8 * SR)
tir = np.arange(ir_len) / SR
ir = np.stack([rng.standard_normal(ir_len), rng.standard_normal(ir_len)]) * np.exp(-tir * 2.6)
ir[:, :int(.012 * SR)] = 0
ir = np.stack([band(ch, 150, 7000) for ch in ir])
ir /= np.sqrt(np.sum(ir ** 2))
nfft = 1 << int(np.ceil(np.log2(N + ir_len)))
wet = np.stack([np.fft.irfft(np.fft.rfft(send[c], nfft) * np.fft.rfft(ir[c], nfft), nfft)[:N] for c in range(2)])
for bus in (wet,):  # el silencio de 26 s también corta la cola
    bus[:, freeze_i + fade:int(28.6 * SR)] *= 0
mix = dry + .55 * wet

# master: limitador suave y fundidos
mix = np.tanh(mix * 1.2) / np.tanh(1.2)
mix /= np.max(np.abs(mix)) / .89
mix[:, -int(.4 * SR):] *= np.linspace(1, 0, int(.4 * SR))
pcm = (mix.T * 32767).astype('<i2')
os.makedirs(os.path.join(here, 'out'), exist_ok=True)
with wave.open(os.path.join(here, 'out', 'audio.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('audio listo', mix.shape, 'pico', float(np.max(np.abs(mix))))

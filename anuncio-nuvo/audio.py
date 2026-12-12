# Música y efectos sintetizados para el anuncio de NUVO (19 s, 120 BPM, re menor).
import numpy as np, wave

SR = 48000; DUR = 19.0; N = int(SR * DUR)
rng = np.random.default_rng(4)
t = np.arange(N) / SR
L = np.zeros(N); R = np.zeros(N)

def add(sig, at, gain=1.0, pan=0.0):
    i = int(at * SR); sig = sig[: max(0, N - i)]
    l = np.cos((pan + 1) * np.pi / 4); r = np.sin((pan + 1) * np.pi / 4)
    L[i:i + len(sig)] += sig * gain * l * 1.414; R[i:i + len(sig)] += sig * gain * r * 1.414

def env(n, a, d, curve=4.0):
    x = np.arange(n) / SR; e = np.minimum(1, x / max(a, 1e-4)) * np.exp(-np.maximum(0, x - a) * curve / max(d, 1e-4)); return e

def lp(x, cutoff):
    # filtro paso bajo de un polo (cutoff puede ser array)
    c = np.broadcast_to(np.asarray(cutoff, float), x.shape)
    a = 1 - np.exp(-2 * np.pi * c / SR); y = np.zeros_like(x); s = 0.0
    for i in range(len(x)): s += a[i] * (x[i] - s); y[i] = s
    return y

def hp(x, cutoff): return x - lp(x, cutoff)

def saw(f, n, ph=0): x = (np.arange(n) / SR * f + ph) % 1; return 2 * x - 1

midi = lambda m: 440 * 2 ** ((m - 69) / 12)

# ---------- pad (re menor: Dm - Bb - F - C, 2 s cada acorde) ----------
chords = [[50, 57, 62, 65], [46, 53, 58, 62], [41, 53, 57, 60], [48, 55, 60, 64]]
pad = np.zeros(N)
for b in range(10):
    t0 = b * 2.0; n = int(2.6 * SR); ch = chords[b % 4]
    s = np.zeros(n)
    for m in ch:
        for det in (-0.12, 0.0, 0.11):
            s += saw(midi(m + det), n, rng.random())
    e = np.minimum(1, np.arange(n) / (0.5 * SR)) * np.minimum(1, (n - np.arange(n)) / (0.6 * SR))
    i = int(t0 * SR); m_ = min(n, N - i); pad[i:i + m_] += (s * e)[:m_]
cut = 400 + 1800 * np.clip((t - 2) / 10, 0, 1) ** 1.5
cut[t > 12] = 2600; cut[(t > 12) & (t < 12.4)] = 6000
pad = lp(pad, cut) * 0.05
pad *= np.where(t < 2, 0.55, 1) * np.where(t > 15, np.clip(1.25 - (t - 15) / 4.0, 0.55, 1.25), 1)
L += pad; R += np.roll(pad, 240)

# ---------- bajo ----------
roots = [38, 34, 29, 36]
for b in range(16, 48):          # corcheas de 2 a 12 s (subdivisión 0.25 s)
    tt = b * 0.25; f = midi(roots[int(tt // 2) % 4])
    n = int(0.24 * SR); x = np.arange(n) / SR
    s = (np.sin(2 * np.pi * f * x) + 0.4 * saw(f, n)) * env(n, 0.005, 0.2, 3)
    add(lp(s, 900) * 0.22, tt)
for tt, m in [(12, 38), (13.5, 34), (15, 38)]:
    n = int(1.5 * SR); x = np.arange(n) / SR
    add(np.sin(2 * np.pi * midi(m) * x) * env(n, 0.01, 1.4, 2.5) * 0.35, tt)

# ---------- batería ----------
def kick(g=1.0):
    n = int(0.5 * SR); x = np.arange(n) / SR
    f = 45 + 120 * np.exp(-x * 30); ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) * np.exp(-x * 7) + 0.3 * rng.standard_normal(n) * np.exp(-x * 120)) * g
def hat(g=1.0, open_=False):
    n = int((0.25 if open_ else 0.06) * SR)
    return hp(rng.standard_normal(n), 7000) * env(n, 0.001, 0.2 if open_ else 0.04, 5) * g
def snare(g=1.0):
    n = int(0.35 * SR); x = np.arange(n) / SR
    return (hp(rng.standard_normal(n), 1500) * np.exp(-x * 14) + np.sin(2 * np.pi * 190 * x) * np.exp(-x * 25) * .6) * g
for b in range(4, 24):                       # negras 2–12 s
    tt = b * 0.5; add(kick(0.55), tt)
    if b % 2 == 1 and tt >= 6: add(snare(0.18), tt, pan=0.05)
for b in range(24, 96):                      # semicorcheas de hat 6–12 s
    tt = b * 0.125
    if tt >= 6 and tt < 11.9: add(hat(0.06 + 0.04 * (b % 2 == 0)), tt, pan=0.3 if b % 4 else -0.3)
for tt in (12.0, 13.0, 14.0, 15.0): add(kick(0.7), tt)

# ---------- arpegio de cristal 6–12 s ----------
arp = [74, 77, 81, 86, 81, 77]
for b in range(48, 96):
    tt = b * 0.125
    if tt >= 11.75: break
    m = arp[b % 6] + (0 if int(tt // 2) % 2 == 0 else -2)
    n = int(0.35 * SR); x = np.arange(n) / SR; f = midi(m)
    s = (np.sin(2 * np.pi * f * x) + 0.3 * np.sin(2 * np.pi * f * 2.01 * x) + 0.15 * np.sin(2 * np.pi * f * 3.99 * x)) * env(n, 0.002, 0.3, 6)
    add(s * 0.05, tt, pan=np.sin(b * 0.9) * 0.6)

# ---------- efectos ----------
def whoosh(dur, up=True, g=1.0):
    n = int(dur * SR); x = np.arange(n) / n
    c = (300 + 9000 * (x if up else 1 - x) ** 2)
    s = lp(rng.standard_normal(n), c) * np.sin(np.pi * x) ** 1.5
    return s * g
def impact(g=1.0, tail=2.0):
    n = int(tail * SR); x = np.arange(n) / SR
    f = 30 + 70 * np.exp(-x * 10); ph = 2 * np.pi * np.cumsum(f) / SR
    boom = np.sin(ph) * np.exp(-x * 2.2)
    crash = hp(rng.standard_normal(n), 3000) * np.exp(-x * 2.8) * 0.35
    return (boom + crash) * g
def chime(base, g=1.0, dur=2.2):
    n = int(dur * SR); x = np.arange(n) / SR; s = np.zeros(n)
    for k, (r, a) in enumerate([(1, 1), (2.76, .5), (5.4, .25), (8.93, .12)]):
        s += a * np.sin(2 * np.pi * base * r * x + k) * np.exp(-x * (2.5 + k * 1.5))
    return s * np.minimum(1, x / 0.002) * g
def riser(dur, g=1.0):
    n = int(dur * SR); x = np.arange(n) / n
    noise = lp(rng.standard_normal(n), 500 + 9000 * x ** 2)
    f = 200 + 900 * x ** 2; tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.3
    return (noise + tone) * x ** 2 * g
def pop(f=900, g=1.0):
    n = int(0.12 * SR); x = np.arange(n) / SR
    return np.sin(2 * np.pi * (f + 600 * np.exp(-x * 40)) * x) * np.exp(-x * 40) * g
def click(g=1.0):
    n = int(0.03 * SR); return hp(rng.standard_normal(n), 2000) * env(n, 0.0005, 0.02, 6) * g

add(impact(0.9, 2.2), 0.0)
add(whoosh(0.7, True, 0.35), 0.05, pan=-0.5)                 # haz de luz que corta
add(chime(midi(86), 0.12), 0.25, pan=-0.4); add(chime(midi(93), 0.08), 0.65, pan=0.4)
add(riser(1.0, 0.35), 1.0)
add(whoosh(0.45, False, 0.5), 1.8); add(impact(0.5, 1.2), 2.0)  # transición a presentación
add(chime(midi(81), 0.16), 2.75); add(chime(midi(88), 0.12), 2.8, pan=0.5)  # el haz toca el cristal
add(pop(1500, 0.12), 2.95)                                   # pantalla enciende
for i, tt in enumerate((6.35, 8.35, 10.35)):                 # tarjetas de cristal
    add(whoosh(0.5, True, 0.3), tt - 0.1, pan=0.5)
    add(chime(midi(84 + i * 3), 0.12), tt + 0.35, pan=0.45)
for tt in (6.15, 8.1, 10.1): add(whoosh(0.3, False, 0.18), tt - 0.15, pan=-0.3)
add(click(0.5), 10.12); add(pop(700, 0.25), 11.25); add(pop(1000, 0.2), 11.55)
add(riser(1.5, 0.55), 10.5)
add(impact(1.0, 3.0), 12.0); add(chime(midi(74), 0.18, 3.0), 12.02); add(chime(midi(81), 0.12, 3), 12.05, pan=-0.6)
add(whoosh(0.6, False, 0.45), 14.6); add(impact(0.6, 2.5), 15.0)
add(chime(midi(86), 0.2, 3.5), 15.35); add(chime(midi(90), 0.12, 3.5), 15.4, pan=0.4); add(chime(midi(93), 0.1, 3.5), 15.45, pan=-0.4)
add(pop(1200, 0.18), 16.25); add(chime(midi(98), 0.06, 2), 16.7)

# ---------- reverberación ----------
def reverb(x, sec=2.2, mix=0.22):
    n = int(sec * SR); ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 3.2); ir = lp(ir, 5000); ir /= np.sqrt((ir ** 2).sum())
    m = 1 << int(np.ceil(np.log2(len(x) + n)))
    wet = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:len(x)]
    return x * (1 - mix) + wet * mix * 1.6
L = reverb(L); R = reverb(R)

# fades y masterización
fade = np.clip((DUR - t) / 0.45, 0, 1); L *= fade; R *= fade
st = np.stack([L, R], 1); st = np.tanh(st * 1.6) / np.tanh(1.6)
st /= np.abs(st).max() / 0.92
with wave.open('audio.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype('<i2').tobytes())
print('ok', st.shape)

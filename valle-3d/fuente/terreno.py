"""Relieve del valle. La misma fórmula está portada a JavaScript en ../index.html.

Ejes de Blender: X = derecha, Y = al frente, Z = arriba. La cámara está en (0, 0).
"""
import numpy as np

# Colina: centro (x, y), semiejes y altura en metros.
COLINA = dict(x=6.3, y=20.5, rx=5.7, ry=7.0, h=3.2)

# (longitud de onda, ángulo, fase, amplitud)
ONDAS = [
    (47.0, 0.35, 1.1, 0.26), (31.0, 1.45, 4.0, 0.17), (19.0, 2.30, 0.4, 0.10),
    (11.3, 0.90, 2.2, 0.055), (6.7, 2.75, 5.1, 0.030), (3.9, 1.85, 3.3, 0.018),
]


def _suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def altura(x, y):
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    z = np.zeros(np.broadcast(x, y).shape)
    for L, a, f, amp in ONDAS:
        z = z + amp * np.sin((x * np.cos(a) + y * np.sin(a)) * 2 * np.pi / L + f)

    # Colina: borde ligeramente irregular para que no parezca una campana perfecta.
    c = COLINA
    dx, dy = (x - c["x"]) / c["rx"], (y - c["y"]) / c["ry"]
    ang = np.arctan2(dy, dx)
    k = 1 + 0.09 * np.cos(ang + 2.6) + 0.10 * np.sin(2 * ang + 0.7) + 0.05 * np.sin(3 * ang + 2.1)
    r2 = (dx * dx + dy * dy) / (k * k)
    z = z + c["h"] / (1 + 0.62 * r2 ** 1.45) ** 2.0
    # hombro bajo que alarga la loma hacia la izquierda
    z = z + 0.55 * np.exp(-(((x - 0.8) / 4.5) ** 2 + ((y - 24.5) / 5.5) ** 2))

    # Paredes del valle: suben a los lados y al fondo.
    d = np.sqrt(x * x + y * y)
    th = np.arctan2(x, y)
    cresta = (0.62 + 0.26 * np.sin(3 * th + 0.6) + 0.15 * np.sin(7 * th + 2.0)
              + 0.07 * np.sin(17 * th + 1.0) + 0.03 * np.sin(41 * th))
    z = z + 34 * _suave(170, 620, d) * cresta
    cresta2 = (0.60 + 0.24 * np.sin(4 * th + 3.4) + 0.16 * np.sin(9 * th + 0.3)
               + 0.06 * np.sin(23 * th + 2.0) + 0.03 * np.sin(57 * th + 1.0))
    z = z + 95 * _suave(700, 1900, d) * cresta2
    return z


# ---------------------------------------------------------------- viento
# Ráfagas: ondas que avanzan a unos 3-5 m/s y completan ciclos enteros en DURACION,
# de modo que la animación se repite sin corte.
DURACION = 3.0                       # segundos
FPS = 30
RUMBO = 0.28                         # radianes: sopla hacia la derecha y un poco al fondo
# (longitud de onda en m, desvío del rumbo, ciclos por bucle, fase, amplitud)
RAFAGAS = [
    (14.5, 0.12, 1, 0.4, 0.40), (8.6, -0.38, 1, 2.1, 0.32),
    (5.1, 0.45, 2, 4.4, 0.18), (3.0, -0.15, 3, 1.2, 0.10),
]

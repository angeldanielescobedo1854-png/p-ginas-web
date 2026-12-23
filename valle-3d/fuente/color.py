"""Curva de revelado. escena.py la aplica al revés a la foto del cielo para que salga intacta."""
import numpy as np

K = 1.35


def a_srgb(x):
    x = np.clip(x, 0, None)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - 0.055)


def revelar(lin):
    return a_srgb(1 - np.exp(-K * np.clip(lin, 0, None)))


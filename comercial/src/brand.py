"""LUMBRA brand artwork: logo outlines, bottle label, can wrap (SVG -> PNG via Chromium)."""
import sys, os, subprocess, json
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
FONTS, OUT = sys.argv[1], sys.argv[2]
ORANGE, DEEP, INK, CREAM = '#FF5A0A', '#D93600', '#0A0D2B', '#FFF3E0'

def outline(font, text, track=0):
    f = TTFont(f'{FONTS}/{font}.ttf'); gs = f.getGlyphSet(); cm = f.getBestCmap(); x = 0; d = []
    for ch in text:
        g = cm[ord(ch)]; p = SVGPathPen(gs); gs[g].draw(TransformPen(p, (1, 0, 0, -1, x, 0))); d.append(p.getCommands())
        x += gs[g].width + track
    return ' '.join(d), x - track, f['OS/2'].sCapHeight

def wordmark():
    """LUMBR from the font + a custom final A: an open arch sheltering a glowing dot."""
    d, w, cap = outline('unbounded', 'LUMBR', 14)
    x0 = w + 10; t = cap * .33; W = cap * 1.18
    a = (f'M{x0} 0 L{x0+W*.36} {-cap} L{x0+W*.64} {-cap} L{x0+W} 0 L{x0+W-t*1.12} 0 L{x0+W*.5} {-cap*.70} L{x0+t*1.12} 0 Z')
    r = cap * .125; cx = x0 + W * .5; cy = -r
    k = .5523 * r
    dot = (f'M{cx-r} {cy} C{cx-r} {cy-k} {cx-k} {cy-r} {cx} {cy-r} C{cx+k} {cy-r} {cx+r} {cy-k} {cx+r} {cy} '
           f'C{cx+r} {cy+k} {cx+k} {cy+r} {cx} {cy+r} C{cx-k} {cy+r} {cx-r} {cy+k} {cx-r} {cy} Z')
    return d + ' ' + a, dot, x0 + W, cap

L, DOT, LW, CAP = wordmark()
def logo(cx, cy, width, col, dot, extra=''):
    s = width / LW
    return f'<g transform="translate({cx-width/2},{cy+CAP*s/2}) scale({s})" {extra}><path d="{L}" fill="{col}"/><path d="{DOT}" fill="{dot}"/></g>'
def txt(font, t, cx, cy, h, col, track=0, extra=''):
    d, w, cap = outline(font, t, track); s = h / cap
    return f'<path transform="translate({cx-w*s/2},{cy+h/2}) scale({s})" d="{d}" fill="{col}" {extra}/>'
import math
def rays(cx, cy, r0, r1, n, w, col, op=1, half=False):
    o = []
    for i in range(n):
        a = (math.pi * (i + .5) / n + math.pi) if half else 2 * math.pi * i / n
        o.append(f'<line x1="{cx+r0*math.cos(a)}" y1="{cy+r0*math.sin(a)}" x2="{cx+r1*math.cos(a)}" y2="{cy+r1*math.sin(a)}" stroke="{col}" stroke-width="{w}" stroke-linecap="round" opacity="{op}"/>')
    return ''.join(o)

def panel(cx, W, H, k=1.0):
    """One front face of the artwork, centred on cx."""
    y = H * .5
    return (rays(cx, y, H*.30, H*.95, 40, H*.012, CREAM, .16)
            + f'<circle cx="{cx}" cy="{y}" r="{H*.29}" fill="none" stroke="{CREAM}" stroke-width="{H*.006}" opacity=".0"/>'
            + logo(cx, y, W*k, CREAM, '#FFC21A'))

def bottle_label():
    W, H = 6144, 1300
    s = f'<rect width="{W}" height="{H}" fill="{ORANGE}"/>'
    s += f'<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FF7A1A"/><stop offset=".55" stop-color="{ORANGE}"/><stop offset="1" stop-color="{DEEP}"/></linearGradient><rect width="{W}" height="{H}" fill="url(#g)"/>'
    for i in range(2):
        cx = W * (.25 + .5 * i)
        s += panel(cx, 1980, H)
        s += txt('montserrat800', 'SPARKLING COLA', cx, H*.735, 62, CREAM, 260)
        s += txt('montserrat800', 'ORIGINAL GLOW', cx, H*.265, 50, CREAM, 300)
        cx2 = W * (.5 * i)
        for q in (cx2, cx2 + W if i == 0 else cx2):
            s += rays(q, H*.62, 120, 230, 9, 22, CREAM, 1, True) + f'<path d="M{q-90} {H*.62} a90 90 0 0 1 180 0 Z" fill="#FFC21A"/>' + txt('montserrat800', '355 ML', q, H*.72, 44, CREAM, 120)
    for y, h, c in ((0, 70, INK), (84, 14, CREAM), (H-70, 70, INK), (H-98, 14, CREAM)):
        s += f'<rect y="{y}" width="{W}" height="{h}" fill="{c}"/>'
    return W, H, s

def can_wrap():
    W, H = 6144, 3300
    s = f'<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FF7414"/><stop offset=".6" stop-color="{ORANGE}"/><stop offset="1" stop-color="{DEEP}"/></linearGradient><rect width="{W}" height="{H}" fill="url(#g)"/>'
    for i in range(2):
        cx = W * (.25 + .5 * i)
        s += f'<clipPath id="c{i}"><rect x="{W*.5*i}" width="{W*.5}" height="{H}"/></clipPath><g clip-path="url(#c{i})">'
        s += rays(cx, H*.80, 760, 3200, 34, 42, INK, .20, True)
        s += f'<path d="M{cx-620} {H*.80} a620 620 0 0 1 1240 0 Z" fill="#FFC21A"/>'
        s += '</g>'
        s += f'<rect x="{W*.5*i}" y="{H*.80}" width="{W*.5}" height="{H*.2}" fill="{INK}"/>'
        s += logo(cx, H*.40, 2050, CREAM, '#FFC21A')
        s += txt('montserrat800', 'SPARKLING COLA', cx, H*.515, 92, CREAM, 260)
        s += txt('montserrat800', 'TASTE THE GLOW', cx, H*.865, 84, CREAM, 260)
        s += txt('montserrat800', '355 ML', cx, H*.915, 58, '#FFC21A', 200)
    s += f'<rect y="{H*.795}" width="{W}" height="22" fill="{CREAM}"/>'
    return W, H, s

jobs = {'label': bottle_label(), 'can': can_wrap()}
W, H = 3000, 900
jobs['logo'] = (W, H, f'<rect width="{W}" height="{H}" fill="{ORANGE}"/>' + logo(W/2, H/2, 2500, CREAM, '#FFC21A'))
for n, (w, h, s) in jobs.items():
    open(f'{OUT}/{n}.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{s}</svg>')
json.dump({'letters': L, 'dot': DOT, 'w': LW, 'cap': CAP}, open(f'{OUT}/logo.json', 'w'))
for n, d, c in (('letters', L, CREAM), ('dot', DOT, '#FFC21A')):
    open(f'{OUT}/mark_{n}.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{LW}" height="{CAP}" viewBox="0 {-CAP} {LW} {CAP}"><path d="{d}" fill="{c}"/></svg>')

#!/usr/bin/env python3
"""Generate src/kiwi-mascot.svg: Kiwi the Bird, drawn close to a real kiwi.

Real-kiwi traits: pear-shaped body with no visible wings or tail, shaggy
hair-like feathers hanging downwards, small head held low, long slender
slightly down-curved pale beak with nostrils at the tip, whiskers at the
beak base, small dark eyes, thick scaly legs with strong clawed toes.

Flat colour layers only (no gradients). Deterministic (fixed seed).
Usage: gen-mascot.py [output.svg]
"""
import math
import random
import sys

random.seed(7)
W = H = 512

# Palette
FEATHER = ["#5B3E25", "#6B4A2D", "#7A5735", "#4A321E", "#86623D", "#3D2918"]
LIGHTS = ["#8F6B44", "#86623D", "#7A5735"]
MIDS = ["#6B4A2D", "#5B3E25", "#7A5735"]
DARKS = ["#4A321E", "#3D2918", "#5B3E25"]


def feather_color(y):
    """Light feathers on the back, dark ones underneath: shading without gradients."""
    t = min(max((y - 130) / 260, 0), 1) + random.uniform(-0.2, 0.2)
    return random.choice(LIGHTS if t < 0.35 else MIDS if t < 0.7 else DARKS)
BODY = "#654528"
SHADOW = "#3F2A17"
HIGHLIGHT = "#8F6B44"
BEAK = "#D9C6A3"
BEAK_LINE = "#A88E6A"
LEG = "#8E8675"
LEG_DARK = "#6A6356"
CLAW = "#3A342C"
EYE = "#120C08"
WHISKER = "#2A1C10"

# Silhouette (body + head), cubic Bézier segments: start point + (c1, c2, end) triples.
START = (70, 300)
SEGS = [
    ((62, 220), (130, 140), (230, 132)),   # rump up over the back
    ((305, 128), (350, 158), (368, 176)),  # back down to the nape
    ((382, 166), (412, 178), (420, 206)),  # crown of the head
    ((428, 228), (418, 246), (400, 252)),  # face / forehead to chin
    ((392, 270), (392, 300), (370, 330)),  # throat to chest
    ((340, 372), (270, 390), (200, 386)),  # belly
    ((130, 382), (78, 360), (70, 300)),    # under the rump, back to start
]


def bez(p0, p1, p2, p3, t):
    u = 1 - t
    return (u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
            u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1])


def outline_points(n=40):
    pts, p0 = [], START
    for c1, c2, p3 in SEGS:
        for i in range(n):
            pts.append(bez(p0, c1, c2, p3, i / n))
        p0 = p3
    return pts


POLY = outline_points()


def inside(x, y):
    hit, j = False, len(POLY) - 1
    for i in range(len(POLY)):
        xi, yi = POLY[i]
        xj, yj = POLY[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            hit = not hit
        j = i
    return hit


def path_d():
    d = f"M{START[0]} {START[1]}"
    for c1, c2, p3 in SEGS:
        d += f" C{c1[0]} {c1[1]} {c2[0]} {c2[1]} {p3[0]} {p3[1]}"
    return d + " Z"


def feather(x, y, length, angle, color, width, opacity):
    """A single hair-like feather: a slightly curved tapered stroke."""
    a = math.radians(angle)
    ex, ey = x + math.cos(a) * length, y + math.sin(a) * length
    bend = random.uniform(-0.25, 0.25) * length
    mx = (x + ex) / 2 - math.sin(a) * bend
    my = (y + ey) / 2 + math.cos(a) * bend
    return (f'<path d="M{x:.0f} {y:.0f}Q{mx:.0f} {my:.0f} {ex:.0f} {ey:.0f}" '
            f'stroke="{color}" stroke-width="{width:.1f}" stroke-opacity="{opacity:.1f}"/>')


def feathers():
    out = []
    # Feathers hang down and back: direction depends on position (head ~ down-right, body ~ down-left).
    for _ in range(2000):
        x, y = random.uniform(60, 430), random.uniform(120, 395)
        if not inside(x, y):
            continue
        head = x > 350 and y < 260
        base = 70 if head else 105 + (230 - x) * 0.06
        angle = base + random.uniform(-18, 18)
        length = random.uniform(8, 14) if head else random.uniform(14, 28)
        out.append(feather(x, y, length, angle, feather_color(y),
                           random.uniform(1.4, 2.6), random.uniform(0.55, 0.95)))
    return out


def fringe():
    """Shaggy hair hanging below the belly and rump outline."""
    out = []
    for (x, y) in POLY:
        if y < 300 or x > 385 or random.random() < 0.35:
            continue
        for _ in range(2):
            out.append(feather(x + random.uniform(-4, 4), y - random.uniform(2, 8),
                               random.uniform(10, 20), 95 + random.uniform(-15, 25),
                               random.choice(FEATHER[:4] + [SHADOW]), random.uniform(1.6, 2.4), 0.95))
    return out


def leg(x0, y0, x1, y1, toe_dir):
    """Thick scaly tarsus from (x0,y0) to the ankle (x1,y1), then a clawed foot."""
    s = [f'<path d="M{x0-15} {y0} L{x1-11} {y1} L{x1+11} {y1} L{x0+15} {y0} Z" fill="{LEG}"/>']
    # scales
    for i in range(1, 8):
        t = i / 8
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        w = 13 - 2 * t
        s.append(f'<path d="M{cx-w:.0f} {cy:.0f} q{w:.0f} 5 {2*w:.0f} 0" stroke="{LEG_DARK}" stroke-width="1.6" fill="none"/>')
    # three forward toes and a small hind toe
    for ang, ln in ((toe_dir - 30, 32), (toe_dir, 42), (toe_dir + 28, 32)):
        a = math.radians(ang)
        tx, ty = x1 + math.cos(a) * ln, y1 + math.sin(a) * ln * 0.35 + 6
        s.append(f'<path d="M{x1} {y1+2} L{tx:.0f} {ty:.0f}" stroke="{LEG}" stroke-width="11" stroke-linecap="round"/>')
        cx, cy = tx + math.cos(a) * 7, ty + 2.5
        s.append(f'<path d="M{tx:.0f} {ty:.0f} L{cx:.0f} {cy:.0f}" stroke="{CLAW}" stroke-width="4.5" stroke-linecap="round"/>')
    a = math.radians(toe_dir + 180)
    hx, hy = x1 + math.cos(a) * 14, y1 + 4
    s.append(f'<path d="M{x1} {y1} L{hx:.0f} {hy:.0f}" stroke="{LEG}" stroke-width="8" stroke-linecap="round"/>')
    return s


def beak():
    # Long, slender, slightly down-curved; base at the face, nostrils at the tip.
    upper = "M410 226 C440 238 470 268 492 322"
    lower = "C494 328 489 330 486 326 C466 282 438 254 404 246 Z"
    s = [f'<path d="{upper} {lower}" fill="{BEAK}"/>',
         f'<path d="M408 237 C440 250 466 278 488 323" stroke="{BEAK_LINE}" stroke-width="1.4" fill="none"/>',
         f'<ellipse cx="487" cy="318" rx="1.8" ry="3" fill="{BEAK_LINE}" transform="rotate(-30 487 318)"/>']
    return s


def whiskers():
    s = []
    for ang, ln in ((-35, 26), (-15, 30), (5, 28), (25, 24), (45, 20)):
        a = math.radians(ang)
        x0, y0 = 408, 238
        s.append(f'<path d="M{x0} {y0} Q{x0 + math.cos(a)*ln*0.5:.0f} {y0 + math.sin(a)*ln*0.5 - 3:.0f} '
                 f'{x0 + math.cos(a)*ln:.0f} {y0 + math.sin(a)*ln:.0f}" stroke="{WHISKER}" '
                 f'stroke-width="1.1" stroke-opacity="0.8" fill="none"/>')
    return s


def build():
    d = path_d()
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
           '<title>Kiwi the Bird</title>',
           f'<defs><clipPath id="body"><path d="{d}"/></clipPath></defs>',
           # ground shadow
           '<ellipse cx="250" cy="470" rx="170" ry="14" fill="#000000" opacity="0.12"/>']
    svg += leg(205, 370, 198, 438, 160)          # far leg (left)
    svg += leg(282, 372, 292, 444, 20)           # near leg (right)
    svg += [f'<path d="{d}" fill="{BODY}"/>',
            '<g clip-path="url(#body)">',
            # soft stepped shading under the feathers
            *[f'<ellipse cx="240" cy="{400 - 12*i}" rx="{240 - 10*i}" ry="{70 + 12*i}" fill="{SHADOW}" opacity="0.14"/>' for i in range(4)],
            *[f'<ellipse cx="215" cy="{140 + 8*i}" rx="{170 - 15*i}" ry="{40 + 6*i}" fill="{HIGHLIGHT}" opacity="0.16"/>' for i in range(4)],
            '<g fill="none" stroke-linecap="round">']
    svg += feathers()
    svg += ['</g></g>', '<g fill="none" stroke-linecap="round">']
    svg += fringe()
    svg += ['</g>']
    svg += beak()
    svg += whiskers()
    svg += [f'<circle cx="396" cy="208" r="5.5" fill="{EYE}"/>',
            '<circle cx="397.8" cy="206.2" r="1.6" fill="#FFFFFF" opacity="0.85"/>',
            '</svg>']
    return "\n".join(svg)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "src/kiwi-mascot.svg"
    open(out, "w").write(build() + "\n")

"""Black removes copper. Run through make_pcb.py --laser after the base checks."""
from itertools import combinations
from pathlib import Path

import contourpy
import cv2
import numpy as np
from PIL import Image

PPM = 100  # pixels per mm
PILOT = 0.40  # diameter of the drill-centre mark in copper, not the final drill
OUT = Path(__file__).with_name('laser')


def pad_diameter(label):
    if not label:  # module sockets on 2.54 mm pitch
        return 2.0
    return 2.8 if label in ('BAT+', 'BAT-') else 2.6


def check_clearances(shapes, width, height, segdist):
    # Each shape is a round-ended segment, or a pad with identical endpoints.
    smallest = {'socket/track': float('inf'), 'other pad': float('inf')}
    for net, a, b, r, _ in shapes:
        for x, y in (a, b):
            if min(x, width-x, y, height-y) - r < 0.5 - 1e-6:
                raise ValueError(f'{net} too close to board edge')
    for (n, a, b, r, label), (m, c, d, s, other) in combinations(shapes, 2):
        if n == m:
            continue
        gap = segdist(a, b, c, d) - r - s
        group = 'other pad' if label or other else 'socket/track'
        smallest[group] = min(smallest[group], gap)
        if gap < (1.0 if label or other else 0.54) - 1e-6:
            raise ValueError(f'{n} to {m} at {a}, {c}: {gap:.3f} mm clearance')
    print('Laser clearances (mm):', {k: round(v, 3) for k, v in smallest.items()})


def distance_field(shapes, holes, width, height):
    # Pixel centres, origin at the upper left as viewed from the copper side.
    xs = (np.arange(round(width * PPM)) + 0.5) / PPM
    ys = (np.arange(round(height * PPM)) + 0.5) / PPM
    field = np.ones((len(ys), len(xs)), dtype=np.float32)

    def window(a, b, radius):
        lo = np.minimum(a, b) - radius - 0.05
        hi = np.maximum(a, b) + radius + 0.05
        i = slice(*xs.searchsorted([lo[0], hi[0]]))
        j = slice(*ys.searchsorted([lo[1], hi[1]]))
        return field[j, i], xs[None, i] - a[0], ys[j, None] - a[1]

    for _, a, b, r, _ in shapes:
        tile, x, y = window(a, b, r)
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = 0 if a == b else np.clip((x*dx + y*dy) / (dx*dx + dy*dy), 0, 1)
        np.minimum(tile, np.hypot(x - t*dx, y - t*dy) - r, out=tile)
    for _, p, _ in holes:
        tile, x, y = window(p, p, PILOT/2)
        np.maximum(tile, PILOT/2 - np.hypot(x, y), out=tile)
    return xs, ys, field


def check_drilled(copper, holes):
    # Test the remaining copper after drilling, including every unused socket.
    drilled = copper.copy()
    for _, (x, y), drill in holes:
        cv2.circle(drilled, (round(x*PPM), round(y*PPM)), round(drill*PPM/2), 0, -1)
    count, labels = cv2.connectedComponents(drilled)
    nets = {}
    for net, (x, y), drill in holes:
        r = drill/2 + 0.2
        ids = {labels[int((y+dy)*PPM), int((x+dx)*PPM)]
               for dx, dy in [(r, 0), (-r, 0), (0, r), (0, -r)]}
        if 0 in ids or len(ids) != 1 or ids != nets.setdefault(net, ids):
            raise ValueError(f'Broken pad or open circuit at {net}, {(x, y)}')
    if len(set().union(*nets.values())) != len(nets) or count-1 != len(nets):
        raise ValueError('Shorted nets or stray copper')
    print(f'{len(holes)} drilled pads, {len(nets)} separate copper nets verified')


def write_svg(path, width, height, xs, ys, field):
    # One filled compound path. Alternate black background, copper and pilots.
    paths = [f'M0 0H{width:g}V{height:g}H0Z']
    contours = contourpy.contour_generator(xs[::2], ys[::2], field[::2, ::2])
    for ring in contours.lines(0):
        if not np.allclose(ring[0], ring[-1]):
            raise ValueError('Open outline in laser mask')
        pts = cv2.approxPolyDP(ring.astype(np.float32), 0.003, True)[:, 0]
        paths.append('M' + ' '.join(f'{x:.4f},{y:.4f}' for x, y in pts) + 'Z')
    path.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}mm" height="{height:g}mm" '
        f'viewBox="0 0 {width:g} {height:g}">\n'
        '<path fill="black" fill-rule="evenodd" stroke="none" d="\n'
        + '\n'.join(paths) + '"/>\n</svg>\n', encoding='ascii')


def export(tracks, pads, bounds, segdist):
    x0, x1, y0, y1 = bounds
    width, height = x1 - x0, y1 - y0

    def copper(x, y):
        return x1 - x, y1 - y

    shapes = [(n, copper(*a), copper(*b), w/2, '') for n, pts, w in tracks
              for a, b in zip(pts, pts[1:])]
    holes = []
    for net, x, y, _, drill, label in pads:
        p = copper(x, y)
        shapes.append((net, p, p, pad_diameter(label)/2, label))
        holes.append((net, p, drill))
    check_clearances(shapes, width, height, segdist)
    xs, ys, field = distance_field(shapes, holes, width, height)
    keep = (field <= 0).astype(np.uint8)
    check_drilled(keep, holes)
    mask = Image.fromarray(keep * 255).convert('1')
    dpi = (PPM * 25.4,) * 2
    OUT.mkdir(exist_ok=True)
    mask.save(OUT / 'copper-side-36x50mm.png', dpi=dpi)
    mask.crop((0, 0, 14*PPM, 12*PPM)).save(OUT / 'scrap-test-14x12mm.png', dpi=dpi)
    write_svg(OUT / 'copper-side-36x50mm.svg', width, height, xs, ys, field)

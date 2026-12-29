"""Single-layer (bottom copper) control board for the submarine: layout, rule check, files.
Coordinates are hull mm (x = starboard, y = toward the bow), seen from the top."""
import json, math, os, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

HERE = os.path.dirname(os.path.abspath(__file__))
X0, X1, Y0, Y1 = -18.0, 18.0, -67.6, -17.6          # 36 x 50 mm
W, THICK, GAP = 1.2, 1.6, 1.0                        # signal width, power width, smallest allowed gap
row = lambda n: -21.5 - (n - 1) * 2.54
XL, XR = -8.89, 6.35                                 # socket columns: the TB6612 pin rows must be 15.24 mm apart

tracks, pads = [], []                                # (net, [(x,y)..], width) / (net, x, y, dia, hole, label)


def t(net, *pts, w=W):
    tracks.append((net, pts, max(w, 1.2)))


def p(net, x, y, label='', d=2.2, hole=1.0):
    pads.append((net, x, y, d, hole, label))


# XIAO socket (rows 1-7) and TB6612 socket (rows 9-16). Header pads 1.54 mm: 1 mm between neighbouring pins.
# The TB6612 is turned round (VM at the stern end, on the port side) so its motor pins face the empty port side.
# Every other pad is 2.2-2.4 mm with at least 1.5 mm of bare board around it (heat-safe for laser work).
HD = 1.54
XIAO_L = ['IN1', 'IN2', 'SERVO', 'VBAT', 'nc4', 'nc5', 'nc6']             # D0..D6 (D6 prints boot messages: left free)
XIAO_R = ['V5X', 'GND', '3V3', 'AIN2', 'AIN1', 'BIN1', 'BIN2']             # 5V GND 3V3 D10 D9 D8 D7
TB_L = ['GNDM', 'BO1', 'BO2', 'AO2', 'AO1', 'ncG2', '3V3', 'BAT']          # GND BO1 BO2 AO2 AO1 GND VCC VM
TB_R = ['ncG', '3V3', 'BIN2', 'BIN1', '3V3', 'AIN1', 'AIN2', '3V3']        # GND PWMB BIN2 BIN1 STBY AIN1 AIN2 PWMA
for i in range(7):
    p(XIAO_L[i], XL, row(i + 1), d=HD)
    p(XIAO_R[i], XR, row(i + 1), d=HD)
for i in range(8):
    p(TB_L[i], XL, row(i + 9), d=HD)
    p(TB_R[i], XR, row(i + 9), d=HD)

# middle, under the modules: 3.3 V to TB VCC (left), and the four ballast signals D10..D7 nested inside it
t('3V3', (XR, row(3)), (4.6, -26.9), (-6.52, -26.9), (-6.52, row(15)), (XL, row(15)))
for net, a, b, x in (('AIN2', 4, 15, -3.9), ('AIN1', 5, 14, -1.27), ('BIN1', 6, 12, 1.36), ('BIN2', 7, 11, 3.98)):
    t(net, (XR, row(a)), (x, row(a)), (x, row(b)), (XR, row(b)))
# propeller driver wires on D0 / D1, above the 3.3 V track
p('IN1', -5.0, -20.6, 'IN1'); t('IN1', (XL, row(1)), (-5.0, -20.6))
p('IN2', 0.0, -22.6, 'IN2'); t('IN2', (XL, row(2)), (-1.6, row(2)), (0.0, -22.6))

# 3.3 V spine on the starboard side of the sockets: PWMB, STBY, PWMA
t('3V3', (XR, row(3)), (8.72, row(3)), (8.72, row(16)), (XR, row(16)))
t('3V3', (8.72, row(10)), (XR, row(10)))
t('3V3', (8.72, row(13)), (XR, row(13)))

# starboard strip, two pad columns A (x 12.0) and B (x 15.7), 3.7 mm apart
A, B = 12.1, 15.8
p('V5X', A, -19.6, 'D1 stripe'); t('V5X', (XR, row(1)), (A, -19.6))
p('V5', B, -19.6, 'D1')
p('V5', B, -23.3, '5V', hole=1.1)
p('V5', B, -26.2, 'SRV+')
p('V5', B, -30.1, 'C1 +')
t('V5', (B, -19.6), (B, -30.1))
t('GND', (XR, row(2)), (10.4, row(2)), (A, -23.3))
p('GND', A, -23.3, 'GND', hole=1.1)
p('GND', A, -26.2, 'SRV-')
p('GND', A, -30.1, 'C1 -')
p('GND', A, -34.9, 'R1')
t('GND', (A, -23.3), (A, -34.9))
# power switch: Q1 IRF9540N standing, legs spread to 3.7 mm. R1 100k gate to ground, reed gate to battery +
p('GATE', B, -34.9, 'R1')
p('GATE', A, -38.6, 'G', hole=1.1)
p('GATE', B, -38.6, 'REED')
t('GATE', (B, -34.9), (B, -38.6), (A, -38.6))
p('VSW', A, -42.3, 'D', hole=1.1)
p('VSW', B, -42.3, 'VIN+', hole=1.1)
p('VSW', B, -46.0, 'R2')
t('VSW', (A, -42.3), (B, -42.3), (B, -46.0))
p('BAT', A, -46.0, 'S', hole=1.1)
p('BAT', A, -51.0, 'BAT+', d=2.4, hole=1.4)
p('BAT', A, -55.0, 'REED')
t('BAT', (A, -46.0), (A, -62.3), (-7.6, -62.3), w=1.6)                      # to TB VM along the stern edge
t('BAT', (-7.6, -62.3), (XL, -61.0), (XL, row(16)))
# battery sensor on D3: R2 220k from switched +, R3 100k to ground (port side, by BAT-)
p('VBAT', B, -49.7, 'R2'); t('VBAT', (B, -49.7), (B, -65.0), (-16.9, -65.0), (-16.9, row(4)), (XL, row(4)))
p('VBAT', -13.0, -31.4, 'R3'); t('VBAT', (-16.9, -31.4), (-13.0, -31.4))
p('GNDM', -13.0, -35.1, 'R3')
# servo signal on D2
p('SERVO', -13.0, -24.5, 'SRV sig'); t('SERVO', (XL, row(3)), (-10.6, row(3)), (-13.0, -24.5))
# ballast motor wires and battery - on the port side, fanned out from the socket
p('GNDM', -13.0, -38.55, 'BAT-', d=2.4, hole=1.4)
t('GNDM', (XL, row(9)), (-10.0, -40.0), (-13.0, -38.55), (-13.0, -35.1))
# the four motor pads sit centred on their four pins; the outer two tracks pass between
# the next socket pin and the next pad
p('BO1', -13.0, -42.4, 'BO1'); t('BO1', (XL, row(10)), (-10.665, -43.76), (-13.0, -42.4))
p('BO2', -13.0, -46.32, 'BO2'); t('BO2', (XL, row(11)), (-13.0, -46.32))
p('AO2', -13.0, -50.02, 'AO2'); t('AO2', (XL, row(12)), (-13.0, -50.02))
p('AO1', -13.0, -53.94, 'AO1'); t('AO1', (XL, row(13)), (-10.665, -52.58), (-13.0, -53.94))

# part bodies seen from the top: (name, kind, x0, y0, x1, y1 or radius, z bottom, z top) above the board
BODIES = [('D1', 'c', A, -19.6, 1.4, 0, 8.5), ('C1', 'c', 13.85, -30.1, 3.2, 0, 11.5),
          ('R1', 'c', A, -34.9, 1.2, 0, 9), ('R2', 'c', B, -49.7, 1.2, 0, 9), ('R3', 'c', -13.0, -35.1, 1.2, 0, 9),
          ('Q1', 'r', 9.8, -47.4, 14.4, -37.2, 5, 20)]


# ------------------------------------------------------------------ rule check
PAD_GAP = 1.5                                        # bare board around every pad that is not a socket pin


def segs():
    for net, pts, w in tracks:
        for a, b in zip(pts, pts[1:]):
            yield net, a, b, w / 2, False
    for net, x, y, d, h, l in pads:
        yield net, (x, y), (x, y), d / 2, d > HD + 1e-6


def segdist(a, b, c, d):
    def pt(q, a, b):
        ax, ay = a; bx, by = b
        L = (bx - ax) ** 2 + (by - ay) ** 2
        u = 0 if L == 0 else max(0, min(1, ((q[0] - ax) * (bx - ax) + (q[1] - ay) * (by - ay)) / L))
        return math.hypot(q[0] - ax - u * (bx - ax), q[1] - ay - u * (by - ay))

    def cr(o, p_, q):
        return (p_[0] - o[0]) * (q[1] - o[1]) - (p_[1] - o[1]) * (q[0] - o[0])
    if cr(a, b, c) * cr(a, b, d) < 0 and cr(c, d, a) * cr(c, d, b) < 0:
        return 0.0
    return min(pt(a, c, d), pt(b, c, d), pt(c, a, b), pt(d, a, b))


S = list(segs())
bad, worst, worst_pad = [], 99, 99
parent = list(range(len(S)))


def find(i):
    while parent[i] != i:
        i = parent[i]
    return i


for i in range(len(S)):
    for j in range(i + 1, len(S)):
        n1, a, b, r1, k1 = S[i]; n2, c, d, r2, k2 = S[j]
        g = segdist(a, b, c, d) - r1 - r2
        if n1 == n2:
            if g <= 0:
                parent[find(i)] = find(j)
        else:
            need = PAD_GAP if (k1 or k2) else GAP
            worst = min(worst, g)
            if k1 or k2:
                worst_pad = min(worst_pad, g)
            if g < need - 1e-6:
                bad.append((round(g, 2), n1, n2, a, c))
nets = {}
for i, s in enumerate(S):
    nets.setdefault(s[0], set()).add(find(i))
for n, r in nets.items():
    if len(r) > 1 and not n.startswith('nc'):
        bad.append(('NOT CONNECTED', n, len(r)))
for n, a, b, r, k in S:
    for x, y in (a, b):
        if not (X0 + 0.5 <= x - r and x + r <= X1 - 0.5 and Y0 + 0.5 <= y - r and y + r <= Y1 - 0.5):
            bad.append(('too close to edge', n, x, y))
ring = min((d - h) / 2 for _, _, _, d, h, _ in pads)
ring2 = min((d - h) / 2 for _, _, _, d, h, _ in pads if d > HD + 1e-6)
print('%d pads, %d tracks, smallest gap %.2f mm (socket pins), around other pads %.2f mm, ring %.2f mm (socket) / %.2f mm (others)'
      % (len(pads), len(tracks), worst, worst_pad, ring, ring2))
for x in bad:
    print('  PROBLEM', x)
if bad:
    raise SystemExit(1)

# ------------------------------------------------------------------ part bodies
def bdist(A, B):            # gap between two body footprints (circle 'c' or rectangle 'r')
    def box(q):
        return (q[2] - q[4], q[3] - q[4], q[2] + q[4], q[3] + q[4]) if q[1] == 'c' else (q[2], q[3], q[4], q[5])
    if A[1] == 'c' and B[1] == 'c':
        return math.hypot(A[2] - B[2], A[3] - B[3]) - A[4] - B[4]
    if A[1] == 'c':
        A, B = B, A
    x0, y0, x1, y1 = box(A)
    if B[1] == 'c':
        return math.hypot(max(x0 - B[2], 0, B[2] - x1), max(y0 - B[3], 0, B[3] - y1)) - B[4]
    u0, v0, u1, v1 = box(B)
    return math.hypot(max(x0 - u1, 0, u0 - x1), max(y0 - v1, 0, v0 - y1))


def zr(q):
    return q[-2:]


def near(q, x, y):          # distance from a point to the footprint
    return bdist(q, ('p', 'c', x, y, 0, 0, 0))


MODULES = [('XIAO', 'r', -10.17, -39.6, 7.63, -18.6, 11.0, 99), ('TB6612', 'r', -11.4, -60.85, 8.9, -40.55, 11.0, 99)]
SOCKETS = [('socket', 'r', x - 1.25, row(a) - 1.27, x + 1.25, row(b) + 1.27, 0, 8.5) for x in (XL, XR) for a, b in ((7, 1), (16, 9))]
WIRE = ('5V', 'GND', 'SRV+', 'SRV-', 'SRV sig', 'VIN+', 'BAT+', 'BAT-', 'REED', 'IN1', 'IN2', 'AO1', 'AO2', 'BO1', 'BO2')
for i, A in enumerate(BODIES):
    for B in BODIES[i + 1:] + MODULES + SOCKETS:
        if zr(A)[0] < zr(B)[1] and zr(B)[0] < zr(A)[1] and bdist(A, B) < 0.3:
            bad.append(('parts touch', A[0], B[0], round(bdist(A, B), 2)))
    xs = (A[2] - A[4], A[2] + A[4]) if A[1] == 'c' else (A[2], A[4])
    far = max(abs(v) for v in xs)
    if far > 18.3:
        bad.append(('part past the ledge', A[0], far))
    if far ** 2 + (A[-1] - 6.55) ** 2 > 21.0 ** 2:        # board top is 6.55 below the tube axis; keep 1 mm off the 22 mm bore
        bad.append(('part hits the tube', A[0]))
    for net, x, y, d, h, l in pads:
        if l in WIRE and near(A, x, y) < 0.5:
            bad.append(('wire hole under a part', A[0], l))
print('%d part bodies checked' % len(BODIES))
if bad:
    for x in bad:
        print('  PROBLEM', x)
    raise SystemExit(1)


if __name__ == '__main__' and '--laser' in sys.argv:
    # Keep the conventional Gerber, drill and assembly outputs untouched.
    import laser
    laser.export(tracks, pads, (X0, X1, Y0, Y1), segdist)
    raise SystemExit(0)


# ------------------------------------------------------------------ Gerber + drill
def fmt(v):
    return '%d' % round(v * 1e6)


def gerber(path, body):
    open(os.path.join(HERE, path), 'w').write('%FSLAX46Y46*%\n%MOMM*%\n%LPD*%\nG01*\n' + body + 'M02*\n')


ap, out = {}, []
def tool(d):
    return ap.setdefault(round(d, 3), 10 + len(ap))


for net, pts, w in tracks:
    out.append('D%d*' % tool(w))
    for k, (x, y) in enumerate(pts):
        out.append('X%sY%sD0%d*' % (fmt(x - X0), fmt(y - Y0), 2 if k == 0 else 1))
for net, x, y, d, h, l in pads:
    out.append('D%d*' % tool(d)); out.append('X%sY%sD03*' % (fmt(x - X0), fmt(y - Y0)))
gerber('submarine-board-B_Cu.gbl', ''.join('%%ADD%dC,%.3f*%%\n' % (n, d) for d, n in ap.items()) + '\n'.join(out) + '\n')
L, H = X1 - X0, Y1 - Y0
edge = [(0, 0), (L, 0), (L, H), (0, H), (0, 0)]
gerber('submarine-board-Edge_Cuts.gm1', '%ADD10C,0.100*%\nD10*\n' + ''.join('X%sY%sD0%d*\n' % (fmt(x), fmt(y), 2 if k == 0 else 1) for k, (x, y) in enumerate(edge)))
holes = sorted({h for *_, h, _ in pads})
drl = 'M48\nMETRIC,TZ\n' + ''.join('T%dC%.2f\n' % (i + 1, h) for i, h in enumerate(holes)) + '%\nG90\nG05\n'
for i, h in enumerate(holes):
    drl += 'T%d\n' % (i + 1) + ''.join('X%.3fY%.3f\n' % (x - X0, y - Y0) for _, x, y, _, hh, _ in pads if hh == h)
open(os.path.join(HERE, 'submarine-board.drl'), 'w').write(drl + 'M30\n')


# ------------------------------------------------------------------ pictures, PDF, DXF
def draw(ax, mirror=False, color='black', holes_on=True):
    m = -1 if mirror else 1
    for net, pts, w in tracks:
        for a, b in zip(pts, pts[1:]):
            ax.plot([m * a[0], m * b[0]], [a[1], b[1]], color=color, lw=w / 25.4 * 72, solid_capstyle='round', zorder=1)
    for net, x, y, d, h, l in pads:
        ax.add_patch(plt.Circle((m * x, y), d / 2, color=color, zorder=2))
        if holes_on:
            ax.add_patch(plt.Circle((m * x, y), 0.3, color='white', zorder=3))
    ax.plot([X0, X1, X1, X0, X0], [Y0, Y0, Y1, Y1, Y0], color=color, lw=0.5)


with PdfPages(os.path.join(HERE, 'submarine-board-1to1.pdf')) as pdf:
    for title, mir in (('TONER TRANSFER: print at 100 %, lay the toner side on the copper', False),
                       ('COPPER SIDE VIEW: for laser or CNC working on the copper side', True)):
        fig = plt.figure(figsize=(8.27, 11.69))
        w_, h_ = 40 / 25.4, 54 / 25.4
        ax = fig.add_axes([0.3, 0.45, w_ / 8.27, h_ / 11.69]); ax.set_xlim(-20, 20); ax.set_ylim(-70.5, -16.5); ax.axis('off')
        draw(ax, mir)
        fig.text(0.08, 0.93, 'Submarine board, %g x %g mm' % (L, H), fontsize=16, weight='bold')
        fig.text(0.08, 0.90, title, fontsize=11)
        fig.text(0.08, 0.87, 'Check with a ruler after printing: the outline must be exactly %g x %g mm.' % (L, H), fontsize=11)
        pdf.savefig(fig); plt.close(fig)

# outlines of the copper for a laser / CNC (DXF, mirrored to the copper side), from a fine distance field
st = 0.05
gx = np.arange(X0 - 1, X1 + 1, st); gy = np.arange(Y0 - 1, Y1 + 1, st)
GX, GY = np.meshgrid(gx, gy); D = np.full(GX.shape, 9.0)
for net, a, b, r, *_ in S:
    ax_, ay_ = a; dx, dy = b[0] - a[0], b[1] - a[1]; LL = dx * dx + dy * dy
    u = 0 if LL == 0 else np.clip(((GX - ax_) * dx + (GY - ay_) * dy) / LL, 0, 1)
    D = np.minimum(D, np.hypot(GX - ax_ - u * dx, GY - ay_ - u * dy) - r)
cs = plt.contour(gx, gy, D, [0])
dx = ['0', 'SECTION', '2', 'ENTITIES']


def poly(pts, layer):
    dx.extend(['0', 'POLYLINE', '8', layer, '66', '1', '70', '1'])
    for x, y in pts:
        dx.extend(['0', 'VERTEX', '8', layer, '10', '%.3f' % (X1 - x), '20', '%.3f' % (y - Y0)])
    dx.extend(['0', 'SEQEND'])


n_out = 0
for s in cs.allsegs[0]:
    poly(s[::2], 'COPPER_OUTLINE'); n_out += 1
poly([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], 'BOARD_EDGE')
for _, x, y, _, h, _ in pads:
    dx.extend(['0', 'CIRCLE', '8', 'HOLES', '10', '%.3f' % (X1 - x), '20', '%.3f' % (y - Y0), '40', '%.3f' % (h / 2)])
open(os.path.join(HERE, 'submarine-board-copper-side.dxf'), 'w').write('\n'.join(dx + ['0', 'ENDSEC', '0', 'EOF']) + '\n')
plt.close('all')

# placement picture (top view)
fig, ax = plt.subplots(figsize=(11, 14)); ax.set_aspect('equal'); ax.axis('off')
ax.set_xlim(-25, 27); ax.set_ylim(-71, -14)
ax.add_patch(plt.Rectangle((X0, Y0), L, H, color='#e9d8a6'))
k = (14 * 0.77 * 72) / 57 * 1.0
for net, pts, w in tracks:
    for a, b in zip(pts, pts[1:]):
        ax.plot([a[0], b[0]], [a[1], b[1]], color='#d08a5a', lw=w * k, solid_capstyle='round', alpha=.6, zorder=1)
for net, x, y, d, h, l in pads:
    ax.add_patch(plt.Circle((x, y), d / 2, color='#b5651d', zorder=2)); ax.add_patch(plt.Circle((x, y), h / 2, color='white', zorder=3))


def part(x0, x1, y0, y1, name, c, ty=None):
    ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=c, lw=2.5, zorder=4))
    ax.text((x0 + x1) / 2, (y0 + y1) / 2 if ty is None else ty, name, ha='center', va='center', color=c, fontsize=14, weight='bold', zorder=5)


part(-10.2, 7.6, -39.6, -18.6, '\n\nXIAO\n(socket)', 'darkgreen')
part(-11.4, 8.9, -60.85, -40.55, 'TB6612\n(socket)', 'darkred')
part(9.8, 14.4, -47.4, -37.2, 'Q1', 'black', ty=-40.45)
ax.add_patch(plt.Circle((13.85, -30.1), 3.15, fill=False, ec='navy', lw=2)); ax.text(13.85, -30.1, 'C1', color='navy', fontsize=12, ha='center', zorder=5)
for a, b, n in (((12.1, -19.6), (15.8, -19.6), 'D1'), ((15.8, -46.0), (15.8, -49.7), 'R2'), ((-13.0, -31.4), (-13.0, -35.1), 'R3'), ((12.1, -34.9), (15.8, -34.9), 'R1')):
    ax.plot([a[0], b[0]], [a[1], b[1]], color='black', lw=4, zorder=4)
for n, x, y in (('D1', 13.95, -18.4), ('R3', -15.2, -33.25), ('R2', 17.1, -47.85), ('R1', 13.95, -36.1)):
    ax.text(x, y, n, fontsize=11, weight='bold', ha='center', va='center', zorder=6)
LY, last = {}, 99
for net, x, y, d, h, l in sorted(pads, key=lambda q: -q[2]):
    if l and x > 10 and l not in ('R1', 'R2', 'R3', 'D1', 'C1 +', 'C1 -', 'D1 stripe', 'G', 'D', 'S'):
        LY[l, x, y] = last = min(y, last - 1.7)
for net, x, y, d, h, l in pads:
    if l and l not in ('R1', 'R2', 'R3', 'D1', 'C1 +', 'C1 -', 'D1 stripe'):
        r = (x > 0 or l in ('IN1', 'IN2')) and l != 'D'   # IN1/IN2 sit under the XIAO: label to the right
        out = x > 10 and l not in ('G', 'D', 'S')         # right strip: labels outside the board edge
        lx = 19.0 if out else x + (1.4 if r else -1.4)
        if out:
            ax.plot([x, 18.8], [y, LY[l, x, y]], color='grey', lw=0.6, zorder=5)
        ax.text(lx, LY[l, x, y] if out else y, l, fontsize=9.5, ha='left' if r else 'right', va='center', zorder=6, color='blue', weight='bold')
names = ['D0', 'D1', 'D2', 'D3', 'D4', 'D5', 'D6'], ['5V', 'GND', '3V3', 'D10', 'D9', 'D8', 'D7']
tn = ['GND', 'BO1', 'BO2', 'AO2', 'AO1', 'GND', 'VCC', 'VM'], ['GND', 'PWMB', 'BIN2', 'BIN1', 'STBY', 'AIN1', 'AIN2', 'PWMA']
for i in range(7):
    ax.text(XL + 1.2, row(i + 1), names[0][i], fontsize=9, va='center', zorder=6); ax.text(XR - 1.2, row(i + 1), names[1][i], fontsize=9, va='center', ha='right', zorder=6)
for i in range(8):
    ax.text(XL + 1.2, row(i + 9), tn[0][i], fontsize=9, va='center', zorder=6); ax.text(XR - 1.2, row(i + 9), tn[1][i], fontsize=9, va='center', ha='right', zorder=6)
ax.text(0, -16, 'TOP VIEW: parts go on this side, copper is underneath.  Nose of the sub ↑', ha='center', fontsize=13, weight='bold')
ax.text(0, -70, 'R1 100k   R2 220k   R3 100k   C1 220 µF (long leg +)   D1 1N5819   Q1 IRF9540N', ha='center', fontsize=12)
fig.savefig(os.path.join(HERE, 'board-parts.png'), dpi=110, bbox_inches='tight')
json.dump([dict(net=n, x=x, y=y, label=l) for n, x, y, d, h, l in pads], open(os.path.join(HERE, 'pads.json'), 'w'))
print('files written,', n_out, 'copper outlines')

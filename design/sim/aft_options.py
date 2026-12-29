"""Lead capacity of possible aft trays and the trim they give (15 % infill, sealed outside parts)."""
import sys, io, contextlib, numpy as np
sys.argv = ['mass_balance.py', '0.15']
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('mass_balance.py').read())

def cap(y0, y1, ztop, zbot=-17.5, half=14.4, r=19.7):
    z = np.linspace(zbot, ztop, 2001)
    w = 2 * np.minimum(half, np.sqrt(np.clip(r * r - z * z, 0, None)))
    return 11.34 * np.trapz(w, z) * abs(y1 - y0) / 1000.0, (y0 + y1) / 2

SH = -30.0
F13 = cap(-226.9 + SH, -254.0 + SH, -13.0)
F11 = cap(-226.9 + SH, -254.0 + SH, -11.0, r=21.7)
G = cap(-288.0 + SH, -305.0 + SH, -13.0)
print('tray F (in the sled already, hull y %.1f): %.1f g to the floor top, %.1f g stacked to z -11' % (F13[1], F13[0], F11[0]))
print('new tray G under the servo (hull y %.1f): %.1f g' % (G[1], G[0]))
L = res['sealed']['lead_needed']; yt = res['sealed']['lead_centre_y']
base = [(r['cap'], r['c'][1]) for r in lead]
for name, extra in (('F to floor top', [F13]), ('F stacked to z -11', [F11]), ('F + G', [F13, G]), ('F stacked + G', [F11, G])):
    trays = sorted(base + list(extra), key=lambda t: t[1])
    left, mom, used = L, 0, []
    for c, y in trays:
        put = min(left, c); mom += put * y; left -= put; used.append((round(y, 1), round(put, 1)))
    yl = mom / L
    p, b = pitch_for(yl)
    print('%-20s lead centre %.1f (need %.1f): pitch %+.1f deg at 5 mL | fill %s' % (name, yl, yt, p, [u for u in used if u[1] > 0]))

"""Needed lead centre vs reachable, for battery and flooding variations; with tray F, and with F + pad G."""
import sys, io, contextlib, numpy as np
sys.argv = ['mass_balance.py', '0.15']
with contextlib.redirect_stdout(io.StringIO()):
    exec(open('mass_balance.py', encoding='utf-8').read())
G = dict(cap=16.5, y=-324.0, z=-10.9)
mw, cw = water(5.0)
for extra in ([], [G]):
    trays = sorted([(r['cap'], r['c'][1]) for r in lead] + [(e['cap'], e['y']) for e in extra], key=lambda t: t[1])
    print('with pad G' if extra else 'trays A-F only')
    for case in ('sealed', 'flooded'):
        for dmb in (-15, 0, 15):
            m_b = m0 + dmb; mc_b = mc0 + dmb * np.array([0, -124.8, -3.8])
            Vd = res[case]['Vd']; L = RHO_W * Vd - m_b - mw
            cb = res[case]['cb']
            yt = (cb[1] * (m_b + L + mw) - mc_b[1] - mw * cw[1]) / L
            left, mom = L, 0
            for c, y in trays:
                put = min(left, c); mom += put * y; left -= put
            print('  %-7s battery %+3d g: lead %5.1f g, needed centre %6.1f, aft-most %6.1f -> margin %+5.1f mm' % (case, dmb, L, yt, mom / L, yt - mom / L))

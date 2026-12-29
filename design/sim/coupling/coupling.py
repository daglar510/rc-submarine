"""Magnetic coupling through the rear cap: slip torque vs gap, and what the propeller and rudder ask of it.

Magnets: 5 x 3 mm N35 discs, axially magnetised. Model: surface-charge (Coulombian) model, exact for
ideal magnets (mu_r = 1; NdFeB is 1.05). Each pole face is split into polar cells; the force between two
cells is mu0 * (M dA1)(M dA2) / (4 pi r^2). Torque on the outer disc about its own axis.

Geometry from build_cartridge_sub.py (aft frame, y negative going aft):
  propeller: 4 magnets at r 4.57 (45 + 90k deg), inner faces y -380.9..-383.9, outer -386.6..-389.6,
             poles alternate (guide step 2: up, down, up, down)  -> 2 pole pairs
  rudder:    inner 2 at r 3.6, outer 2 at r 4.375 (gear version, DRIVE_MAG), one up one down -> 1 pole pair
  nominal magnet-to-magnet gap 2.7 mm (1.5 mm cap floor + 0.5 + 0.6 clearances and 0.1 recess).
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
MU0 = 4e-7 * np.pi
BR = 1.18                     # T, N35 nominal (1.17-1.21)
M = BR / MU0
D, H = 5.0e-3, 3.0e-3
GAP0 = 2.7e-3


def face_cells(nr, nt):
    """Polar cells of one 5 mm face: centres (x, y) and areas, equal-area rings."""
    R = D / 2
    edges = R * np.sqrt(np.linspace(0, 1, nr + 1))
    xs, ys, ar = [], [], []
    for i in range(nr):
        rc = 0.5 * (edges[i] + edges[i + 1])
        n = max(4, int(round(nt * (i + 1) / nr)))
        th = (np.arange(n) + 0.5) * 2 * np.pi / n
        xs.append(rc * np.cos(th)); ys.append(rc * np.sin(th))
        ar.append(np.full(n, np.pi * (edges[i + 1] ** 2 - edges[i] ** 2) / n))
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(ar)


def charges(centres, pol, z_near, z_far, cells):
    """All pole-face charges of a set of magnets. centres (k,2); pol +1/-1 = which pole faces the gap.
    Returns positions (n,3) and charge (n,) in A*m."""
    cx, cy_, ca = cells
    P, Q = [], []
    for (x0, y0), s in zip(centres, pol):
        for z, sign in ((z_near, s), (z_far, -s)):
            P.append(np.c_[x0 + cx, y0 + cy_, np.full_like(cx, z)])
            Q.append(sign * M * ca)
    return np.vstack(P), np.concatenate(Q)


def ring(rad, n, phase_deg):
    a = np.radians(phase_deg + 360.0 / n * np.arange(n))
    return np.c_[rad * np.cos(a), rad * np.sin(a)]


def torque_curve(r_in, r_out, n, pol, gap, angles, cells, phase=45.0):
    """Torque (N m) on the outer disc and axial pull (N) vs the outer disc's rotation (deg) from aligned."""
    Pi, Qi = charges(ring(r_in, n, phase), pol, 0.0, H, cells)          # inner magnets: near face z=0, far z=H
    T, F = [], []
    for a in angles:
        Po, Qo = charges(ring(r_out, n, phase + a), [-p for p in pol], -gap, -gap - H, cells)   # facing pole opposite -> attract
        d = Po[:, None, :] - Pi[None, :, :]
        r3 = np.linalg.norm(d, axis=2) ** 3
        f = (MU0 / (4 * np.pi)) * (Qo[:, None] * Qi[None, :] / r3)[:, :, None] * d    # force on outer charges
        fo = f.sum(axis=1)
        T.append(np.sum(Po[:, 0] * fo[:, 1] - Po[:, 1] * fo[:, 0]))
        F.append(fo[:, 2].sum())                                                # + = pulled toward the inner disc
    return np.array(T), np.array(F)


PROP = dict(r_in=4.57e-3, r_out=4.57e-3, n=4, pol=[1, -1, 1, -1])
RUDD = dict(r_in=3.6e-3, r_out=4.375e-3, n=2, pol=[1, -1])


def peak(cfg, gap, cells, p):
    """Slip torque: max over one half pole pitch, plus the pull when aligned."""
    a = np.linspace(0, 180.0 / p, 37)
    T, F = torque_curve(cfg['r_in'], cfg['r_out'], cfg['n'], cfg['pol'], gap, a, cells)
    return np.abs(T).max(), a[np.argmax(np.abs(T))], F[0], a, T


# ---------------------------------------------------------------- propeller demand (blade element + momentum)
RHO, NU = 998.0, 1.0e-6
B, C, BETA = 4, 9e-3, np.radians(25.0)
R0, R1 = 3.5e-3, 17e-3


def polar(al, stalled):
    """Thick flat plate (t/c 0.2) at Re ~ 3e4..6e4. 'attached': lift slope 0.8*2pi up to CL 0.9 then held;
    'stalled': same slope to 8 deg, then flat-plate normal force 1.6 sin(alpha)."""
    a = np.abs(al); s = np.sign(al)
    cl_lin = 0.8 * 2 * np.pi * a
    cn = 1.6 * np.sin(a)
    if stalled:
        cl = np.where(a < np.radians(8), cl_lin, cn * np.cos(a))
        cd = np.where(a < np.radians(8), 0.04 + 0.5 * a ** 2, 0.04 + cn * np.sin(a))
    else:
        cl = np.minimum(cl_lin, 0.9)
        cd = 0.04 + np.where(cl_lin > 0.9, cn * np.sin(a), 0.5 * a ** 2)
    return s * cl, cd


def prop(rpm, V, stalled, nr=40):
    """Open-propeller BEM (no swirl, no tip loss: the duct). Returns thrust N, torque N m."""
    w = rpm * 2 * np.pi / 60
    r = np.linspace(R0, R1, nr + 1); rc = 0.5 * (r[1:] + r[:-1]); dr = np.diff(r)
    lo, hi = np.zeros(nr), np.full(nr, 20.0)
    for _ in range(50):                                           # bisection on the induced axial speed, all annuli at once
        va = 0.5 * (lo + hi)
        U = V + va; phi = np.arctan2(U, w * rc); W2 = U ** 2 + (w * rc) ** 2
        cl, cd = polar(BETA - phi, stalled)
        dT_be = 0.5 * RHO * W2 * B * C * (cl * np.cos(phi) - cd * np.sin(phi))
        up = dT_be > 4 * np.pi * rc * RHO * U * va
        lo = np.where(up, va, lo); hi = np.where(up, hi, va)
    dQ = 0.5 * RHO * W2 * B * C * (cl * np.sin(phi) + cd * np.cos(phi)) * rc
    return float(np.sum(dT_be * dr)), float(np.sum(dQ * dr))


# motor: Motorobit 380, shop data 3800 rpm @ 6 V no-load, 7600 @ 12 V, 2.3 A stall @ 6 V, 0.15 A no-load
KE = 6.0 / (3800 * 2 * np.pi / 60)       # V s/rad = N m/A
RM = 6.0 / 2.3
I0 = 0.15


def motor_T(rpm, volts):
    w = rpm * 2 * np.pi / 60
    return KE * ((volts - KE * w) / RM - I0)


def drag(V):
    return 0.2889 * (V / 0.5) ** 2           # CFD, fine SST at 0.5 m/s, scaled with V^2


def operating(volts, stalled, bollard=False):
    """Motor torque = prop torque (+ pip friction 1 mN m); at cruise also thrust = drag."""
    def solve(V):
        lo, hi = 100.0, 9000.0
        for _ in range(50):
            n = 0.5 * (lo + hi)
            q = prop(n, V, stalled)[1] + 1.0e-3
            lo, hi = (n, hi) if motor_T(n, volts) > q else (lo, n)
        return n
    if bollard:
        n = solve(0.0)
        return dict(V=0.0, rpm=n, T=prop(n, 0.0, stalled)[0], Q=prop(n, 0.0, stalled)[1])
    lo, hi = 0.05, 3.0
    for _ in range(30):
        V = 0.5 * (lo + hi); n = solve(V)
        lo, hi = (V, hi) if prop(n, V, stalled)[0] > drag(V) else (lo, V)
    t, q = prop(n, V, stalled)
    return dict(V=V, rpm=n, T=t, Q=q)


# ---------------------------------------------------------------- rudder demand
def rudder_moment(V, deg):
    """Hinge moment (N m) of the 24 x 20 mm rudder, hinge at 20 % chord. Normal force from a low-aspect-ratio
    plate (Helmbold slope + cross-flow), centre of pressure moving from 25 % to 40 % chord as alpha grows."""
    c, s = 24e-3, 20e-3; AR = 2 * s / c                                   # hull acts as a mirror plane
    a = np.radians(deg)
    cla = 2 * np.pi * AR / (2 + np.sqrt(AR ** 2 + 4))
    cn = cla * np.sin(a) * np.cos(a) + 1.2 * np.sin(a) ** 2
    xcp = 0.25 + 0.15 * min(1.0, deg / 30.0)
    return 0.5 * RHO * V ** 2 * c * s * cn * (xcp - 0.20) * c


if __name__ == '__main__':
    res = {}
    coarse, fine = face_cells(8, 24), face_cells(14, 40)
    for name, cfg, p in (('prop', PROP, 2), ('rudder', RUDD, 1)):
        tc = peak(cfg, GAP0, coarse, p)[0]
        tp, ap, fp, a, T = peak(cfg, GAP0, fine, p)
        res[name] = dict(slip_mNm=tp * 1e3, coarse_mNm=tc * 1e3, slip_angle_deg=ap, pull_N=fp,
                         curve_deg=a.tolist(), curve_mNm=(T * 1e3).tolist(), pole_pairs=p)
        gaps = np.arange(2.0, 4.01, 0.25) * 1e-3
        res[name]['gap_mm'] = (gaps * 1e3).tolist()
        g = [peak(cfg, g_, coarse, p) for g_ in gaps]
        k = tp / tc                                              # coarse -> fine correction
        res[name]['gap_slip_mNm'] = [x[0] * 1e3 * k for x in g]
        res[name]['gap_pull_N'] = [x[2] for x in g]
        print('%s: slip %.2f mN m (coarse %.2f) at %.0f deg, pull %.2f N' % (name, tp * 1e3, tc * 1e3, ap, fp))
    # rudder: what if it had the same radius both sides (the inner disc's 3.6)?
    res['rudder']['same_radius_mNm'] = peak(dict(RUDD, r_out=3.6e-3), GAP0, fine, 1)[0] * 1e3
    # Br tolerance
    res['Br_band'] = [1.17, 1.21]

    ops = {}
    for volts in (6.0, 7.4, 8.4):
        for st in (False, True):
            key = '%.1fV_%s' % (volts, 'stalled' if st else 'attached')
            ops[key] = dict(cruise=operating(volts, st), bollard=operating(volts, st, bollard=True))
            o = ops[key]
            print(key, 'cruise %.2f m/s %4.0f rpm Q %.1f mN m T %.2f N | bollard %4.0f rpm Q %.1f T %.2f' % (
                o['cruise']['V'], o['cruise']['rpm'], o['cruise']['Q'] * 1e3, o['cruise']['T'],
                o['bollard']['rpm'], o['bollard']['Q'] * 1e3, o['bollard']['T']))
    res['prop_ops'] = ops
    # prop torque curves (bollard and cruise-speed inflow) and the slip rpm
    rpms = np.arange(500, 8001, 250)
    res['prop_curves'] = {}
    for st in (False, True):
        for V in (0.0, 0.5):
            q = [prop(n, V, st)[1] * 1e3 for n in rpms]
            res['prop_curves']['%s_V%.1f' % ('stalled' if st else 'attached', V)] = q
    res['rpms'] = rpms.tolist()
    slip = res['prop']['slip_mNm']
    for k_, q in list(res['prop_curves'].items()):
        q = np.array(q)
        res['prop_curves'][k_ + '_slip_rpm'] = float(np.interp(slip, q, rpms)) if q.max() > slip else None
    rud = {('%.1f' % V): [rudder_moment(V, d) * 1e3 for d in (5, 10, 15, 20, 25)] for V in (0.3, 0.5, 0.8)}
    res['rudder_hinge_mNm'] = rud
    res['rudder_pip_friction_mNm'] = res['rudder']['pull_N'] * 0.3 * (2 / 3) * 1.0e-3 * 1e3
    res['prop_pip_friction_mNm'] = res['prop']['pull_N'] * 0.3 * (2 / 3) * 1.0e-3 * 1e3
    json.dump(res, open(os.path.join(HERE, 'coupling.json'), 'w'), indent=1, default=float)
    print('rudder hinge mN m (5..25 deg):', {k: np.round(v, 3).tolist() for k, v in rud.items()})
    print('pip friction prop %.2f, rudder %.2f mN m' % (res['prop_pip_friction_mNm'], res['rudder_pip_friction_mNm']))
    print('rudder same radius', res['rudder']['same_radius_mNm'])
    for k_, v in res['prop_curves'].items():
        if k_.endswith('slip_rpm'):  # noqa
            print(k_, v)

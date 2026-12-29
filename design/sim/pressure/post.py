"""Figures and results.json for the pressure check (reads run/*.out and run/*.csv from pressure.py)."""
import json, os, re
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
from pressure import P_REF, RUN, HERE, ACR, PETG, DEPTHS, hand, rows, depth_of, RO, RI, RM, L

FIG = HERE
out = {j: open(os.path.join(RUN, j + '.out'), errors='replace').read() for j in ('tube', 'bowcap', 'rearcap_a', 'rearcap')}
h = hand()


def load(name):
    a = np.genfromtxt(os.path.join(RUN, name + '.csv'), delimiter=',')
    return a[:, ~np.all(np.isnan(a), axis=0)]


R = {}
# ---------------------------------------------------------------- tube
st = rows(out['tube'], 'STATIC')[0]
lam = [r[1] for r in rows(out['tube'], 'BUCKLE')]
R['tube'] = dict(ur_mm=st[0], hoop_bore=min(st[2], st[4]), axial=st[6], lam1=lam[0], lam3=lam[2],
                 pcr=lam[0] * P_REF, nodes=rows(out['tube'], 'MESH')[0][0])
m = load('tube_mode')                     # r, theta(deg), z, ur, ut, uz   (CSYS 1, nodal coordinates rotated)
th = np.radians(m[:, 1]); amp = m[:, 3] / np.abs(m[:, 3]).max()
fig = plt.figure(figsize=(7.4, 3.2), dpi=200)
ax = fig.add_subplot(1, 2, 1)
mid = np.abs(m[:, 2] - L / 2) < 1.1
o = np.argsort(th[mid]); t2 = np.r_[th[mid][o], th[mid][o][0]]; a2 = np.r_[amp[mid][o], amp[mid][o][0]]
ax.plot(RM * np.cos(t2), RM * np.sin(t2), color='0.6', lw=0.8, ls='--', label='undeformed')
ax.plot((RM + 4 * a2) * np.cos(t2), (RM + 4 * a2) * np.sin(t2), color='tab:red', lw=1.2, label='mode 1 (scaled)')
ax.set_aspect('equal'); ax.set_title('mid-length section', fontsize=8); ax.legend(fontsize=6, loc='lower center')
ax.set_xlabel('x (mm)', fontsize=7); ax.set_ylabel('y (mm)', fontsize=7); ax.tick_params(labelsize=6)
ax = fig.add_subplot(1, 2, 2)
top = np.abs(m[:, 1] - m[np.argmax(amp), 1]) < 0.1
o = np.argsort(m[top, 2])
ax.plot(m[top, 2][o], amp[top][o], color='tab:red', lw=1.2)
ax.set_xlabel('distance from bow end (mm)', fontsize=7); ax.set_ylabel('radial mode amplitude (norm.)', fontsize=7)
ax.set_title('along the crest line', fontsize=8); ax.tick_params(labelsize=6); ax.grid(alpha=0.3)
fig.suptitle('PR-01  Tube buckling mode 1: lambda = %.1f at 2 m  ->  p_cr = %.3f MPa (%.0f m of water)'
             % (lam[0], lam[0] * P_REF, depth_of(lam[0] * P_REF)), fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(FIG, 'PR-01_tube_buckling.png')); plt.close(fig)

# ---------------------------------------------------------------- bow cap + window (axisymmetric)
b = rows(out['bowcap'], 'BOWCAP')[0]
R['bowcap'] = dict(win_seqv=b[0], win_s1=b[1], win_uy=b[2], cap_seqv=b[3], cap_s1=b[4], cap_usum=b[5],
                   gland_ux=(b[6], b[7]), nodes=rows(out['bowcap'], 'MESH')[0][0])
n = load('bowcap_nodes'); e = load('bowcap_elems').astype(int)
x, y, ux, uy, se = n[:, 0], n[:, 1], n[:, 2], n[:, 3], n[:, 4]
tris = []
for r_ in e:
    c = [k - 1 for k in r_[:4] if k > 0]
    if len(c) == 4 and c[2] != c[3]:
        tris += [[c[0], c[1], c[2]], [c[0], c[2], c[3]]]
    else:
        tris += [[c[0], c[1], c[2]]]
tris = np.array(tris)
# where is the cap maximum?
cap_nodes = np.unique(np.concatenate([[k - 1 for k in r_[:4] if k > 0] for r_ in e if r_[-1] == 1]))
im = cap_nodes[np.argmax(se[cap_nodes])]
R['bowcap']['cap_max_at'] = (float(x[im]), float(y[im]))
sc = 300
fig, ax = plt.subplots(figsize=(7.4, 3.4), dpi=200)
tri = mtri.Triangulation(x + sc * ux, y + sc * uy, tris)
cf = ax.tripcolor(tri, se, shading='gouraud', cmap='viridis', vmin=0, vmax=np.percentile(se[se > 0], 99.5))
ax.triplot(mtri.Triangulation(x, y, tris), lw=0.05, color='w', alpha=0.25)
for ttri, col in ((mtri.Triangulation(x, y, tris), '0.6'),):
    pass
ax.plot([23, 24], [0, 0], color='tab:red', lw=3, solid_capstyle='butt', label='tube end (support)')
ax.annotate('cap peak %.2f MPa (element value, sharp corner)' % R['bowcap']['cap_seqv'], (x[im], y[im]), (8, -8), fontsize=6, arrowprops=dict(arrowstyle='->', lw=0.5))
ax.set_aspect('equal'); ax.set_xlim(-0.5, 28.5); ax.set_ylim(-11.5, 9)
ax.set_xlabel('radius (mm)'); ax.set_ylabel('axial position y (mm), front up')
cb = fig.colorbar(cf, ax=ax, shrink=0.8); cb.set_label('von Mises (MPa) at 2 m', fontsize=7); cb.ax.tick_params(labelsize=6)
ax.legend(fontsize=6, loc='lower left')
ax.set_title('PR-02  Bow cap (PETG) + epoxied 3 mm acrylic window at 2 m, displacement x%d' % sc, fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(FIG, 'PR-02_bowcap_window.png')); plt.close(fig)

# ---------------------------------------------------------------- rear cap (3-D)
for job in ('rearcap_a', 'rearcap'):
    ms = rows(out[job], 'MAXS')[0]; mu = rows(out[job], 'MAXU')[0]; fl = rows(out[job], 'FLOOR')[0]; me = rows(out[job], 'MESH')[0]
    R[job] = dict(nodes=me[0], elems=me[1], seqv=ms[0], seqv_at=ms[1:4], s1=ms[4], s1_at=ms[5:8], usum=mu[0],
                  floor_uz=(fl[0], fl[1]), gland_ur=(fl[2], fl[3]), floor_seqv=fl[4], floor_s1=fl[5],
                  vol=rows(out[job], 'GEOM')[0][0])
n = load('rearcap_nodes'); e = load('rearcap_elems').astype(int) - 1
X, Y, Z, se = n[:, 0], n[:, 1], n[:, 2], n[:, 6]
# boundary faces of the tet mesh
faces = np.vstack([e[:, [0, 1, 2]], e[:, [0, 1, 3]], e[:, [0, 2, 3]], e[:, [1, 2, 3]]])
key = np.sort(faces, axis=1)
_, idx, cnt = np.unique(key, axis=0, return_index=True, return_counts=True)
bf = faces[idx[cnt == 1]]
fig = plt.figure(figsize=(7.4, 3.6), dpi=200)
for k, (elev, azim, ttl, keep) in enumerate(((90, -90, 'inner face (sealed side)', lambda c: c[:, 2] > 1.2),
                                              (-90, -90, 'outer face (water side)', lambda c: c[:, 2] < 0.3))):
    ax = fig.add_subplot(1, 2, k + 1, projection='3d')
    cen = np.c_[X[bf].mean(1), Y[bf].mean(1), Z[bf].mean(1)]
    f = bf[keep(cen)]
    v = se[f].mean(1)
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    pc = Poly3DCollection(np.stack([np.c_[X[f[:, i]], Y[f[:, i]], Z[f[:, i]]] for i in range(3)], 1),
                          cmap='viridis', array=v, clim=(0, 1.0), lw=0)
    ax.add_collection3d(pc)
    ax.set_xlim(-28, 28); ax.set_ylim(-28, 28); ax.set_zlim(0, 15); ax.view_init(elev, azim)
    ax.set_box_aspect((1, 1, 15 / 56)); ax.set_axis_off(); ax.set_title(ttl, fontsize=8)
cb = fig.colorbar(pc, ax=fig.axes, shrink=0.6); cb.set_label('von Mises (MPa) at 2 m', fontsize=7); cb.ax.tick_params(labelsize=6)
fig.suptitle('PR-03  Rear cap (PETG) at 2 m: well floor 1.5 mm deflects %.4f mm, peak %.2f MPa at the slot corner'
             % (R['rearcap']['floor_uz'][0], R['rearcap']['seqv']), fontsize=8)
fig.savefig(os.path.join(FIG, 'PR-03_rearcap.png'), bbox_inches='tight'); plt.close(fig)

# ---------------------------------------------------------------- depth limits (linear scaling)
per = lambda s: s / P_REF                 # stress per MPa of pressure
lim = [
    ('Tube buckling, ideal (FEA)', R['tube']['pcr'], 'elastic collapse'),
    ('Tube buckling, 0.5 % out-of-round (hand)', h['ovality']['0.5%_long-term'], 'first yield at 10 MPa'),
    ('Tube hoop stress', ACR['sigma_long'] / h['tube_hoop_per_MPa'], '10 MPa long-term acrylic'),
    ('Window bending (FEA)', ACR['sigma_long'] / per(R['bowcap']['win_seqv']), '10 MPa long-term acrylic'),
    ('Bow cap (FEA)', PETG['sigma_z'] / per(R['bowcap']['cap_seqv']), '20 MPa across layers'),
    ('Rear cap well floor (hand, clamped edge)', PETG['sigma_z'] / h['floor_strip_sigma_per_MPa'], '20 MPa across layers'),
    ('Rear cap peak (FEA, sharp corner)', PETG['sigma_z'] / per(R['rearcap']['seqv']), '20 MPa across layers'),
]
R['limits'] = [dict(item=a, p_MPa=p, depth_m=depth_of(p), criterion=c) for a, p, c in lim]
R['cases'] = {str(d): dict(p_kPa=P_REF / 2.0 * d * 1000) for d in DEPTHS}
fig, ax = plt.subplots(figsize=(6.6, 3.0), dpi=200)
names = [r['item'] for r in R['limits']]; dep = [r['depth_m'] for r in R['limits']]
ax.barh(range(len(names)), dep, color='tab:blue', alpha=0.7)
for i, d in enumerate(dep):
    ax.text(d + 0.8, i, '%.0f m' % d, va='center', fontsize=6)
ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=6); ax.invert_yaxis()
for d, ls in ((2, '-'), (5, '--')):
    ax.axvline(d, color='tab:red', lw=0.8, ls=ls)
    ax.text(d + (0.3 if d > 3 else -0.3), -0.75, '%g m' % d, color='tab:red', fontsize=6, ha='left' if d > 3 else 'right')
ax.set_xlabel('depth at which the limit is reached (m of fresh water)', fontsize=7); ax.tick_params(labelsize=6)
ax.set_title('PR-04  Depth limits of the pressure parts (linear scaling from the 2 m runs)', fontsize=8)
ax.grid(axis='x', alpha=0.3)
fig.tight_layout(); fig.savefig(os.path.join(FIG, 'PR-04_depth_limits.png')); plt.close(fig)

json.dump(dict(p_ref_MPa=P_REF, hand=h, **R), open(os.path.join(HERE, 'results.json'), 'w'), indent=1, default=float)
for k in ('tube', 'bowcap', 'rearcap_a', 'rearcap'):
    print(k, {a: (np.round(v, 5).tolist() if not isinstance(v, str) else v) for a, v in R[k].items()})
for r in R['limits']:
    print('%-45s %.3f MPa  %5.1f m  (%s)' % (r['item'], r['p_MPa'], r['depth_m'], r['criterion']))

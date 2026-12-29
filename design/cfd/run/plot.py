"""Report figures from fields_<TAG>.npz, drag_<TAG>.out and tr_<TAG>.txt. usage: python plot.py <TAG>"""
import sys, re, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.tri import Triangulation
TAG = sys.argv[1]
D = __import__("os").path.dirname(__import__("os").path.abspath(__file__)).replace("\\", "/") + "/.."
F = D + "/figs/"
U, RHO = 0.5, 998.2
if '_U' in TAG:
    U = float(TAG.split('_U')[1])
q = 0.5 * RHO * U * U
z = np.load(D + f"/run/fields_{TAG}.npz")
plt.rcParams.update({'font.size': 9, 'font.family': 'DejaVu Sans'})


def polys(flat):
    out, i = [], 0
    while i < len(flat):
        n = int(flat[i]); out.append(flat[i + 1:i + 1 + n]); i += n + 1
    return out


def tris(P):
    t = []
    for p in P:
        for k in range(1, len(p) - 1):
            t.append((p[0], p[k], p[k + 1]))
    return np.array(t)


sv = z['symmetry_v'] * 1000          # mm
sP = polys(z['symmetry_f'])
sT = tris(sP)
Y, Zc = sv[:, 1], sv[:, 2]
tri = Triangulation(Y, Zc, sT)


def hull_outline(ax):
    hv = z['hull_v'] * 1000
    m = np.abs(hv[:, 0]) < 0.05
    ax.plot(hv[m, 1], hv[m, 2], ',', color='k', ms=0.5)


def field(name, label, fname, vmin, vmax, cmap, scale=1.0, view=(-700, 60, -90, 90), lines=False):
    fig, ax = plt.subplots(figsize=(7.2, 2.6), dpi=200)
    v = z['symmetry_' + name] * scale
    cs = ax.tricontourf(tri, np.clip(v, vmin, vmax), levels=np.linspace(vmin, vmax, 41), cmap=cmap, extend='both')
    if lines:
        ax.tricontour(tri, v, levels=np.linspace(vmin, vmax, 11), colors='k', linewidths=0.25)
    hull_outline(ax)
    ax.set_xlim(view[0], view[1]); ax.set_ylim(view[2], view[3]); ax.set_aspect('equal')
    ax.set_xlabel('y (mm), bow at y = 7.6, flow from right to left'); ax.set_ylabel('z (mm)')
    cb = fig.colorbar(cs, ax=ax, fraction=0.025, pad=0.01); cb.set_label(label)
    fig.tight_layout(); fig.savefig(F + fname); plt.close(fig)


field('velocity-magnitude', 'velocity magnitude (m/s)', f'CFD-05_velocity_{TAG}.png', 0, 1.3 * U, 'viridis')
cp = z['symmetry_pressure'] / q
z2 = dict(z); 
fig, ax = plt.subplots(figsize=(7.2, 2.6), dpi=200)
cs = ax.tricontourf(tri, np.clip(cp, -0.6, 1.0), levels=np.linspace(-0.6, 1.0, 33), cmap='RdBu_r', extend='both')
hull_outline(ax); ax.set_xlim(-700, 60); ax.set_ylim(-90, 90); ax.set_aspect('equal')
ax.set_xlabel('y (mm), flow from right to left'); ax.set_ylabel('z (mm)')
cb = fig.colorbar(cs, ax=ax, fraction=0.025, pad=0.01); cb.set_label('pressure coefficient Cp')
fig.tight_layout(); fig.savefig(F + f'CFD-06_pressure_{TAG}.png'); plt.close(fig)

# close-ups of velocity at bow and tail
for nm, view in (('bow', (-40, 40, -45, 45)), ('tail', (-500, -380, -60, 60))):
    fig, ax = plt.subplots(figsize=(4.2, 3.4), dpi=200)
    v = z['symmetry_velocity-magnitude']
    cs = ax.tricontourf(tri, np.clip(v, 0, 1.3 * U), levels=np.linspace(0, 1.3 * U, 41), cmap='viridis')
    hull_outline(ax); ax.set_xlim(*view[:2]); ax.set_ylim(*view[2:]); ax.set_aspect('equal')
    ax.set_xlabel('y (mm)'); ax.set_ylabel('z (mm)')
    fig.colorbar(cs, ax=ax, fraction=0.04, pad=0.02).set_label('velocity (m/s)')
    fig.tight_layout(); fig.savefig(F + f'CFD-05{nm[0]}_velocity_{nm}_{TAG}.png'); plt.close(fig)

# mesh on the mid-plane: whole refinement box + bow and tail close-ups
for nm, view, lw in (('overall', (-1300, 300, -250, 250), 0.08), ('bow', (-25, 25, -45, -15), 0.15), ('tail', (-470, -400, -45, 50), 0.1)):
    fig, ax = plt.subplots(figsize=(5.5, 3.2), dpi=220)
    x0, x1, y0, y1 = view
    keep = [p for p in sP if x0 - 50 < Y[p].mean() < x1 + 50 and y0 - 50 < Zc[p].mean() < y1 + 50]
    pc = PolyCollection([np.c_[Y[p], Zc[p]] for p in keep], facecolor='none', edgecolor='k', linewidths=lw)
    ax.add_collection(pc); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect('equal')
    ax.set_xlabel('y (mm)'); ax.set_ylabel('z (mm)')
    fig.tight_layout(); fig.savefig(F + f'CFD-02{nm[0]}_mesh_{nm}_{TAG}.png'); plt.close(fig)

# hull surface: y+ and Cp seen from starboard (+x)
hv = z['hull_v'] * 1000; hP = polys(z['hull_f'])
for key, lab, vmin, vmax, cmap, nm in (('y-plus', 'wall y+', 0, 2, 'magma', 'yplus'), ('pressure', 'Cp', -0.6, 1.0, 'RdBu_r', 'cp')):
    if 'hull_' + key not in z.files:
        continue
    val = z['hull_' + key] / (q if key == 'pressure' else 1)
    cen = np.array([hv[p].mean(0) for p in hP])
    order = np.argsort(cen[:, 0])
    fig, ax = plt.subplots(figsize=(7.2, 2.2), dpi=200)
    pc = PolyCollection([np.c_[hv[hP[i], 1], hv[hP[i], 2]] for i in order],
                        array=np.array([val[hP[i]].mean() for i in order]), cmap=cmap, edgecolor='none')
    pc.set_clim(vmin, vmax); ax.add_collection(pc)
    ax.set_xlim(-470, 20); ax.set_ylim(-45, 50); ax.set_aspect('equal'); ax.set_xlabel('y (mm)'); ax.set_ylabel('z (mm)')
    fig.colorbar(pc, ax=ax, fraction=0.025, pad=0.01).set_label(lab)
    fig.tight_layout(); fig.savefig(F + f'CFD-hull_{nm}_{TAG}.png'); plt.close(fig)

# convergence: residuals from transcript, drag from report file
tr = open(D + f"/run/tr_{TAG}.txt", errors='ignore').read().splitlines()
hdr = next(l for l in tr if l.strip().startswith('iter') and 'continuity' in l).split()[:-1]
rows = {}
for l in tr:
    p = l.split()
    if len(p) >= len(hdr) + 1 and p[0].isdigit():
        try:
            rows[int(p[0])] = [float(x) for x in p[1:len(hdr)]]
        except ValueError:
            pass
it = np.array(sorted(rows)); R = np.array([rows[i] for i in it])
fig, ax = plt.subplots(figsize=(5.5, 3.0), dpi=200)
for k, n in enumerate(hdr[1:]):
    ax.semilogy(it, R[:, k], lw=0.8, label=n)
ax.set_xlabel('iteration'); ax.set_ylabel('scaled residual'); ax.legend(fontsize=7, ncol=3); ax.grid(alpha=0.3)
fig.tight_layout(); fig.savefig(F + f'CFD-03_residuals_{TAG}.png'); plt.close(fig)
dr = np.array([[float(x) for x in l.split()[:3]] for l in open(D + f"/run/drag_{TAG}.out") if l[:1].strip() and l.split()[0].replace('.', '').isdigit()])
fig, ax = plt.subplots(figsize=(5.5, 3.0), dpi=200)
ax.plot(dr[:, 0], 2 * dr[:, 1], lw=1)
ax.set_xlabel('iteration'); ax.set_ylabel('drag, whole hull (N)'); ax.grid(alpha=0.3)
last = 2 * dr[-100:, 1]
ax.set_ylim(0, max(0.6, 1.5 * last.mean()))
ax.set_title(f'last 100 iterations: {last.mean():.4f} N (spread {last.max() - last.min():.5f} N)', fontsize=8)
fig.tight_layout(); fig.savefig(F + f'CFD-04_drag_history_{TAG}.png'); plt.close(fig)
print('figures written', flush=True)

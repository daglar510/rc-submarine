"""Build Tables 5.5 and 5.6 from the transcripts and drag report files."""
import re, os, json, numpy as np
D = os.path.dirname(os.path.abspath(__file__))
U, RHO, A = 0.5, 998.2, 0.0019635          # full-body reference area pi*D^2/4, D = 50 mm
Q = 0.5 * RHO * U * U


def cells(level):
    t = open(os.path.join(D, f"mesh_{level}.log"), errors='ignore').read()
    m = re.findall(r"(\d+)\s+cells", t)
    return int(m[-1]) if m else None


def result(tag):
    tr = open(os.path.join(D, f"tr_{tag}.txt"), errors='ignore').read()
    i = tr.rfind("Forces - Direction")
    blk = tr[i:i + 3000].splitlines()
    net = next(l for l in blk if l.strip().startswith('Net'))
    p, v, tot = [float(x) for x in net.split()[1:4]]
    def last_val(head):
        vals = []
        for m in re.finditer(head, tr):
            v = re.findall(r"^\s+hull\s+([0-9.eE+-]+)\s*$", tr[m.end():m.end() + 400], re.M)
            vals += v[:1]
        return vals
    yp, ym = last_val("Area-Weighted Average"), last_val("Maximum of Facet Values")
    dr = np.array([[float(x) for x in l.split()[:2]] for l in open(os.path.join(D, f"drag_{tag}.out")) if re.match(r"^\d", l)])
    last = 2 * dr[-100:, 1]
    res = [l.split() for l in tr.splitlines() if re.match(r"^\s+\d+\s+\d\.\d+e", l)]
    return dict(tag=tag, Fp=2 * p, Fv=2 * v, F=2 * tot, Cd=2 * tot / (Q * A), P=2 * tot * U,
                spread=float(last.max() - last.min()), iters=int(dr[-1, 0]),
                cont=float(res[-1][1]) if res else None,
                yplus_avg=float(yp[-1]) if yp else None, yplus_max=float(ym[-1]) if ym else None)


rows = {}
for tag in ('coarse_sst', 'medium_sst', 'fine_sst', 'medium_laminar'):
    try:
        rows[tag] = result(tag)
    except Exception as e:
        print('missing', tag, e)
for lv in ('coarse', 'medium', 'fine'):
    if lv + '_sst' in rows:
        rows[lv + '_sst']['cells'] = cells(lv)
json.dump(rows, open(os.path.join(D, 'results.json'), 'w'), indent=1)
for k, r in rows.items():
    print(k, {a: (round(b, 5) if isinstance(b, float) else b) for a, b in r.items()})
# Richardson / GCI on the three SST grids (Celik et al. 2008)
if all(k in rows for k in ('coarse_sst', 'medium_sst', 'fine_sst')):
    N = [rows[k]['cells'] for k in ('fine_sst', 'medium_sst', 'coarse_sst')]
    f = [rows[k]['F'] for k in ('fine_sst', 'medium_sst', 'coarse_sst')]
    h = [n ** (-1 / 3) for n in N]
    r21, r32 = h[1] / h[0], h[2] / h[1]
    e21, e32 = f[1] - f[0], f[2] - f[1]
    print('r21 %.3f r32 %.3f  e21 %.5f e32 %.5f' % (r21, r32, e21, e32))
    if e21 * e32 > 0:
        s = np.sign(e32 / e21); p = 2.0
        for _ in range(100):
            q = np.log((r21 ** p - s) / (r32 ** p - s)); p = abs(np.log(abs(e32 / e21)) + q) / np.log(r21)
        fext = (r21 ** p * f[0] - f[1]) / (r21 ** p - 1)
        gci = 1.25 * abs((f[0] - f[1]) / f[0]) / (r21 ** p - 1)
        print('order p %.2f  F_ext %.4f N  GCI_fine %.2f %%' % (p, fext, 100 * gci))
    else:
        print('oscillatory convergence: GCI not defined; spread %.4f N (%.2f %%)' % (max(f) - min(f), 100 * (max(f) - min(f)) / f[0]))

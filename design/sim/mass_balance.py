"""Buoyancy, centre of gravity / buoyancy and static trim of the final submarine.

Inputs: design/mass_bodies2.json (volumes, areas and centres of every body in the Fusion
model `submarine-cartridge-motorobit`, exported by a read-only script) and the sealed-hull
envelope computed in Fusion (tube + caps + window + O-rings with the interior filled).
Coordinates in mm: y along the hull (bow face at y = 7.6, positive forward), z up, x starboard.

Run: python mass_balance.py  -> prints the tables and writes balance.json + figures in ../cfd/figs.
"""
import json, os, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RHO_W = 0.998                      # fresh water at about 20 C, g/cm3
ENV_V, ENV_C = 834.40, np.array([0.0, -204.38, 0.0])   # sealed envelope (Fusion, exact volume)

rows = json.load(open(os.path.join(HERE, '..', 'mass_bodies2.json')))['bodies']

# ---------------------------------------------------------------- printed PETG (15 % infill, 4 walls)
import sys
PETG = 1.27
INFILL = float(sys.argv[1]) if len(sys.argv) > 1 else 0.15


def petg_mass(V, A, t):
    """Shell of thickness t (cm) at full density, the rest at infill density."""
    shell = min(V, A * t)
    return PETG * (shell + INFILL * (V - shell))


# ---------------------------------------------------------------- bought parts: (mass g, +- g, note)
FIXED = {
    'JSumo': (115.0, 15.0, '2S 2200 mAh 35C packs weigh 96-134 g; weigh it'),
    'RS380': (72.0, 3.0, 'RS-380 class motor, 72-73 g listed'),
    'MG90S': (13.4, 0.5, 'datasheet'),
    'N20': (10.5, 1.5, 'N20 gearmotor 9.5-12 g'),
    'Syringe barrel': (2.8, 0.5, '5 mL syringe barrel'),
    'Syringe plunger': (1.6, 0.4, '5 mL syringe plunger'),
    'XIAO': (3.5, 0.5, 'board with headers'),
    'TB6612': (2.5, 0.5, 'module with headers'),
    'DRV8871': (2.6, 0.5, 'Adafruit 3190 + tape'),
    'IP2326': (3.5, 1.0, 'charger board + foam'),
    'MP1584': (1.8, 0.4, 'module + tape'),
    'Wireless receiver': (14.0, 4.0, 'coil 42/20 x 2.5 mm + board, estimate'),
    'XT60': (5.5, 2.0, 'sub-side XT60 + fuse holder; battery side counted in the battery'),
    'Balance plug': (0.5, 0.3, 'sub-side JST-XH'),
    'Reed': (0.4, 0.1, ''),
}
DENS = {  # g/cm3 for parts whose CAD volume is a fair model of the real part
    'Tube': 1.19, 'Window': 1.19, 'O-ring': 1.25, 'Board': 1.85, 'Solder joints': 7.4, 'Sockets': 2.0,
    'Resistors': 2.0, 'Diode': 2.0, 'Capacitor 220': 1.5, 'Q1 IRF9540N': 2.5, 'Hose': 1.2,
    'Magnet': 7.5, 'brass insert': 8.5, 'Cables': 2.0, 'steel': 7.85,
}
EXCLUDE = ('Charging dock', 'take off before diving', 'antenna float')     # not on board when diving
OUTSIDE = ('Tail ring', 'Tail body', 'Duct', 'Propeller', 'Rudder', 'Rudder bevel gear',
           'Outer prop coupling', 'Outer rudder disc', 'Rudder disc axle', 'Propeller shaft',
           'Bushing', 'M3 brass insert', 'M3x8 tail')
PRINTED = ('Bow cap', 'Rear cap', 'Sled', 'Drive coupler', 'Nut carrier', 'Clamp', 'Hub', 'coupling (PETG)',
           'Outer rudder disc', 'Bushing', 'Tail ring', 'Tail body', 'Duct', 'Propeller', 'Rudder')


def classify(path, name):
    full = path + '/' + name
    if any(k in full for k in EXCLUDE):
        return None
    if name.startswith('Lead'):
        return 'lead'
    return 'item'


PRINTED_BODIES = {'Bow cap', 'Rear cap', 'Sled front', 'Sled rear', 'Coupler', 'Carrier', 'Clamp fwd', 'Clamp aft',
                  'Hub', 'Disc', 'Bushing fwd', 'Bushing aft', 'Tail ring', 'Tail body', 'Duct', 'Propeller', 'Rudder', 'Gear'}
items = []
for path, name, V, A, c in rows:
    full = path + '/' + name
    k = classify(path, name)
    if k is None:
        continue
    c = np.array(c)
    outside = any(o in full for o in OUTSIDE) or (name.startswith('Magnet') and int(re.findall(r'\d+', name)[0]) > 6)
    rec = dict(name=full.split('+')[-1], path=path, V=V, A=A, c=c, outside=outside, kind=k)
    if k == 'lead':
        rec.update(m=0.0, dm=0.0, cap=11.34 * V)
    elif 'Cables' in path:
        rec.update(m=DENS['Cables'] * V, dm=0.3 * DENS['Cables'] * V)
    elif 'Fasteners' in path:
        d = DENS['brass insert'] if 'brass' in name else DENS['steel']
        rec.update(m=d * V, dm=0.1 * d * V)
    elif any(f in path for f in FIXED):
        rec['fixed'] = next(f for f in FIXED if f in path)
    elif name in PRINTED_BODIES:
        lo, mid, hi = petg_mass(V, A, 0.10), petg_mass(V, A, 0.14), petg_mass(V, A, 0.17)
        rec.update(m=mid, dm=max(hi - mid, mid - lo), petg=True, solid_frac=mid / (PETG * V))
    else:
        d = next((DENS[x] for x in DENS if x in full), DENS['steel'])
        rec.update(m=d * V, dm=0.05 * d * V)
    items.append(rec)

for f, (m, dm, _) in FIXED.items():
    group = [r for r in items if r.get('fixed') == f]
    if not group:
        print('fixed mass not used:', f); continue
    per = {}
    for r in group:
        per.setdefault(r['path'], []).append(r)
    for key, g in per.items():
        Vt = sum(r['V'] for r in g)
        for r in g:
            r['m'] = m * r['V'] / Vt; r['dm'] = dm * r['V'] / Vt

# water that is always aboard: hose bores (4 mm ID inside 6 mm OD)
hoses = [r for r in items if 'Hose' in r['name']]
for h in hoses:
    items.append(dict(name='Water in hose', V=0, A=0, c=h['c'], outside=False, kind='item',
                      m=RHO_W * h['V'] * 16 / 20, dm=0.2))
items.append(dict(name='Glue, heat-shrink, tape (not modelled)', V=0, A=0, c=np.array([0, -150.0, 0]),
                  outside=False, kind='item', m=5.0, dm=5.0))

body = [r for r in items if r['kind'] == 'item']
lead = [r for r in items if r['kind'] == 'lead']
m0 = sum(r['m'] for r in body)
dm_rss = np.sqrt(sum(r['dm'] ** 2 for r in body))
dm_sum = sum(r['dm'] for r in body)
mc0 = sum(r['m'] * r['c'] for r in body)

out_items = [r for r in body if r['outside']]
V_out_sealed = sum(r['V'] for r in out_items)
V_out_flooded = sum(r['V'] * r.get('solid_frac', 1.0) for r in out_items)
Vc_out = sum(r['V'] * r['c'] for r in out_items)

# syringe water (one 5 mL syringe each side, water enters from the aft nozzle end)
SYR_Y_AFT, SYR_LEN_FULL, SYR_Z = -310.0, 44.0, -3.0


def water(vw):
    """Mass and centre of vw mL of ballast water shared by both syringes."""
    if vw <= 0:
        return 0.0, np.zeros(3)
    col = SYR_LEN_FULL * (vw / 10.0)
    return RHO_W * vw, np.array([0.0, SYR_Y_AFT + col / 2, SYR_Z])


def balance(lead_g, case='sealed', vw=5.0, lead_c=None):
    Vd = ENV_V + (V_out_sealed if case == 'sealed' else V_out_flooded)
    Vc = ENV_V * ENV_C + (Vc_out if case == 'sealed' else sum(r['V'] * r.get('solid_frac', 1.0) * r['c'] for r in out_items))
    cb = Vc / Vd
    mw, cw = water(vw)
    m = m0 + lead_g + mw
    cg = (mc0 + lead_g * lead_c + mw * cw) / m
    return dict(Vd=Vd, B=RHO_W * Vd, m=m, net=RHO_W * Vd - m, cb=cb, cg=cg)


# ---------------------------------------------------------------- results
res = {}
lead_c_all = sum(r['cap'] * r['c'] for r in lead) / sum(r['cap'] for r in lead)
for case in ('sealed', 'flooded'):
    Vd = ENV_V + (V_out_sealed if case == 'sealed' else V_out_flooded)
    # neutral with 5 mL in the syringes (middle of the 10 mL range)
    L = RHO_W * Vd - m0 - water(5.0)[0]
    res[case] = dict(Vd=Vd, lead_needed=L)

# level trim: choose how much lead goes in the forward trays (A, B) vs the aft ones (D, E)
# so that the CG lies directly under the CB with 5 mL aboard.
def trim_split(L, case):
    b = balance(L, case, 5.0, lead_c_all)
    cbY = b['cb'][1]
    mw, cw = water(5.0)
    need = cbY * (m0 + L + mw) - mc0[1] - mw * cw[1]      # sum(lead_i * y_i) required
    order = sorted(lead, key=lambda r: -r['c'][1])          # forward first
    # put lead in the two trays bracketing the target centre
    yt = need / L
    fw = [r for r in order if r['c'][1] >= yt]
    af = [r for r in order if r['c'][1] < yt]
    return yt, need


print('=== mass model (without lead and ballast water)')
print('dry mass m0 = %.1f g  (+-%.1f g RSS, +-%.1f g worst case)' % (m0, dm_rss, dm_sum))
print('CG without lead: y %.1f  z %.2f  x %.2f mm' % tuple((mc0 / m0)[[1, 2, 0]]))
print('sealed envelope %.1f cm3 at y %.1f; external parts %.1f cm3 if sealed, %.1f cm3 if flooded' % (ENV_V, ENV_C[1], V_out_sealed, V_out_flooded))
for case, r in res.items():
    yt, need = trim_split(r['lead_needed'], case)
    b = balance(r['lead_needed'], case, 5.0, np.array([0, yt, -15.1]))
    r.update(lead_centre_y=yt, cb=b['cb'].tolist(), cg=b['cg'].tolist(), BG=b['cb'][2] - b['cg'][2])
    print('--- outside parts %s: displacement %.1f cm3 -> %.1f g buoyancy' % (case, r['Vd'], RHO_W * r['Vd']))
    print('lead for neutral at 5 mL: %.1f g (+-%.1f g); its centre must sit at y = %.1f mm for level trim' % (r['lead_needed'], dm_rss, yt))
    print('CB y %.1f z %.2f | CG y %.1f z %.2f | BG (CB above CG) = %.2f mm' % (b['cb'][1], b['cb'][2], b['cg'][1], b['cg'][2], r['BG']))

# component table for the report
groups = {}
for r in body:
    n = r['name']
    g = ('Pressure hull' if any(k in n for k in ('Tube', 'Bow cap', 'Window', 'Rear cap', 'O-ring')) else
         'Battery' if 'JSumo' in n else
         'Electronics + wiring' if any(k in n for k in ('Circuit', 'Reed', 'XIAO', 'TB6612', 'DRV8871', 'MP1584', 'XT60', 'Balance', 'IP2326', 'Wireless', 'Cables')) else
         'Sled (PETG)' if 'Sled' in n else
         'Ballast drive' if any(k in n for k in ('Syringe', 'N20', 'Drive coupler', 'M5', 'Nut carrier', 'Euroflex', 'hose')) else
         'Propulsion + steering (inside)' if not r['outside'] and any(k in n for k in ('RS380', 'MG90S', 'Clamp', 'Hub', 'Spoke', 'Inner', 'Magnet', 'M1.6', 'M2x8', 'MG90S screw')) else
         'Tail, duct, prop, rudder (outside)' if r['outside'] else 'Other')
    G = groups.setdefault(g, dict(m=0, my=0, mz=0, dm2=0))
    G['m'] += r['m']; G['my'] += r['m'] * r['c'][1]; G['mz'] += r['m'] * r['c'][2]; G['dm2'] += r['dm'] ** 2
print('\n=== groups')
for g, G in sorted(groups.items(), key=lambda kv: -kv[1]['m']):
    print('%-36s %7.1f g +-%4.1f  y %7.1f  z %6.1f' % (g, G['m'], np.sqrt(G['dm2']), G['my'] / G['m'], G['mz'] / G['m']))

# effect of the syringes on depth trim and pitch (sealed case)
L = res['sealed']['lead_needed']; yt = res['sealed']['lead_centre_y']
print('\n=== syringe states (sealed case, lead %.1f g at y %.1f)' % (L, yt))
pitch = []
for vw in (0, 2.5, 5, 7.5, 10):
    b = balance(L, 'sealed', vw, np.array([0, yt, -15.1]))
    BG = b['cb'][2] - b['cg'][2]
    dy = b['cg'][1] - b['cb'][1]
    th = np.degrees(np.arctan2(-dy, BG))         # bow-up positive when CG is aft of CB (dy < 0)
    pitch.append((vw, b['net'], th, BG))
    print('water %4.1f mL: net upward %+6.2f g (%+.4f N), CG-CB offset %+5.1f mm, BG %.2f mm -> pitch %+5.1f deg (bow up +)' % (vw, b['net'], b['net'] * 9.81e-3, dy, BG, th))

json.dump(dict(m0=m0, dm_rss=dm_rss, dm_worst=dm_sum, env=ENV_V, env_cy=ENV_C[1], V_out_sealed=V_out_sealed,
               V_out_flooded=V_out_flooded, cases=res, groups={g: dict(m=G['m'], y=G['my'] / G['m'], z=G['mz'] / G['m'], dm=float(np.sqrt(G['dm2']))) for g, G in groups.items()},
               pitch=pitch, lead_trays={r['name']: dict(y=r['c'][1], cap_g=r['cap']) for r in lead}),
          open(os.path.join(HERE, 'balance.json'), 'w'), indent=1, default=float)

# pitch with the lead loading planned on 2026-12-09 (A 52, B 47, C 27, D 28, E 69 g = 223 g)
plan = dict(zip(sorted([r['name'] for r in lead]), (52, 47, 27, 28, 69, 0, 0)))
Lp = sum(plan.values()); yp = sum(plan[r['name']] * r['c'][1] for r in lead) / Lp
print('\n=== planned lead loading %s: %d g, centre y %.1f' % (plan, Lp, yp))
for case in ('sealed', 'flooded'):
    for vw in (0, 5, 10):
        b = balance(Lp, case, vw, np.array([0, yp, -15.1]))
        BG = b['cb'][2] - b['cg'][2]; dy = b['cg'][1] - b['cb'][1]
        print('%s %4.1f mL: net %+6.1f g, CG %+5.1f mm from CB, pitch %+5.1f deg (bow up +)' % (case, vw, b['net'], dy, np.degrees(np.arctan2(-dy, BG))))
# most aft centre the trays can give for the lead needed
for case in ('sealed', 'flooded'):
    L = res[case]['lead_needed']; left = L; mom = 0
    for r in sorted(lead, key=lambda r: r['c'][1]):
        put = min(left, r['cap']); mom += put * r['c'][1]; left -= put
    print('%s: %.0f g with aft trays filled first -> centre y %.1f (needed %.1f)%s' % (case, L, mom / L, res[case]['lead_centre_y'], '' if left <= 0 else ' DOES NOT FIT'))
    res[case]['aft_most_y'] = mom / L


# loading for level trim (2026-12-22, trays A-F + pad G): t grams fill the trays from the back, the rest
# fills them from the front; the centre moves aft as t grows, so take the t that lands on the needed y.
def fill(order, grams, load):
    for r in order:
        put = min(grams, r['cap'] - load[r['name']]); load[r['name']] += put; grams -= put
    return grams


def level_loading(case):
    L = res[case]['lead_needed']; yt = res[case]['lead_centre_y']
    aft = sorted(lead, key=lambda r: r['c'][1]); fwd = aft[::-1]
    for t in np.arange(0, L + 0.05, 0.1):
        load = {r['name']: 0.0 for r in lead}
        fill(aft, t, load); fill(fwd, L - t, load)
        if sum(load[r['name']] * r['c'][1] for r in lead) / L <= yt:
            break
    load = {k: float(round(v)) for k, v in load.items()}
    Ln = sum(load.values()); yn = sum(load[r['name']] * r['c'][1] for r in lead) / Ln
    zn = sum(load[r['name']] * r['c'][2] for r in lead) / Ln
    return load, Ln, yn, zn


print('\n=== level loading, trays A-F + pad G (whole grams)')
LOAD = {}
for case in ('sealed', 'flooded'):
    load, Ln, yn, zn = level_loading(case)
    LOAD[case] = (load, Ln, yn)
    print(case, {k.split('/')[-1]: v for k, v in load.items()}, '= %d g, centre y %.1f' % (Ln, yn))
    for vw in (0, 5, 10):
        b = balance(Ln, case, vw, np.array([0, yn, zn]))
        BG = b['cb'][2] - b['cg'][2]; dy = b['cg'][1] - b['cb'][1]
        print('   %4.1f mL: net %+5.1f g, CG %+5.2f mm from CB, BG %.2f, pitch %+5.1f deg (bow up +)' % (vw, b['net'], dy, BG, np.degrees(np.arctan2(-dy, BG))))
    # sensitivity: battery +-15 g at its own centre
for case in ('sealed',):
    load, Ln, yn = LOAD[case]
    for dmb in (-15, 15):
        mc_b = mc0 + dmb * np.array([0, -124.8, -3.8])
        m_b = m0 + dmb
        mw, cw = water(5.0)
        cg = (mc_b + Ln * np.array([0, yn, -15]) + mw * cw) / (m_b + Ln + mw)
        b = balance(Ln, case, 5.0, np.array([0, yn, -15]))
        dy = cg[1] - b['cb'][1]; BG = b['cb'][2] - cg[2]
        print('   battery %+d g, same lead: net %+.1f g, pitch %+.1f deg' % (dmb, b['net'] - dmb, np.degrees(np.arctan2(-dy, BG))))

# ---------------------------------------------------------------- report figures (sealed case)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
FIG = os.path.join(HERE, '..', 'cfd', 'figs').replace('cfd' + os.sep + 'figs', 'sim')
FIG = HERE
L = res['sealed']['lead_needed']; ytar = res['sealed']['lead_centre_y']
trays = sorted(lead, key=lambda r: -r['c'][1])
letters = 'ABCDEFG'

def pitch_for(yl, vw=5.0, case='sealed'):
    b = balance(L, case, vw, np.array([0, yl, -15.1]))
    return np.degrees(np.arctan2(-(b['cg'][1] - b['cb'][1]), b['cb'][2] - b['cg'][2])), b

# Figure BAL-01: where the weight and the lift act
fig, ax = plt.subplots(figsize=(7.6, 3.6), dpi=200)
ax.add_patch(plt.Rectangle((-410, -25), 410, 50, fill=False, lw=1, color='0.3'))
ax.plot([0, 7.6, 7.6, 0], [-27.6, -27.6, 27.6, 27.6], color='0.3', lw=1)
ax.plot([-410, -416, -416, -410], [-27.6, -27.6, 27.6, 27.6], color='0.3', lw=1)
ax.plot([-416, -450, -450, -416], [-24, -14, 10, 24], color='0.6', lw=0.8, ls='--')
LAB = {'Pressure hull': (0, 34), 'Battery': (0, 34), 'Ballast drive': (-28, 50), 'Sled (PETG)': (0, 34),
       'Electronics + wiring': (0, 34), 'Propulsion + steering (inside)': (0, 34), 'Other': (8, 50),
       'Tail, duct, prop, rudder (outside)': (0, 50)}
for g, G in json.load(open(os.path.join(HERE, 'balance.json')))['groups'].items():
    ax.scatter(G['y'], G['z'], s=G['m'] * 1.2, alpha=0.35, color='tab:gray', edgecolor='0.3', lw=0.5)
    dx, yl = LAB.get(g, (0, 34))
    ax.annotate('%s\n%.0f g' % (g.split(' (')[0], G['m']), (G['y'], G['z']), (G['y'] + dx, yl), fontsize=5.5, ha='center',
                arrowprops=dict(arrowstyle='-', lw=0.3, color='0.5'))
for t, r in zip(letters, trays):
    ax.add_patch(plt.Rectangle((r['c'][1] - 6, r['c'][2] - 2), 12, 4, color='tab:blue', alpha=0.6))
    ax.text(r['c'][1], -30, '%s\n%.0f g' % (t, r['cap']), fontsize=5.5, ha='center', va='top', color='tab:blue')
cb = res['sealed']['cb']
ax.plot(cb[1], cb[2], marker='^', color='tab:green', ms=7, ls='none', label='centre of buoyancy (CB), y = %.0f' % cb[1])
cg0 = mc0 / m0
ax.plot(cg0[1], cg0[2], marker='x', color='k', ms=6, ls='none', label='centre of gravity without lead, y = %.0f' % cg0[1])
ax.axvline(ytar, color='tab:red', lw=0.8, ls='--', label='lead centre needed for level, y = %.0f' % ytar)
ax.axvline(-133.5, color='0.4', lw=0.8, ls='-.', label='old plan, trays A-E: lead centre y = -134')
ax.axvline(res['sealed']['aft_most_y'], color='tab:blue', lw=0.8, ls=':', label='aft-most lead centre, trays A-F + pad G: y = %.0f' % res['sealed']['aft_most_y'])
ax.set_xlim(-460, 20); ax.set_ylim(-42, 64); ax.set_aspect('equal')
ax.set_xlabel('y (mm), bow face at +7.6'); ax.set_ylabel('z (mm)')
ax.legend(fontsize=5.5, loc='upper center', bbox_to_anchor=(0.5, -0.28), ncol=2, frameon=False)
fig.tight_layout(); fig.savefig(os.path.join(FIG, 'BAL-01_mass_layout.png')); plt.close(fig)

# Figure BAL-02: pitch against the centre of the 220 g of lead
ys = np.linspace(-240, -40, 201)
fig, ax = plt.subplots(figsize=(5.6, 3.0), dpi=200)
for vw, st in ((0, ':'), (5, '-'), (10, '--')):
    ax.plot(ys, [pitch_for(y, vw)[0] for y in ys], st, lw=1, label='%g mL water' % vw)
ax.axvspan(res['sealed']['aft_most_y'], -40, color='tab:blue', alpha=0.08)
ax.text(-110, 75, 'reachable with trays A-F + pad G', fontsize=7, ha='center', color='tab:blue')
ax.axvline(-145, color='tab:blue', lw=0.6, ls=':'); ax.text(-147, 40, 'aft limit\nA-E only', fontsize=6, ha='right', color='tab:blue')
ax.axvline(ytar, color='tab:red', lw=0.8, ls='--'); ax.axvline(-133.5, color='0.3', lw=0.8, ls='-.')
ax.text(-133.5, -85, 'old\nplan', fontsize=6, ha='center')
ax.plot([LOAD['sealed'][2]], [pitch_for(LOAD['sealed'][2])[0]], 'o', color='tab:red', ms=4)
ax.text(LOAD['sealed'][2] - 4, 12, 'new loading', fontsize=6, ha='right', color='tab:red')
ax.text(ytar, -85, 'level', fontsize=6, ha='center', color='tab:red')
ax.axhline(0, color='k', lw=0.5)
ax.set_xlabel('centre of the %.0f g of lead, y (mm)' % L); ax.set_ylabel('pitch (deg), bow up +')
ax.set_ylim(-90, 90); ax.grid(alpha=0.3); ax.legend(fontsize=7)
fig.tight_layout(); fig.savefig(os.path.join(FIG, 'BAL-02_pitch_vs_lead.png')); plt.close(fig)

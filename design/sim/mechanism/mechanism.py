"""Mechanism checks: ballast drive (N20 + M5 screw + syringe), steering train (MG90S, 2 mm spoke, magnetic
coupling, 1:1 bevel pair), propeller shaft (2 mm spoke in two PETG bushings). Hand formulas, geometry from
build_cartridge_sub.py, coupling and propeller numbers from ../coupling/."""
import json, math, os, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'coupling'))
from coupling import prop, motor_T                       # noqa: E402

cpl = json.load(open(os.path.join(HERE, '..', 'coupling', 'coupling.json')))
RHO, G = 998.0, 9.81
R = {}

# ---------------------------------------------------------------- ballast drive
BORE, STROKE = 12.0e-3, 45e-3                  # syringe bore and stroke (generator: 45 x 12.0 = 5.1 mL)
A_PL = math.pi / 4 * BORE ** 2
P, D2 = 0.8e-3, 4.480e-3                       # M5 coarse: pitch, pitch diameter
LAM = math.atan(P / (math.pi * D2))
COLLAR_RM = 2.1e-3                             # coupler collar 5.4 OD / 3.1 bore on the PETG bulkhead (push load)
N20_RATED, N20_STALL, N20_I0, N20_ISTALL, N20_RPM = 0.35 * 0.0981, 0.98 * 0.0981, 0.06, 0.67, 300.0   # 6 V, shop data


def screw_torque(F, mu):
    mup = mu / math.cos(math.radians(30))
    return F * D2 / 2 * (math.tan(LAM) + mup) / (1 - mup * math.tan(LAM))


bal = {}
for depth in (0.0, 0.5, 2.0, 5.0):
    p = RHO * G * depth
    for fr in (5.0, 10.0):                     # plunger seal friction (N): typical 5 mL syringe, 5-10 N
        push = fr + p * A_PL                   # emptying: against friction and the water
        pull = max(fr - p * A_PL, 0.0)         # filling: the water helps
        for mu, lab in ((0.15, 'greased'), (0.30, 'dry')):
            T = screw_torque(push, mu) + push * 0.3 * COLLAR_RM
            n = N20_RPM * (1 - T / N20_STALL)
            bal['%g m_%g N_%s' % (depth, fr, lab)] = dict(push_N=push, pull_N=pull, torque_mNm=T * 1e3,
                                                          frac_rated=T / N20_RATED, frac_stall=T / N20_STALL, rpm=n,
                                                          stroke_s=STROKE / (n / 60 * P), current_A=N20_I0 + (N20_ISTALL - N20_I0) * T / N20_STALL)
R['ballast'] = bal
R['lead_angle_deg'] = math.degrees(LAM)
R['friction_angle_deg'] = {mu: math.degrees(math.atan(mu / math.cos(math.radians(30)))) for mu in (0.15, 0.3)}
# end-of-stroke stall: the force the N20 can push into the parts
eff_r = D2 / 2 * (math.tan(LAM) + 0.173) / (1 - 0.173 * math.tan(LAM)) + 0.3 * COLLAR_RM
R['stall_force_N'] = N20_STALL / eff_r
dr = 4.134e-3                                  # M5 minor diameter
I_b = math.pi * dr ** 4 / 64
R['bolt_euler_N'] = math.pi ** 2 * 200e9 * I_b / (54e-3) ** 2
R['nut_pocket_MPa'] = R['stall_force_N'] / (0.75 * (8.0 ** 2 * math.sqrt(3) / 2 - math.pi * 2.5 ** 2) * 1e-6) / 1e6
R['syringe_mL'] = A_PL * STROKE * 1e6

# ---------------------------------------------------------------- steering
MG90S_STALL = 1.8 * 0.0981                     # N m at 4.8 V (2.2 kg cm at 6 V)
rud_slip = cpl['rudder']['slip_mNm'] * 1e-3
inner_pip = cpl['rudder_pip_friction_mNm'] * 1e-3 / 2
servo_load = rud_slip + inner_pip              # the most the servo can ever be asked: the coupling slips first
d = 2.0e-3; L_spoke = 62e-3; Gs = 80e9
J = math.pi * d ** 4 / 32
R['steering'] = dict(servo_load_max_mNm=servo_load * 1e3, servo_frac=servo_load / MG90S_STALL,
                     spoke_shear_MPa=16 * servo_load / (math.pi * d ** 3) / 1e6,
                     spoke_twist_deg=math.degrees(servo_load * L_spoke / (Gs * J)))
# bevel pair: 8 teeth, module 1.0625 at the heel, 45 deg cones, face 2.0; load at the mean pitch radius
Rh, m, Bf = 4.25e-3, 1.0625e-3, 2.0e-3
Re = Rh / math.sin(math.radians(45))
Rm = Rh * (1 - Bf / (2 * Re)); mm = m * Rm / Rh
zv = 8 / math.cos(math.radians(45))
Y = 0.23                                      # Lewis form factor for ~11 virtual teeth (20 deg); short teeth are stronger
for key, T in (('at_slip', rud_slip), ('in_use', 1.5e-3)):
    Ft = T / Rm
    R['steering']['gear_Ft_%s_N' % key] = Ft
    R['steering']['gear_sigma_%s_MPa' % key] = Ft / (Bf * mm * Y) / 1e6
# transverse contact ratio of the virtual spur pair (20 deg assumed), addendum 0.85 m
rv = Rh / math.cos(math.radians(45)); ra = rv + 0.85 * m; rb = rv * math.cos(math.radians(20))
R['steering']['contact_ratio'] = 2 * (math.sqrt(ra ** 2 - rb ** 2) - rv * math.sin(math.radians(20))) / (math.pi * m * math.cos(math.radians(20)))
R['steering']['servo_sweep_s'] = 0.1 * 40 / 60             # MG90S 0.1 s / 60 deg, -20 -> +20

# ---------------------------------------------------------------- propeller shaft
PULL = cpl['prop']['pull_N']
mu_w = 0.25                                    # PETG on PETG, wet
r_pip = 2 / 3 * 1.0e-3                         # 2 mm pip, uniform pressure
ro, ri = 2.3e-3, 1.075e-3                      # prop boss 4.6 OD on the bushing face, shaft hole 2.15
r_boss = 2 / 3 * (ro ** 3 - ri ** 3) / (ro ** 2 - ri ** 2)
ops = cpl['prop_ops']
shaft = {}
for case, key, sel in (('cruise 8.4 V', '8.4V_attached', 'cruise'), ('held still 8.4 V', '8.4V_attached', 'bollard'),
                       ('cruise 7.4 V', '7.4V_attached', 'cruise'), ('held still 7.4 V', '7.4V_attached', 'bollard')):
    o = ops[key][sel]
    Fax = PULL + o['T']                       # magnets pull forward, thrust pushes forward
    w = o['rpm'] * 2 * math.pi / 60
    row = dict(rpm=o['rpm'], thrust_N=o['T'], prop_Q_mNm=o['Q'] * 1e3, axial_N=Fax)
    for where, r_ in (('pip', r_pip), ('boss', r_boss)):
        f = Fax * mu_w * r_ * 1e3
        row['%s_friction_mNm' % where] = f
        row['%s_total_mNm' % where] = o['Q'] * 1e3 + f
    row['boss_pressure_MPa'] = Fax / (math.pi * (ro ** 2 - ri ** 2)) / 1e6
    row['boss_PV'] = row['boss_pressure_MPa'] * w * r_boss
    shaft[case] = row
R['shaft'] = shaft
R['coupling_slip_mNm'] = cpl['prop']['slip_mNm']
Tmax = R['coupling_slip_mNm'] * 1e-3
R['shaft_torsion_MPa'] = 16 * Tmax / (math.pi * d ** 3) / 1e6
R['prop_dflat_bearing_MPa'] = Tmax / (0.6e-3) / (0.6e-3 * 8e-3) / 1e6     # torque through the 0.25 deep flat, ~8 mm engaged

# held still / cruising: motor torque = propeller torque + shaft friction; the coupling carries motor torque
# minus the inner pip's friction
INNER = cpl['prop_pip_friction_mNm'] * 1e-3 / 2
DRAG = lambda V: 0.2889 * (V / 0.5) ** 2


def solve_point(volts, r_fric, V=None):
    def at(V):
        lo, hi = 100.0, 9000.0
        for _ in range(50):
            n = 0.5 * (lo + hi); T, Q = prop(n, V, False); f = (PULL + T) * mu_w * r_fric
            lo, hi = (n, hi) if motor_T(n, volts) > Q + f + INNER else (lo, n)
        return n, T
    if V is None:                                  # cruise: thrust = drag
        lo, hi = 0.05, 3.0
        for _ in range(30):
            Vm = 0.5 * (lo + hi); n, T = at(Vm)
            lo, hi = (Vm, hi) if T > DRAG(Vm) else (lo, Vm)
        V = Vm
    n, T = at(V)
    return dict(V=V, rpm=n, thrust_N=T, coupling_mNm=(motor_T(n, volts) - INNER) * 1e3)


solved = {}
for volts in (7.4, 7.56, 8.4):
    for where, r_ in (('pip', r_pip), ('boss', r_boss)):
        solved['%.2f V %s held' % (volts, where)] = solve_point(volts, r_, 0.0)
        solved['%.2f V %s cruise' % (volts, where)] = solve_point(volts, r_)
R['shaft_solved'] = solved

json.dump(R, open(os.path.join(HERE, 'mechanism.json'), 'w'), indent=1, default=float)

# ---------------------------------------------------------------- print
print('syringe %.2f mL, lead angle %.2f deg, friction angle %s' % (R['syringe_mL'], R['lead_angle_deg'], R['friction_angle_deg']))
for k, v in bal.items():
    print('%-20s push %5.1f N pull %4.1f N  T %5.1f mN m (%.0f%% rated, %.0f%% stall)  %3.0f rpm  stroke %4.1f s  %.2f A' % (
        k, v['push_N'], v['pull_N'], v['torque_mNm'], 100 * v['frac_rated'], 100 * v['frac_stall'], v['rpm'], v['stroke_s'], v['current_A']))
print('stall push %.0f N, bolt Euler %.0f N, nut pocket %.1f MPa' % (R['stall_force_N'], R['bolt_euler_N'], R['nut_pocket_MPa']))
print('steering', {k: round(v, 3) for k, v in R['steering'].items()})
for k, v in shaft.items():
    print(k, {a: round(b, 2) for a, b in v.items()})
for k, v in solved.items():
    print(k, {a: round(b, 2) for a, b in v.items()})
print('slip %.1f mN m, shaft torsion %.1f MPa, prop D-flat bearing %.1f MPa' % (R['coupling_slip_mNm'], R['shaft_torsion_MPa'], R['prop_dflat_bearing_MPa']))

# ---------------------------------------------------------------- figure
plt.rcParams.update({'font.size': 7})
fig, axs = plt.subplots(1, 2, figsize=(7.4, 2.9), dpi=200)
ax = axs[0]
deps = np.linspace(0, 10, 41)
for fr, mu, ls, c in ((5, 0.15, '-', 'tab:blue'), (10, 0.15, '-', 'tab:orange'), (10, 0.30, '--', 'tab:red')):
    T = [(screw_torque(fr + RHO * G * h * A_PL, mu) + (fr + RHO * G * h * A_PL) * 0.3 * COLLAR_RM) * 1e3 for h in deps]
    ax.plot(deps, T, ls, color=c, label='seal %d N, thread %s' % (fr, 'greased' if mu < 0.2 else 'dry'))
ax.axhline(N20_RATED * 1e3, color='k', lw=0.8, ls=':'); ax.text(0.2, N20_RATED * 1e3 + 1.2, 'N20 rated 34 mN m', fontsize=6)
ax.axhline(N20_STALL * 1e3, color='k', lw=0.8); ax.text(0.2, N20_STALL * 1e3 + 1.2, 'N20 stall 96 mN m', fontsize=6)
ax.set_ylim(0, 105); ax.set_xlabel('depth (m)'); ax.set_ylabel('torque to empty a syringe (mN m)')
ax.set_title('MECH-01  Ballast drive: screw + collar torque'); ax.legend(fontsize=6, loc='center right'); ax.grid(alpha=0.3)
ax = axs[1]
labels, vals, cols = [], [], []
for volts, vl in ((7.4, '7.4 V'), (7.56, '8.4 V x 90%'), (8.4, '8.4 V')):
    for mode in ('cruise', 'held'):
        for where, c in (('pip', 'tab:green'), ('boss', 'tab:orange')):
            labels.append('%s\n%s' % (vl, 'held still' if mode == 'held' else 'cruise') if where == 'pip' else '')
            vals.append(solved['%.2f V %s %s' % (volts, where, mode)]['coupling_mNm']); cols.append(c)
x = np.arange(len(vals)) + np.repeat(np.arange(len(vals) // 2), 2) * 0.6
ax.bar(x, vals, 0.9, color=cols)
for xi, v in zip(x, vals):
    ax.text(xi, v + 0.2, '%.1f' % v, ha='center', fontsize=5)
ax.axhline(R['coupling_slip_mNm'], color='tab:red', lw=1)
ax.text(x[-1] + 0.6, R['coupling_slip_mNm'] - 1.0, 'slips\n%.1f' % R['coupling_slip_mNm'], color='tab:red', fontsize=6, ha='left')
ax.set_xticks(x[::2] + 0.5); ax.set_xticklabels([l for l in labels if l], fontsize=5)
ax.bar([0], [0], color='tab:green', label='thrust on the 2 mm pip'); ax.bar([0], [0], color='tab:orange', label='thrust on the prop boss')
ax.set_ylim(0, 19); ax.set_xlim(x[0] - 0.8, x[-1] + 2.2)
ax.set_ylabel('torque through the coupling (mN m)')
ax.set_title('MECH-02  Propeller coupling load, motor-limited'); ax.legend(fontsize=5.5, loc='upper left'); ax.grid(axis='y', alpha=0.3)
fig.tight_layout(); fig.savefig(os.path.join(HERE, 'MECH-01_ballast_and_shaft.png')); plt.close(fig)

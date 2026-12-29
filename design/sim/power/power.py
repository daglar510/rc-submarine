"""Power budget: battery current per mode, run time, peak current vs fuse/wires/drivers, charging time,
heat inside the hull. Propeller from the motor + propeller model in ../coupling (thrust = CFD drag)."""
import json, math, os, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'coupling'))
from coupling import prop, KE, RM, I0                     # noqa: E402

CAP_AH, V_NOM, USABLE = 2.2, 7.4, 0.80        # 2S 2200 mAh 35C; 80 % used down to the 6.5 V surfacing limit
R_DRV = 0.565                                  # DRV8871 high + low side on-resistance (datasheet typical)
FRIC = 0.46e-3 + 1.04e-3                       # inner pip + outer pip friction at cruise (mechanism check)
ETA_BUCK = 0.88                                # MP1584, 7.4 -> 5 V at 0.1-0.5 A
drag = lambda V: 0.2889 * (V / 0.5) ** 2

# 5 V loads (A): (low, high) typical ranges
L5 = dict(xiao_wifi=(0.10, 0.16), servo_idle=(0.006, 0.010), servo_moving=(0.12, 0.25), servo_stall=0.70,
          xiao_peak=0.35)
N20_R, TB_R = 6.0 / 0.67, 1.0                  # N20 winding (6 V / 0.67 A stall) + TB6612 on-resistance
N20_RUN_A = (0.10, 0.21)                       # per motor at the motor, from the mechanism check


def prop_point(duty, vb):
    """Cruise at PWM duty: motor sees duty*vb on average. Battery current = duty * motor current."""
    v = duty * vb
    lo, hi = 0.02, 3.0
    for _ in range(30):
        V = 0.5 * (lo + hi)
        a, b = 50.0, 9000.0
        for _ in range(45):
            n = 0.5 * (a + b); w = n * 2 * math.pi / 60
            i = (v - KE * w) / (RM + R_DRV)
            a, b = (n, b) if KE * (i - I0) > prop(n, V, False)[1] + FRIC else (a, n)
        T = prop(n, V, False)[0]
        lo, hi = (V, hi) if T > drag(V) else (lo, V)
    w = n * 2 * math.pi / 60
    i = (v - KE * w) / (RM + R_DRV)
    return dict(duty=duty, V=V, rpm=n, I_motor=i, I_batt=duty * i, P_batt=vb * duty * i,
                P_thrust=drag(V) * V, P_motor_cu=i * i * RM, P_drv=i * i * R_DRV)


def batt_from_5v(i5, vb=V_NOM):
    return 5.0 * i5 / ETA_BUCK / vb


res = dict(prop={})
for vb in (7.4, 8.4):
    for d in (0.3, 0.5, 0.7, 0.9):
        res['prop']['%.1f_%d' % (vb, d * 100)] = prop_point(d, vb)
for k, v in res['prop'].items():
    print(k, {a: round(b, 3) for a, b in v.items()})

# ---------------------------------------------------------------- modes (battery current, A, low/high)
base = [batt_from_5v(L5['xiao_wifi'][j] + L5['servo_idle'][j]) for j in (0, 1)]
steer = [batt_from_5v(0.3 * L5['servo_moving'][j]) for j in (0, 1)]                 # servo moving 30 % of the time
ballast = [2 * 0.7 * N20_RUN_A[j] for j in (0, 1)]                                   # both N20s at 70 % duty
modes = {
    'Surface idle (Wi-Fi on)': [base[0], base[1]],
    'Ballast moving (both N20s)': [base[0] + ballast[0], base[1] + ballast[1]],
    'Cruise 50 % throttle': [base[0] + steer[0] + res['prop']['7.4_50']['I_batt'], base[1] + steer[1] + res['prop']['7.4_50']['I_batt']],
    'Cruise 90 % throttle (cap)': [base[0] + steer[0] + res['prop']['7.4_90']['I_batt'], base[1] + steer[1] + res['prop']['7.4_90']['I_batt']],
}
usable = CAP_AH * USABLE
res['modes'] = {k: dict(I=v, runtime_min=[usable / v[1] * 60, usable / v[0] * 60]) for k, v in modes.items()}
# a pool session: 40 % idle, 30 % at 50 %, 20 % at 90 %, ballast 2 x 13 s every 3 min (~14 %), steering included
mix = dict(idle=0.40, half=0.30, full=0.20, ballast=0.10)
I_mix = [mix['idle'] * modes['Surface idle (Wi-Fi on)'][j] + mix['half'] * modes['Cruise 50 % throttle'][j] +
         mix['full'] * modes['Cruise 90 % throttle (cap)'][j] + mix['ballast'] * modes['Ballast moving (both N20s)'][j] for j in (0, 1)]
res['mission'] = dict(mix=mix, I=I_mix, runtime_min=[usable / I_mix[1] * 60, usable / I_mix[0] * 60])

# ---------------------------------------------------------------- peaks
vb = 8.4
prop_stall_m = 0.9 * vb / (RM + R_DRV)                 # jammed propeller at the 90 % cap
peak = dict(prop_jammed_batt=0.9 * prop_stall_m, prop_jammed_motor=prop_stall_m,
            n20_stall_batt_each=0.7 * (0.7 * vb / (N20_R + TB_R)),
            servo_stall_batt=batt_from_5v(L5['servo_stall'], vb), xiao_peak_batt=batt_from_5v(L5['xiao_peak'], vb))
peak['all_at_once'] = peak['prop_jammed_batt'] + 2 * peak['n20_stall_batt_each'] + peak['servo_stall_batt'] + peak['xiao_peak_batt']
peak['five_volt_rail_max_A'] = L5['servo_stall'] + L5['xiao_peak']
peak['battery_35C_A'] = 35 * CAP_AH
res['peak'] = peak
# DRV8871 heat at the highest steady current (8.4 V, 90 %, cruise) and in a jam
i_hi = res['prop']['8.4_90']['I_motor']
res['drv'] = dict(I_cruise=i_hi, P_cruise=i_hi ** 2 * R_DRV, I_jam=prop_stall_m, P_jam=prop_stall_m ** 2 * R_DRV)

# ---------------------------------------------------------------- heat in the sealed hull
p = res['prop']['7.4_90']
heat = p['P_motor_cu'] + p['P_drv'] + 0.15 * p['P_batt'] + 5 * (L5['xiao_wifi'][1] + 0.3 * L5['servo_moving'][1]) / ETA_BUCK
A_t = math.pi * 0.050 * 0.410
R_th = 0.002 / (0.19 * A_t) + 1 / (5.0 * A_t)          # acrylic wall + still air inside (h ~ 5 W/m2K); water side negligible
res['heat'] = dict(W=heat, R_KW=R_th, dT_air=heat * R_th)

# ---------------------------------------------------------------- charging
ch = {}
for lab, pin in (('receiver 5 V 1 A', 5.0), ('receiver 5 V 2 A', 10.0)):
    i_cc = min(1.5, pin * 0.90 / 7.9)                     # IP2326 ~90 %, mean pack voltage 7.9 V in CC
    ch[lab] = dict(I_charge=i_cc, hours_to_90pct=CAP_AH * 0.9 / i_cc + 0.4)   # + ~0.4 h constant-voltage tail
res['charge'] = ch
json.dump(res, open(os.path.join(HERE, 'power.json'), 'w'), indent=1, default=float)

for k, v in res['modes'].items():
    print('%-30s %.3f-%.3f A  %4.0f-%4.0f min' % (k, v['I'][0], v['I'][1], v['runtime_min'][0], v['runtime_min'][1]))
print('mission %.3f-%.3f A  %4.0f-%4.0f min' % (I_mix[0], I_mix[1], *res['mission']['runtime_min']))
print('peak', {k: round(v, 2) for k, v in peak.items()})
print('drv', {k: round(v, 2) for k, v in res['drv'].items()})
print('heat', {k: round(v, 2) for k, v in res['heat'].items()})
print('charge', ch)

# ---------------------------------------------------------------- figure
plt.rcParams.update({'font.size': 7})
fig, axs = plt.subplots(1, 2, figsize=(7.4, 2.9), dpi=200)
ax = axs[0]
ds = np.linspace(0.2, 0.9, 15)
for vb, c in ((7.4, 'tab:blue'), (8.4, 'tab:orange')):
    pts = [prop_point(d, vb) for d in ds]
    ax.plot(ds * 100, [q['I_batt'] for q in pts], color=c, label='battery current, %.1f V' % vb)
    ax2 = ax.twinx() if vb == 7.4 else ax2
    ax2.plot(ds * 100, [q['V'] for q in pts], color=c, ls='--', lw=0.9)
ax.set_xlabel('propeller throttle (% PWM)'); ax.set_ylabel('battery current, propeller only (A)')
ax2.set_ylabel('cruise speed (m/s), dashed'); ax.set_ylim(0, 1.3); ax2.set_ylim(0, 1.3)
ax.legend(fontsize=6, loc='upper left'); ax.grid(alpha=0.3)
ax.set_title('PWR-01  Propeller current and speed vs throttle')
ax = axs[1]
names = list(res['modes'].keys()) + ['Pool session mix']
lo = [res['modes'][n]['runtime_min'][0] for n in names[:-1]] + [res['mission']['runtime_min'][0]]
hi = [res['modes'][n]['runtime_min'][1] for n in names[:-1]] + [res['mission']['runtime_min'][1]]
y = np.arange(len(names))
ax.barh(y, hi, color='tab:blue', alpha=0.35, label='light loads')
ax.barh(y, lo, color='tab:blue', label='heavy loads')
for yi, a, b in zip(y, lo, hi):
    ax.text(b + 10, yi, '%.0f-%.0f min' % (a, b) if b < 1000 else '%.0f-%.0f h' % (a / 60, b / 60), va='center', fontsize=6)
ax.set_yticks(y); ax.set_yticklabels(names, fontsize=6); ax.invert_yaxis()
ax.set_xlabel('run time on 80 % of 2200 mAh (min)'); ax.set_xscale('log'); ax.set_xlim(50, 3000)
ax.set_title('PWR-02  Run time by mode'); ax.legend(fontsize=6, loc='upper center', bbox_to_anchor=(0.5, -0.2), ncol=2); ax.grid(axis='x', alpha=0.3)
fig.tight_layout(); fig.savefig(os.path.join(HERE, 'PWR-01_current_and_runtime.png')); plt.close(fig)

"""Start-up slip of the propeller coupling, rudder lag, and the figures (reads coupling.json)."""
import json, os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from coupling import prop, motor_T, KE, RM, I0, rudder_moment, HERE

res = json.load(open(os.path.join(HERE, 'coupling.json')))
P, Rr = res['prop'], res['rudder']

# coupling curves as functions of the angle between the discs (periodic, odd)
def curve(d, period):
    a = np.radians(d['curve_deg']); t = np.array(d['curve_mNm']) * 1e-3
    def f(x):
        x = np.mod(x + period / 2, period) - period / 2
        return np.sign(x) * np.interp(np.abs(x), a, np.abs(t))
    return f
Tprop = curve(P, np.pi)          # 2 pole pairs: period 180 deg
Trud = curve(Rr, 2 * np.pi)

# ---------------------------------------------------------------- start-up (propeller)
# inertias, kg m^2 (estimates; see the notes)
J_MAG = 4 * 0.44e-3 * (4.57e-3) ** 2 + 4 * 0.5 * 0.44e-3 * (2.5e-3) ** 2
J_DISC = 0.5 * 1.0e-3 * (8.25e-3) ** 2 * 0.8
J_ROTOR = (3e-7, 1e-6)                           # 380-size armature: low / high estimate
J_PROP = 4 * (0.29e-3 + 0.16e-3) * 116.3e-6      # 4 blades 0.29 g + 0.16 g entrained water, k^2 = 116 mm^2
J_OUT = J_DISC + J_MAG + J_PROP
q_rpm = np.arange(0, 6001, 100)
q_tab = np.array([prop(max(n, 1), 0.0, False)[1] for n in q_rpm])     # bollard, attached polar (the higher torque)
FRIC = res['prop_pip_friction_mNm'] * 1e-3 / 2                          # each disc's pip carries half


def startup(volts, ramp, J_in, t_end=0.6, dt=2e-5):
    th_i = th_o = w_i = w_o = 0.0
    dmax = 0.0
    for k in range(int(t_end / dt)):
        t = k * dt
        v = volts * min(1.0, t / ramp) if ramp > 0 else volts
        tm = KE * ((v - KE * w_i) / RM - I0 * (w_i > 0))
        tc = Tprop(th_i - th_o)
        q = np.interp(w_o * 60 / (2 * np.pi), q_rpm, q_tab)
        w_i += dt * (tm - tc - FRIC * np.sign(w_i)) / J_in
        w_o += dt * (tc - q - FRIC * np.sign(w_o)) / J_OUT
        th_i += w_i * dt; th_o += w_o * dt
        dmax = max(dmax, th_i - th_o)
        if th_i - th_o > np.radians(90):          # past the peak and into the next pole: slipped
            return dict(slip=True, t=t, dmax=np.degrees(dmax))
    return dict(slip=False, dmax=np.degrees(dmax), rpm=w_o * 60 / 2 / np.pi)


st = {}
for J_in in J_ROTOR:
    for ramp in (0.0, 0.05, 0.1, 0.2, 0.3):
        r = startup(8.4, ramp, J_in + J_DISC + J_MAG)
        st['J%.0e_ramp%.2f' % (J_in, ramp)] = r
        print('J_rotor %.0e  ramp %.2f s  ->  %s' % (J_in, ramp, r))

# ---------------------------------------------------------------- rudder lag
FR_RUD = res['rudder_pip_friction_mNm'] * 1e-3 / 2 + 0.2e-3   # outer pip only (the servo turns the inner one) + assumed 0.2 mN m for the bevel pair and hinge
a = np.radians(np.linspace(0, 45, 451))
t_rise = np.array([Trud(x) for x in a])
lag_of = lambda m: np.degrees(np.interp(m, t_rise, a))       # coupling angle needed to pass moment m
dead = lag_of(FR_RUD)
lag = {}
for V in (0.5, 0.8, 1.2):
    rows = []
    for cmd in (5, 10, 15, 20):
        r = cmd
        for _ in range(50):                                   # rudder angle = command - lag(hinge moment + friction)
            r = cmd - lag_of(rudder_moment(V, max(r, 0.1)) + FR_RUD)
        rows.append((cmd, r))
    lag[str(V)] = rows
print('rudder dead band +/- %.1f deg (friction %.2f mN m)' % (dead, FR_RUD * 1e3))
for V, rows in lag.items():
    print('V %s m/s:' % V, ', '.join('%g -> %.1f' % rw for rw in rows))

json.dump(dict(startup=st, J_out=J_OUT, J_rotor=J_ROTOR, J_disc_mag=J_DISC + J_MAG, rudder_deadband_deg=dead,
               rudder_friction_mNm=FR_RUD * 1e3, rudder_lag=lag), open(os.path.join(HERE, 'dynamics.json'), 'w'), indent=1, default=float)

# ---------------------------------------------------------------- figures
plt.rcParams.update({'font.size': 7})
fig, axs = plt.subplots(1, 2, figsize=(7.4, 2.9), dpi=200)
ax = axs[0]
ax.plot(P['curve_deg'], -np.array(P['curve_mNm']), color='tab:blue', label='propeller (4 magnets, r 4.57)')
ax.plot(Rr['curve_deg'], -np.array(Rr['curve_mNm']), color='tab:orange', label='rudder (2 magnets, r 3.6 / 4.375)')
ax.axhline(0, color='0.6', lw=0.5)
for d, c in ((P, 'tab:blue'), (Rr, 'tab:orange')):
    ax.annotate('%.1f mN m' % d['slip_mNm'], (d['slip_angle_deg'], d['slip_mNm']), (6, 2), textcoords='offset points', color=c)
ax.set_xlabel('twist between the discs (deg)'); ax.set_ylabel('restoring torque (mN m)'); ax.set_ylim(0, 18.5)
ax.set_title('CPL-01  Torque vs twist, gap 2.7 mm, N35'); ax.legend(fontsize=6); ax.grid(alpha=0.3)
ax = axs[1]
ax.plot(P['gap_mm'], P['gap_slip_mNm'], 'o-', ms=2.5, color='tab:blue', label='propeller')
ax.plot(Rr['gap_mm'], Rr['gap_slip_mNm'], 'o-', ms=2.5, color='tab:orange', label='rudder')
ax.axvline(2.7, color='tab:red', lw=0.8, ls='--'); ax.text(2.73, ax.get_ylim()[1] * 0.92, 'as built 2.7', color='tab:red', fontsize=6)
ax.set_xlabel('magnet-to-magnet gap (mm)'); ax.set_ylabel('slip torque (mN m)')
ax.set_title('CPL-02  Slip torque vs gap'); ax.legend(fontsize=6); ax.grid(alpha=0.3)
fig.tight_layout(); fig.savefig(os.path.join(HERE, 'CPL-01_torque_and_gap.png')); plt.close(fig)

fig, axs = plt.subplots(1, 2, figsize=(7.4, 2.9), dpi=200)
ax = axs[0]
rpms = res['rpms']
for k, ls, lab in (('attached_V0.0', '-', 'prop held still (attached flow)'), ('stalled_V0.0', '--', 'prop held still (stalled blades)'),
                   ('attached_V0.5', ':', 'prop at 0.5 m/s')):
    ax.plot(rpms, res['prop_curves'][k], color='k', ls=ls, lw=0.9, label=lab)
for v, c in ((6.0, 'tab:green'), (7.4, 'tab:purple'), (8.4, 'tab:brown')):
    n = np.linspace(0, KE and (v - I0 * RM) / KE * 60 / 2 / np.pi, 50)
    ax.plot(n, [motor_T(x, v) * 1e3 for x in n], color=c, lw=0.9, label='motor %.1f V' % v)
ax.axhline(P['slip_mNm'], color='tab:red', lw=1.0); ax.text(300, P['slip_mNm'] + 0.6, 'coupling slips', color='tab:red', fontsize=6)
ax.set_ylim(0, 30); ax.set_xlim(0, 6000)
ax.set_xlabel('propeller speed (rpm)'); ax.set_ylabel('torque (mN m)')
ax.set_title('CPL-03  Propeller demand vs motor and coupling'); ax.legend(fontsize=5.5, loc='upper right'); ax.grid(alpha=0.3)
ax = axs[1]
ramps = [0.0, 0.05, 0.1, 0.2, 0.3]
for J_in, c in zip(J_ROTOR, ('tab:red', 'tab:blue')):
    d = [st['J%.0e_ramp%.2f' % (J_in, rp)]['dmax'] for rp in ramps]
    ax.plot(ramps, np.minimum(d, 90), 'o-', ms=3, color=c, label='rotor inertia %.0e kg m2' % J_in)
ax.axhline(P['slip_angle_deg'], color='k', lw=0.8, ls='--'); ax.text(0.15, P['slip_angle_deg'] + 2, 'peak torque: beyond this it slips', fontsize=6)
ax.set_xlabel('throttle ramp, 0 to full 8.4 V (s)'); ax.set_ylabel('largest twist during start-up (deg)')
ax.set_title('CPL-04  Start-up from rest'); ax.legend(fontsize=6); ax.grid(alpha=0.3); ax.set_ylim(0, 95)
fig.tight_layout(); fig.savefig(os.path.join(HERE, 'CPL-02_prop_demand_startup.png')); plt.close(fig)

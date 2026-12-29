# Magnetic couplings through the rear cap

Scripts: `coupling.py` (magnet model, gap sweep, propeller and rudder loads), `dynamics.py` (start-up and
rudder lag, figures). Results: `coupling.json`, `dynamics.json`.

## Method

- **Magnets:** 5 × 3 mm N35 discs, axially magnetised, Br 1.18 T. Each pole face is a sheet of magnetic
  charge, split into polar cells; the cells attract and repel like point charges. The model is exact for
  ideal magnets. Checked against the closed-form on-axis field of one magnet: within 0.5 % at 2.7 mm. The
  coarse and fine meshes differ by 0.5 % in torque.
- **Geometry** (from `build_cartridge_sub.py`):

| | Inner disc (dry) | Outer disc (wet) | Poles |
|---|---|---|---|
| Propeller | 4 magnets at r 4.57 mm | 4 at r 4.57 mm | alternate (guide step 2): 2 pole pairs |
| Rudder | 2 at r 3.6 mm | 2 at r 4.375 mm | one up, one down: 1 pole pair |

  The facing magnet faces are 2.7 mm apart: 1.5 mm cap floor, 0.5 and 0.6 mm running clearances, 0.1 mm
  recess.
- **Propeller demand:** blade-element and momentum model of the printed propeller: 4 flat blades, 9 mm chord,
  1.8 mm thick, 25° pitch, r 3.5–17 mm, in the duct. Two section models bound the real one:
  - attached flow, which gives the higher torque at rest;
  - stalled blades.
  Hull drag is from the CFD (0.289 N at 0.5 m/s, scaled with speed²).
- **Motor:** Motorobit 380. Shop data: 3800 rpm at 6 V, 7600 at 12 V, 2.3 A stall at 6 V, 0.15 A no-load.
  That gives Ke = 15.1 mN·m/A, R = 2.6 Ω, and stall torque 32 / 41 / 46 mN·m at 6 / 7.4 / 8.4 V.
- **Rudder demand:** hinge moment of the 24 × 20 mm rudder, hinged at 20 % chord, as a low-aspect-ratio plate.
  Friction: the outer thrust pip (pull × 0.3 × 2/3 × 1 mm) plus an assumed 0.2 mN·m for the bevel pair and
  hinge. The inner pip's friction is turned by the servo directly, not through the coupling.

## Results

| | Propeller | Rudder |
|---|---|---|
| Slip torque at 2.7 mm gap | **16.0 mN·m** at 45° twist | **3.9 mN·m** at 45° twist |
| Pull between the discs | 4.6 N | 2.2 N |
| Slip torque at 2.5 / 3.0 mm gap | 17.8 / 13.5 mN·m | 4.4 / 3.4 mN·m |
| Earlier design estimate (CARTRIDGE-DESIGN.md) | 15 mN·m, 4.5 N | 3.9 mN·m, 2.3 N |

The rudder's outer magnets sit further out than the inner ones (4.375 vs 3.6 mm). That costs nothing: with
both at 3.6 mm it would be 3.84 mN·m.

**Propeller in steady running.** Operating point where motor torque meets propeller torque:

| Battery | Cruise speed | rpm | Torque | Held still: rpm / torque / thrust |
|---|---|---|---|---|
| 6.0 V | 0.89 m/s | 2750 | 6.3–6.4 mN·m | 2580–2730 / 6.5–7.8 mN·m / 0.9–1.6 N |
| 7.4 V | 1.00–1.07 m/s | 3310–3380 | 8.7–9.3 mN·m | 3100–3300 / 9.4–11.3 mN·m / 1.3–2.3 N |
| 8.4 V (full) | 1.09–1.19 m/s | 3700–3810 | 10.6–11.5 mN·m | 3440–3680 / 11.7–13.9 mN·m / 1.5–2.9 N |

The highest demand is 13.9 mN·m, plus 0.5 mN·m at the outer pip, held still at full battery. That is 90 % of
the slip torque, so **steady running never slips, but the margin at full battery is small** (CPL-03). The
propeller torque reaches the slip torque only at 3700–4400 rpm. The loaded motor cannot reach that.

**Propeller start-up from rest.** Two-inertia model: motor side 3.7–10.7 × 10⁻⁷ kg·m², propeller side
2.8 × 10⁻⁷ kg·m² (including entrained water). The coupling is the spring between them.

- A full-battery step from rest slips the coupling within 15 ms if the motor's armature is light
  (3 × 10⁻⁷ kg·m²). It does not slip with a heavy one (1 × 10⁻⁶).
- With any throttle ramp of **0.05 s or longer**, it never slips. The largest twist is then 32°, below the 45° peak
  (CPL-04).

**Rudder.**

- The hinge moment is at most 0.48 mN·m at 20° and 0.8 m/s, and about 1.1 mN·m at 1.2 m/s.
- With 0.42 mN·m of friction, the coupling has to twist **±2.6°** before the rudder moves (dead band).
- Under load it lags further. Commanded vs real rudder angle:

| Servo command | 0.5 m/s | 0.8 m/s | 1.2 m/s |
|---|---|---|---|
| 5° | 2.3° | 2.3° | 2.1° |
| 10° | 7.1° | 6.8° | 6.3° |
| 20° (firmware limit) | 16.5° | 15.4° | 13.7° |

The rudder coupling has 1 pole pair, so after a hard knock it can only snap back to the right angle, never
180° off.

## Findings

1. **Both couplings carry their loads.** The propeller needs at most 90 % of its 16.0 mN·m slip torque. The
   rudder needs at most about 40 % of its 3.9 mN·m.
2. **Ramp the propeller throttle.** A 0.05 s ramp from 0 to full prevents start-up slip; use 0.2 s for margin.
   The bench test already says to raise the throttle slowly. The dive firmware must ramp too.
3. **Cap the propeller at 90 % duty.** Earlier I planned to cap it at about 4500 rpm. The motor cannot pull
   the propeller past 3800 rpm in water, but shaft friction adds to the load. With the thrust on the propeller
   boss, the full-battery held-still case reaches 15.8 of 16.0 mN·m (see `../mechanism/MECHANISM-results.md`).
   A 90 % duty cap keeps at least 15 % margin. Still check on the bench with the sub held in water: full
   throttle from a ramp must not make the coupling click.
4. **The gap matters most.** Each 0.25 mm of extra gap costs about 2 mN·m of propeller slip torque
   (CPL-02). If the magnets sit 0.3 mm deeper than drawn, the steady margin is gone. Magnets glued flush (guide
   steps 2–6) keep it.
5. **The rudder lags its command.** At ±20° on the servo the rudder reaches about ±14–16° in motion, with a
   ±2.6° dead band near centre. Steering still works. A larger servo limit could recover the angle, but the
   tail was only swept clear to ±20°, so check that first.

## Limits

- Br of N35 is 1.17–1.21 T; slip torque scales with Br², so ±3 %.
- The propeller section model is the largest uncertainty (thick flat plate at Re 3–6 × 10⁴). The two polars
  bound it. Duct effects are not modelled.
- Rotor inertia and friction coefficients are estimates. The start-up result holds for the light rotor, which
  is the worst case.
- Battery sag and driver current limits are ignored; both lower the motor torque, so the real margin is
  larger.

## Figures

- `CPL-01_torque_and_gap.png`: torque vs twist (CPL-01) and slip torque vs gap (CPL-02).
- `CPL-02_prop_demand_startup.png`: propeller demand vs motor lines and the slip limit (CPL-03), and start-up
  twist vs throttle ramp (CPL-04).

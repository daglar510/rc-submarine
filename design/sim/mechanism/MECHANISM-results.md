# Mechanism checks

Script: `mechanism.py` (results in `mechanism.json`, figure `MECH-01_ballast_and_shaft.png`). Geometry from
`build_cartridge_sub.py`; coupling and propeller numbers from `../coupling/`.

Part data:
- **N20 6 V 300 rpm:** typical shop data, 0.35 kg·cm rated, 0.98 kg·cm stall, 0.67 A stall. The seller gave no
  datasheet.
- **MG90S:** 1.8 kg·cm at 4.8 V, 0.1 s per 60°.
- **Syringe:** 5 mL, 12.0 mm bore, 45 mm stroke, 5.09 mL.

## 1. Ballast drive (N20 → M5 bolt → nut carrier → syringe plunger)

**Loads.**
- To empty a syringe, the plunger is pushed against its seal friction and the water.
- To fill one, the plunger is pulled out against the seal, and the water helps.
- The push goes into the PETG bulkhead through the coupler collar (5.4 mm OD), so that rubbing counts too.
- The pull goes into the N20 shaft through the glued coupler.

Thread torque: T = F·(d₂/2)·(tan λ + μ′)/(1 − μ′ tan λ), with M5 d₂ = 4.48 mm, lead 0.8 mm, μ′ = μ/cos 30°. Collar
friction: F·0.3·2.1 mm.

| Depth | Seal friction | Push / pull (N) | Torque, greased (mN·m) | Torque, dry (mN·m) | Share of N20 rated | Full stroke |
|---|---|---|---|---|---|---|
| 0 m | 5 N | 5.0 / 5.0 | 5.8 | 7.8 | 17–23 % | 12 s |
| 2 m | 5 N | 7.2 / 2.8 | 8.3 | 11.2 | 24–33 % | 12–13 s |
| 2 m | 10 N | 12.2 / 7.8 | 14.1 | 18.9 | 41–55 % | 13–14 s |
| 5 m | 10 N | 15.5 / 4.5 | 17.9 | 24.1 | 52–70 % | 14–15 s |

- **Holds by itself.** The thread's lead angle is 3.25°, below the friction angle (9.8° greased, 19.1° dry). So water
  pressure can never turn the screw back, and the syringes keep their water with the motors off.
- **Current:** 0.10–0.21 A per motor, well inside the TB6612's 1.2 A per channel.
- **Speed:** 12–15 s for a full 5 mL stroke. The 70 % duty limit in the firmware (≈ 5.9 V from 8.4 V) keeps the
  N20s near their 6 V rating.
- **End of stroke:** a stalled N20 pushes up to 84 N into the parts. The M5 bolt would buckle only at
  9 700 N. The nut pocket sees 3.1 MPa, which is fine. But the syringe's plastic flange and thumb pad were not
  checked for 84 N, so **time-limit every move so the drive never stalls at an end.** The bench test already
  keeps the moves short.

## 2. Steering (MG90S → 2 mm spoke → magnetic coupling → 1:1 bevel pair → rudder)

The coupling slips at 3.9 mN·m, so nothing downstream can ever load the servo more than that plus the inner
pip's friction.

| Check | Value | Limit / note |
|---|---|---|
| Highest servo load | 4.1 mN·m | 2 % of MG90S stall (181 mN·m) |
| Spoke shear stress | 2.6 MPa | steel spoke: hundreds of MPa |
| Spoke twist over 62 mm | 0.12° | negligible |
| Bevel tooth bending, at coupling slip | 2.7 MPa (1.1 N at the mean pitch radius) | PETG across layers 20 MPa: 7× |
| Bevel tooth bending, normal use (1.5 mN·m) | 1.0 MPa | 20× |
| Contact ratio (8 teeth, 0.85 m addendum, 20° assumed) | 1.23 | above 1: always a tooth in mesh |
| Servo time for −20° → +20° | 0.07 s | |

The steering train is far from any strength limit. Its only weakness is the coupling's lag and dead band
(COUPLING-results, finding 5).

## 3. Propeller shaft (2 mm spoke in two PETG bushings)

The magnets pull the outer disc forward with 4.6 N, and the thrust adds to that. That forward load rubs
somewhere:
- either the 2 mm thrust pip on the cap (small radius, 0.67 mm effective),
- or the propeller boss on the aft bushing face (1.76 mm effective).

Which one touches depends on the axial play as assembled; the drawing gives 0.15 mm at the pip and 0.05 mm at the
boss.

Motor-limited operating points (the friction slows the motor, so these are not simple sums):

| Case | rpm | Thrust (N) | Coupling load, pip (mN·m) | Coupling load, boss (mN·m) | Coupling slips at |
|---|---|---|---|---|---|
| 7.4 V cruising | 3180–3280 | 1.2–1.3 | 10.1 | 11.1 | 16.0 |
| 7.4 V held still | 2950–3060 | 2.1–2.3 | 12.1 | 13.1 | 16.0 |
| 8.4 V × 90 % duty, held still | 3000–3120 | 2.2–2.4 | 12.6 | 13.6 | 16.0 |
| 8.4 V cruising | 3560–3670 | 1.5–1.6 | 12.4 | 13.4 | 16.0 |
| 8.4 V held still | 3290–3400 | 2.6–2.8 | 14.8 | **15.8** | 16.0 |

- **Shaft strength:** 10 MPa torsion at the coupling's slip torque. The propeller's D-flat bears 5.5 MPa on the
  PETG bore. Both are fine.
- **Aft bushing face:** if the boss takes the load, it sees 0.5–0.6 MPa at 0.7 m/s rubbing speed
  (PV ≈ 0.35 MPa·m/s). That is high for a plastic plain bearing; water cools it, but expect wear on that face.

## Findings

1. **The ballast drive has plenty of margin.** Even at 5 m with a stiff seal and a dry thread it needs 70 % of the
   N20's rated torque. It holds position with the power off. Grease the thread anyway: that halves the torque.
2. **Time-limit the ballast moves.** A stalled N20 pushes 84 N into the syringe; the plastic parts were not
   checked for that.
3. **The steering train is 7× to 40× below its limits** everywhere. The coupling is its weakest link, by design.
4. **The propeller coupling is at its limit in one case:** full battery, propeller held still (bollard), thrust
   on the boss: 15.8 of 16.0 mN·m. When moving, or at 7.4 V, it has 15–35 % margin. A 90 % duty cap on the
   propeller keeps at least 15 % margin in every case, for about 0.05 m/s less top speed.
5. **Watch the aft bushing face** for wear after the first runs. If the boss carries the thrust, that face rubs
   at the highest PV in the sub.

## Limits

- The N20 data are typical, not from the seller. Seal friction (5–10 N) is a typical range for 5 mL syringes;
  measure it with a spring scale if needed.
- Friction coefficients: thread 0.15 greased / 0.30 dry, PETG on PETG 0.30 dry / 0.25 wet.
- Gear stress uses the Lewis formula with an assumed 20° pressure angle; the real teeth are short (0.85 m
  addendum), which makes them stronger.

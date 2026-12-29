# Hull and cap pressure check (December build)

Scripts: `pressure.py` (hand calculations + writes and runs the MAPDL models), `post.py` (figures, `results.json`).
Solver: Ansys Mechanical APDL 2026 R1 Student, batch mode. All runs are linear-elastic at the 2 m reference
pressure (19.6 kPa) and scale linearly to other depths (×0.25 at 0.5 m, ×2.5 at 5 m).

## What was modelled

| Part | Model | Material | Loads and supports |
|---|---|---|---|
| Hull tube 50 × 46 × 410 mm | SHELL181, 15 656 nodes; static, then eigenvalue buckling | Acrylic, E 3000 MPa, ν 0.37 | External pressure on the wall; cap load p·π·25² on the end ring; ends held round by the caps |
| Bow cap + 3 mm window | PLANE183 axisymmetric, 8 146 nodes; exact profile from `build_cartridge_sub.py` | Cap PETG (E 1900, ν 0.38); window acrylic | Water on the window, bezel, flare and spigot up to the O-ring centre; tube end bears on the shoulder (r 23–24). Window bonded to the ledge r 21.4–25 (guide step 20: epoxy bead) |
| Rear cap | SOLID187 3-D, 111 330 nodes (mesh study vs 52 980) | PETG | Water on the outer face, rim, spigot to the O-ring centre, inside the open M3 holes and water ports; tube end (r 23–25) bears on the inner face |

The rear cap is rebuilt in MAPDL from the generator dimensions, because the Student install cannot read Fusion
SAT files (no CAD reader) or the cap's IGES file (tessellation errors). The rebuilt model includes the plate,
spigot, gland, both magnet wells with their 1.5 mm floors and connecting slot, water ports, M3 insert holes,
coax hole and bosses. Barb tips, pins and 0.5 mm chamfers are left out: they sit inside and carry no
pressure. Its volume is 16.59 cm³; the Fusion body is 16.90 cm³ (−1.8 %).

**Infill.** The caps were printed at 15 % infill, 4 walls (1.84 mm) and 5 top/bottom layers (1.0 mm), per
`design/print/Submarine-print-*-cap.3mf`. The 1.5 mm well floors, the window ledge and every cap wall under
3.7 mm thick print fully solid, so the solid-PETG model holds at all the stress peaks. Only the 6 mm rear
plate away from the wells is a sandwich (1 mm skins around infill). That raises its bending stress by about
1.4×, from under 0.3 MPa to about 0.45 MPa at 2 m. It is still not the peak.

## Results

| Item | 0.5 m | 2 m | 5 m | Hand check (2 m) |
|---|---|---|---|---|
| Pressure (kPa) | 4.9 | 19.6 | 49.0 | |
| Axial load each cap puts on the tube (N) | 9.6 | 38.5 | 96.2 | p·π·25² |
| Tube hoop stress at the bore (MPa) | 0.066 | 0.263 | 0.657 | 0.255 (Lamé) |
| Tube axial stress (MPa) | 0.032 | 0.128 | 0.319 | 0.127 |
| Tube radial movement (mm) | 0.0004 | 0.0016 | 0.0040 | |
| Tube buckling load factor λ1 | 107 | 26.9 | 10.7 | p_cr 0.503 MPa (long-tube formula) |
| Window von Mises (MPa) | 0.24 | 0.98 | 2.44 | 0.77 (clamped) to 1.30 (simply supported) |
| Window centre deflection (mm) | 0.004 | 0.016 | 0.040 | 0.009 to 0.034 |
| Bow cap peak von Mises (MPa) ¹ | 0.38 | 1.52 | 3.81 | |
| Bow cap O-ring seat radial movement (mm) | < 0.0001 | 0.0002 | 0.0005 | |
| Rear cap peak von Mises (MPa) ² | 0.30 | 1.21 | 3.02 | |
| Rear cap well floor, max principal (MPa) | 0.09 | 0.34 | 0.86 | 1.41 (clamped strip, upper bound) |
| Propeller-disc well floor deflection (mm) | 0.0022 | 0.0089 | 0.022 | 0.0086 (clamped strip) |
| Steering-disc well floor deflection (mm) | 0.0018 | 0.0073 | 0.018 | |
| Rear cap O-ring seat radial movement (mm) | 0.0003 | 0.0012 | 0.0029 | |

¹ At the sharp corner where the window ledge meets the coil pocket, r 21.4, y 4.0.
² At the sharp inside corner of the slot between the two wells. It grows with mesh refinement (0.96 → 1.21 MPa),
which is the sign of a sharp-corner singularity. The real printed corner is rounded by the nozzle, so the true
value is lower.

Figures: `PR-01_tube_buckling.png`, `PR-02_bowcap_window.png`, `PR-03_rearcap.png`, `PR-04_depth_limits.png`.

## Depth limits

Linear scaling from the 2 m runs. Allowables: acrylic 10 MPa long-term (craze limit; short-term tensile is about
60 MPa), printed PETG 20 MPa across layers.

| Limit | Pressure (MPa) | Depth (m) |
|---|---|---|
| Window bending, FEA | 0.200 | 20 |
| Bow cap peak, FEA (sharp corner) | 0.257 | 26 |
| Rear cap well floor, hand (clamped edge, upper bound) | 0.278 | 28 |
| Rear cap peak, FEA (sharp corner) | 0.324 | 33 |
| Tube buckling, 0.5 % out-of-round (first yield at 10 MPa) | 0.363 | 37 |
| Tube buckling, perfect tube, FEA | 0.526 | 54 |
| Tube hoop stress | 0.768 | 78 |

The window is the weakest part, at about 20 m. At 2 m every part has at least 10× margin; at 5 m, 4×.

## Findings

1. **The hull is safe to the 2 m pool depth and well beyond.** The highest stress at 2 m is 1.5 MPa, against
   20 MPa for printed PETG and 10 MPa long-term for acrylic.
2. **Tube buckling matches theory.** FEA gives λ1 = 26.9 at 2 m, so p_cr = 0.526 MPa (54 m). That is within
   5 % of the long-tube formula, 2E/(1−ν²)·(t/D_m)³ = 0.503 MPa. The mode is an oval (two lobes) over the
   full length (PR-01). The tube is longer than its critical length (278 mm), so the caps barely help.
   With 0.5 % out-of-round, the limit drops to about 37 m.
3. **Old report, corrected.** The old chapter 6 gave λ1 = 125.58 at 5 m, i.e. p_cr ≈ 6.2 MPa (≈ 630 m).
   That is 12× the classical value for this tube, so the old buckling figure was not credible. The old 22.58 MPa
   peak (5 m) was for the earlier PLA caps and 44 mm tube. The present parts peak at 3.8 MPa at 5 m. The old
   cap-load table used the 46 mm bore area (81.5 N at 5 m). The tube wall actually carries p·π·25² = 96 N,
   because water presses on the whole 50 mm end.
4. **The window bends, but only a little.** The centre moves 0.016 mm inward at 2 m, against a 3 mm thick disc.
   The epoxy line at the ledge carries it, and the stress there (≤ 1.5 MPa) is below typical epoxy-to-PETG
   bond strengths (several MPa). The 2.5 mm coil sits in a 3 mm pocket behind the window, leaving about 0.5 mm,
   so a 0.016 mm deflection cannot reach it.
5. **The magnetic coupling gap barely changes.** The 1.5 mm well floors deflect 0.009 mm at 2 m (0.022 mm at
   5 m) toward the discs. The FEA and the hand strip formula agree (0.0086 mm).
6. **O-ring seats stay put.** The gland roots move under 0.002 mm at 2 m. The O-ring squeeze is 2.7 mm gland
   for a 3.5 mm cord, about 23 % (fitted stretch of 9.7 % brings it to about 19 %). So pressure does not
   change sealing; only fit and grease do.
7. **Syringe plungers** (≈ 12 mm) feel 2.2 N of water pressure at 2 m (5.5 N at 5 m), pushing them inward.
   The M5 screw drive holds this easily; it matters for the mechanism check.

## Limits of this check

- Linear and elastic. Creep of PETG and acrylic under long dives is not modelled; the 10 MPa acrylic allowable
  covers crazing over long times.
- Out-of-round of the real tube was not measured. 0.5 % is an assumed typical extrusion tolerance.
- Printed PETG strength varies with print quality; 20 MPa across layers is a conservative value.
- Glue-line strength is not modelled; the window is assumed fully bonded on the ledge.

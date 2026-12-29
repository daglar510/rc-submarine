# Buoyancy, centre of gravity and trim (report sections 7.3–7.4)

Script: `mass_balance.py` (run `python mass_balance.py 0.15`; full output in `balance_15.txt`, numbers in `balance.json`).
Source: every body of the Fusion model `submarine-cartridge-motorobit`, with its volume, surface area and centre.
Axes: y along the hull, with the bow face at +7.6 mm and the rear tube face at −410 mm; z up.

## Method

- **Displacement.** The sealed envelope is the union of the tube, both caps, the window and the O-rings, with the inside filled. Fusion gives 834.4 cm³, centred at y = −204.4 mm. To this I add the solid parts outside the seal: tail ring and body, duct, propeller, rudder, outer coupling discs, outer magnets, shafts and screws. These add 42.3 cm³ if their 15 % infill stays dry, or 29.9 cm³ if it floods.
- **Mass.**
  - Printed PETG (1.27 g/cm³, printed as in the print files: 15 % infill, 4 walls, 5 top/bottom layers): a 1.4 mm solid skin plus 15 % of the remaining core. The ± range uses a skin of 1.0–1.7 mm.
  - Bought parts: data-sheet or shop masses with a ± range (table below).
  - Acrylic, NBR, FR4, steel, magnets and wire: CAD volume × density.
  - Always aboard: water in the hose bores (2.2 g), plus 5 ± 5 g of glue, heat-shrink and tape that are not modelled.
- **Not included.** The charging dock (removed before diving) and the antenna float. The float acts through its cable force F_line, which the report measures (Table 7.2).
- **Fluid.** Fresh water, ρ = 0.998 g/cm³.
- **Pitch.** A fully submerged body settles with its centre of gravity G directly below its centre of buoyancy B, so pitch θ = atan(Δy / BG). Δy is the front-to-back distance between G and B; BG is the height of B above G.

## Table 7.x: Mass by group (no lead, syringes empty)

| Group | Mass (g) | ± (g) | y centre (mm) | z centre (mm) |
|---|---|---|---|---|
| Pressure hull (tube, caps, window, O-rings) | 188.7 | 8.9 | −202 | 0.0 |
| Battery (2S 2200 mAh, estimate 96–134 g) | 115.0 | 15.0 | −125 | −3.8 |
| Propulsion + steering inside (RS-380, MG90S, clamps, inner couplings) | 96.5 | 3.0 | −370 | −4.4 |
| Sled front + rear (PETG) | 76.6 | 11.7 | −233 | −12.0 |
| Ballast drive (syringes, N20s, M5 bolts, carriers, hoses) | 67.6 | 2.4 | −214 | 8.3 |
| Electronics + wiring | 52.0 | 3.5 | −69 | 2.9 |
| Tail, duct, propeller, rudder (outside) | 43.0 | 4.2 | −428 | −1.4 |
| Other (hose water, glue, tape) | 10.2 | 5.0 | −102 | 3.2 |
| **Total without lead** | **649.7** | **22.6 (RSS)** | **−221.0** | **−1.7** |

## Table 7.y: Displacement and lead needed

| | Outside parts stay dry | Outside parts flood |
|---|---|---|
| Displaced volume | 876.7 cm³ | 864.3 cm³ |
| Buoyancy | 874.9 g (8.58 N) | 862.5 g (8.46 N) |
| Lead for neutral with 5 mL in the syringes | **220 ± 23 g** | **208 ± 23 g** |
| Centre of buoyancy | y −215.2, z −0.1 | y −212.1, z −0.1 |
| Lead centre needed for a level hull | y −196 mm | y −183 mm |
| Lead centre with trays A–E filled from the back (old) | y −145 mm | y −151 mm |
| Same with tray F and pad G added | y −209 mm | y −216 mm |
| BG (B above G) | 4.9 mm | 4.9 mm |

The lead spots hold: A 58 g at y −45, B 59 g at −93.5, C 32 g at −135.8, D 33 g at −163.5, E 73 g at −214.3, F 52 g at −270.5 (rear tray under the syringe barrels, stacked to 1 mm under them), G 16.5 g at −324 (stick-on pad on the sled floor under the servo, 1 mm below it). 322 g in all. F and G were added on 2026-12-22 after finding 1. Both sit in the printed sled as it is, so nothing is reprinted.

## Table 7.3 (update): Syringe states (lead set for level trim at 5 mL)

| Water in syringes | Net upward force | Pitch |
|---|---|---|
| 0 mL | +5.0 g (+0.049 N) | 5.5° bow down |
| 2.5 mL | +2.5 g (+0.025 N) | 2.6° bow down |
| 5 mL | 0 | 0° |
| 7.5 mL | −2.5 g (−0.025 N) | 2.2° bow up |
| 10 mL | −5.0 g (−0.049 N) | 4.1° bow up |

## Findings

1. **With trays A–E only, the sub would sit nose-down.** About 220 g of lead fits in trays A–E (254 g capacity). For a level hull, though, its centre must be at y ≈ −196 mm, and the furthest aft trays A–E can put it is −145 mm. The loading planned on 2026-12-09 (A 52, B 47, C 27, D 28, E 69 g; centre −133.5 mm) gives about 70° bow-down in this model. The trays were sized for the earlier layout. The 2200 mAh battery now sits near the bow, and the Motorobit motor and tail parts sit aft.
2. **Pitch is very sensitive.** With BG ≈ 5 mm, moving the centre of gravity 1 mm along the hull tilts the hull about 11°. Level trim needs the lead centre right to within about ±2 mm. That calls for a float test, not a calculation alone.
3. **Fix: tray F and pad G.** Lead in the sled's rear tray F (52 g) and on a pad G under the servo (16.5 g) lets the lead centre reach −209 mm, which is 13 mm aft of what is needed. With tray F alone it reaches only −192 mm, 5 mm short. With F and G there is at least 10 mm of spare travel for every case checked: battery 100, 115 or 130 g; outside parts dry or flooded.

   Starting loading for a level hull (outside parts sealed, 5 mL in the syringes):

   | Spot | A | B | C | D | E | F | G | Total |
   |---|---|---|---|---|---|---|---|---|
   | Lead (g) | 37 | 0 | 9 | 33 | 73 | 52 | 16 | 220 |

   In the model this gives 0.1° pitch at 5 mL, and +4.2° to −5.7° pitch from 10 mL to 0 mL. If the battery is 15 g off its estimate, the same lead gives about ±17° pitch and ±15 g of weight. So this table is only where to start. To level it in water, move grams between tray A and trays F/G. To make it neutral, add or remove grams at A for a nose-down change or at F for a nose-up one.
4. **Ballast range.** 10 mL of water moves the weight by only ±5 g about neutral. That is smaller than the uncertainty of the calculated mass (±23 g), so the lead has to be set by weighing and a float test. The calculation only gives the starting amount.
5. **Roll stability.** BG ≈ 4.9 mm with B above G, so the hull rights itself in roll. Tilting it by 10° gives a righting moment of about 0.87 kg × 9.81 × 4.9 mm × sin 10° ≈ 7 mN·m.
6. **Flooding of the printed outside parts** changes the lift by 12 g, which is more than the whole syringe range. Seal them (paint or epoxy), or soak them before trimming, so their lift stays constant.

## Figures

- `BAL-01_mass_layout.png`: mass groups, lead trays, centre of buoyancy, and the needed vs reachable lead centre.
- `BAL-02_pitch_vs_lead.png`: pitch against the position of the lead's centre, for 0, 5 and 10 mL of water, with the old plan and the new loading.

## Still to measure (Table 7.2)

Battery mass; mass of the assembled sub before lead; displaced volume (immersion); cable vertical force with the float in place; water taken in per full syringe stroke.

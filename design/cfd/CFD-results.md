# CFD results: submarine hull drag at 0.5 m/s

Solver: ANSYS Fluent 2026 R1 (Student), driven with PyFluent. Scripts in `run/` (`mesh.py`, `solve.py`, `extract.py`, `plot.py`, `summarize.py`); figures in `figs/`.

## Set-up (for Section 5.8)

| Item | Value |
|---|---|
| Geometry | Wetted hull from Fusion `submarine-cfd-hull`: tube, bow cap with flat window, rear cap, tail cone, duct, rudder. Interior and flooded tail closed off. Length 465.6 mm, wetted area 0.0830 m², volume 0.880 L, frontal area 2550 mm² |
| Domain | Half model (symmetry plane x = 0). Box 300 × 2560 × 600 mm: 1.5 L ahead of the bow, 3 L behind the stern |
| Boundaries | Velocity inlet 0.5 m/s (1 % turbulence, viscosity ratio 1); pressure outlet 0 Pa; free-slip far-field walls; symmetry plane; no-slip hull |
| Fluid | Water, ρ = 998.2 kg/m³, μ = 1.003 × 10⁻³ Pa·s; Re_L = 2.3 × 10⁵ |
| Mesh | Poly-hexcore, 12 (coarse 10, fine 13) prism layers, first cell 0.04 mm, growth 1.2; wake refinement box behind the stern |
| Solver | Steady, pressure-based coupled; first-order upwind for the first third of the iterations, then second-order upwind |
| Reference | Cd on A = πD²/4 = 0.0019635 m² (D = 50 mm), so ½ρU²A = 0.2450 N. Forces doubled from the half model |

## Table 5.5: Grid study (k-ω SST)

| Grid | Cells (half model) | Pressure drag (N) | Viscous drag (N) | Total drag (N) | Cd | Mean y+ | Change vs fine |
|---|---|---|---|---|---|---|---|
| Coarse | 458,878 | 0.2694 | 0.0156 | 0.2850 | 1.163 | 0.39 | −1.4 % |
| Medium | 668,603 | 0.2721 | 0.0171 | 0.2892 | 1.180 | 0.40 | +0.1 % |
| Fine | 824,565 | 0.2724 | 0.0165 | 0.2889 | 1.179 | 0.40 | – |

- Drag is steady to within ±0.3 % over the last 100 iterations on all three grids (Figure CFD-04).
- The change is not monotone (coarse → medium up 1.5 %, medium → fine down 0.1 %), so a Richardson/GCI estimate is not defined. The spread over the three grids is 1.5 %. The cell count was capped by the student licence (1 M cells).
- y+ is below 1 on 93–95 % of the hull. A few cells at sharp edges reach y+ 6–9, and one spot on the medium grid reaches 54.
- The continuity residual levels off at 5–6 × 10⁻² instead of dropping further, which indicates mild unsteadiness in the stern wake. The integrated drag is not affected.

## Table 5.6: Laminar vs k-ω SST (medium grid)

| Model | Pressure drag (N) | Viscous drag (N) | Total drag (N) | Cd | Power F·U (W) |
|---|---|---|---|---|---|
| Laminar | 0.270 | 0.003 | 0.280 ± 0.008 * | 1.14 | 0.140 |
| k-ω SST | 0.272 | 0.017 | 0.289 | 1.180 | 0.145 |

\* The steady laminar solution does not settle. Drag oscillates between 0.272 and 0.289 N, and the total given is the mean of the last 100 iterations. The pressure/viscous split is from the last iteration.

## What the fields show (for Section 5.10)

- **Bow (CFD-05, CFD-06):** the flat window face is a stagnation surface (Cp ≈ 1). The flow separates at the bow-cap edge and reattaches about 110 mm downstream (SST), visible as the dark band in the hull y+ map. The laminar bubble is longer, about 160 mm.
- **Pressure drag dominates:** 94 % (SST) and 99 % (laminar) of the total. A rounded nose would cut most of it.
- **Stern:** the rear cap, duct and rudder sit in a wide low-speed wake.

## Comparison with the earlier report values

| | Old report | This study |
|---|---|---|
| Laminar, 0.5 m/s | 0.139 N | 0.280 N |
| SST, 0.5 m/s | 0.119 N | 0.289 N |

The new values are about 2.4 × the old SST value. Likely causes are the flat window bow, the rear cap and the stern appendages (duct and rudder), all of which are in the final geometry. The old model's geometry is not documented, so this cannot be confirmed. The tow test in Chapter 9 decides which is right.

## Figures

| Report figure | File (medium SST unless stated) |
|---|---|
| CFD-01 Geometry and domain | `CFD-01a_hull_iso.png`, `CFD-01b_hull_side.png`, `CFD-01c_domain.png` |
| CFD-02 Mesh (mid-plane faces) | `CFD-02o_mesh_overall_*.png`, `CFD-02b_mesh_bow_*.png`, `CFD-02t_mesh_tail_*.png` |
| CFD-03 Residuals | `CFD-03_residuals_*.png` |
| CFD-04 Axial force monitor | `CFD-04_drag_history_*.png` |
| CFD-05 Velocity field | `CFD-05_velocity_*.png`, close-ups `CFD-05b_*`, `CFD-05t_*` |
| CFD-06 Pressure field | `CFD-06_pressure_*.png`, hull surface `CFD-hull_cp_*.png` |
| y+ check | `CFD-hull_yplus_*.png` |

Raw data: `run/results.json`, `run/drag_*.out`, `run/tr_*.txt` (Fluent transcripts), `run/case_*.cas.h5` / `.dat.h5` (open in Fluent).

# Power budget

Script: `power.py` (results in `power.json`, figure `PWR-01_current_and_runtime.png`).

## Inputs

| Item | Value | Source |
|---|---|---|
| Battery | 2S LiPo 2200 mAh 35C, 7.4 V nominal, 16.3 Wh | parts list |
| Usable capacity | 80 % (down to the 6.5 V surfacing limit) | firmware limits |
| Propeller | Motorobit 380 + DRV8871 (0.565 Ω on-resistance), 90 % duty cap | motor model; mechanism check |
| Propeller load | printed propeller (blade-element model), thrust = CFD hull drag | `../coupling`, `../../cfd` |
| 5 V rail | MP1584 at 88 % efficiency: XIAO ESP32-S3 with Wi-Fi 0.10–0.16 A (peaks 0.35 A), MG90S 6–10 mA idle, 0.12–0.25 A moving, 0.7 A stall | typical data |
| Ballast | 2 × N20 at 70 % duty, 0.10–0.21 A each while moving | mechanism check |

## Propeller: current and speed vs throttle

Battery current = duty × motor current, because the driver switches the battery onto the motor for that share
of the time.

| Throttle | 7.4 V: speed / rpm / battery A | 8.4 V: speed / rpm / battery A |
|---|---|---|
| 30 % | 0.27 m/s / 830 / 0.09 A | 0.32 m/s / 990 / 0.09 A |
| 50 % | 0.51 m/s / 1570 / 0.19 A | 0.58 m/s / 1800 / 0.22 A |
| 70 % | 0.72 m/s / 2220 / 0.37 A | 0.81 m/s / 2510 / 0.42 A |
| 90 % (cap) | 0.91 m/s / 2820 / 0.63 A | 1.02 m/s / 3160 / 0.73 A |

At 90 % and 7.4 V, the battery gives 4.6 W. Only 0.87 W of it pushes the sub; the rest heats the motor
winding (1.3 W) and the driver (0.3 W), or is lost in the motor and the propeller.

The coupling and mechanism chapters left out the driver's 0.565 Ω. With it, the motor makes less torque, so those
chapters' coupling margins are on the safe side.

## Run time

| Mode | Battery current | Run time |
|---|---|---|
| Surface idle, Wi-Fi on | 0.08–0.13 A | 13–22 h |
| Ballast moving (both N20s) | 0.22–0.43 A | 4.1–8 h |
| Cruise at 50 % throttle (0.5 m/s) | 0.30–0.38 A | 4.6–5.8 h |
| Cruise at the 90 % cap (0.9–1.0 m/s) | 0.74–0.81 A | 2.2–2.4 h |
| Pool session mix ¹ | 0.29–0.37 A | **4.7–6 h** |

¹ 40 % idle, 30 % at 50 % throttle, 20 % at the cap, 10 % ballast moving; steering 30 % of the time underway.

The old report's Table 4.8 assumed 5–15 W average. The real average is 2.2–2.8 W, so the old table was 2–7×
too pessimistic. Even running flat out at the cap, the sub runs over 2 hours on one charge.

## Peak current, fuse, wires and drivers

| Check | Value | Limit |
|---|---|---|
| Everything stalled at once (jammed propeller at 90 %, both N20s stalled, servo stalled, Wi-Fi peak) | 3.7 A | 8 A fuse; battery 77 A (35C) |
| 5 V rail, worst case | 1.05 A | MP1584: 3 A |
| DRV8871 at the cap, cruising | 0.81 A, 0.37 W of heat | 3.6 A, thermal shutdown built in |
| DRV8871 with a jammed propeller | 2.4 A, 3.2 W of heat | heats toward its built-in thermal shutdown, which switches it off until cool |
| N20 per TB6612 channel, stalled at 70 % | 0.59 A | 1.2 A continuous |

- **The 8 A fuse** never blows in normal use (highest 3.7 A). It blows only on a real short, which is its job.
  The 20 AWG silicone wire carries 8 A without trouble, so the fuse protects the wire.
- **A jammed propeller** is the only overload. The DRV8871's thermal shutdown should protect it. The fix
  is to stop the throttle if the propeller jams. (The board has no current sensor, so the operator has to notice.)

## Heat inside the sealed hull

At the 90 % cap, about 3.6 W turns into heat inside the tube: motor winding, driver, regulator and electronics.
Through the 2 mm acrylic wall and the still air inside, the air warms about **12 °C above the water**. In a
25 °C pool that is about 37 °C inside, below the LiPo's 60 °C limit. The motor can and the driver run hotter
than the air.

## Charging

- The IP2326 charges at up to 1.5 A, but the wireless receiver limits it.

| Receiver output | Charge current | 0 → 90 % |
|---|---|---|
| 5 V 1 A (5 W) | 0.57 A | about 3.9 h |
| 5 V 2 A (10 W, set rating) | 1.14 A | about 2.1 h |

- The receiver's real output through the window and the air gap is not measured. Measure it at the 5 V pads
  with the charger running (ELECTRONICS.md bench test).

## Findings

1. **The battery is large for this sub.** A pool session runs 4.7–6 h; flat out, over 2 h. The electronics
   (Wi-Fi) are a large share at low speed.
2. **Top speed is about 0.9–1.0 m/s** at the 90 % cap, 0.5 m/s at half throttle.
3. **All parts are well inside their current ratings.** The fuse, wires, regulator and drivers have 2× or more
   margin. The only overload is a jammed propeller, which the DRV8871's thermal shutdown should catch.
4. **Heat is not a problem:** about +12 °C inside at full power.
5. **Charging takes 2–4 h** depending on what the wireless link really delivers.

## Limits

- XIAO and servo currents are typical values, not measured. Measure the idle current once at the battery.
- The propeller model's uncertainty (see COUPLING-results) carries into speed and current, about ±20 %.
- LiPo capacity falls with age and cold water; 80 % usable is a planning value.

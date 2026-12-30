# ESP32 RC Submarine

A 3D-printed, remote-controlled submarine in a 50 mm acrylic tube. Everything inside sits on one cartridge that slides out of the back, and the propeller and rudder are turned by magnets, so no moving shaft goes through the hull.

![CAD model of the submarine: duct and rudder on the left, bow window on the right](docs/images/hero.jpg)

Final-year Mechatronics Engineering project at İstanbul Bilgi University, December 2026.

**[Report (PDF)](docs/final-report.pdf)** · **[Slides (PDF)](docs/final-presentation.pdf)** · **CAD: [Fusion](cad/submarine.f3d), [STEP](cad/submarine.step)** · **[Print files](design/print)** · **[Firmware](firmware)**

## Status

State on 29 December 2026, newer than the report and slides:

| | |
|---|---|
| ✅ | Mechanical cartridge printed and assembled |
| ✅ | Electronics, motors and Wi-Fi control work, also on battery power |
| 🔄 | Water tests partly done, with the empty tube |

The performance numbers below are calculated, not measured.

## At a glance

| | |
|---|---|
| Size | 465.6 mm long, 50 mm tube (46 mm inside) |
| Mass | about 650 g, plus about 220 g of lead |
| Drag at 0.5 m/s | 0.289 N |
| Top speed | 0.9–1.0 m/s |
| Run time | about 5 h in a typical pool session |
| Ballast | two 5 mL syringes, ±5 g around neutral |
| Weakest part under pressure | bow window, about 20 m. Designed for a 2 m pool |

## How it works

<img src="docs/images/build.jpg" align="right" width="330" alt="The printed cartridge beside the acrylic tube, with the caps and duct in front">

- **Hull.** One acrylic tube, closed by two printed caps with O-rings.
- **Propulsion.** A 380-size motor turns a magnet disc inside the rear cap. A second disc outside follows it and turns the propeller.
- **Steering.** A servo turns the rudder through a second pair of magnet discs and two small bevel gears.
- **Diving.** Two small gear motors drive M5 screws that pull water into the syringes or push it out. The screws hold their position with the power off.
- **Control.** The submarine makes its own Wi-Fi network. You open a web page and drive it with sliders. If the link drops for 1 second, every motor stops.
- **Charging.** Designed for wireless charging through the bow window.

<br clear="right">

| Magnetic coupling at the motor | Bevel gears at the rudder |
|---|---|
| ![Motor with its printed magnet disc](docs/images/magnetic-coupling.jpg) | ![Rudder turned by two bevel gears](docs/images/rudder-gears.jpg) |

## Simulations

![Water speed around the hull at 0.5 m/s](docs/images/cfd-velocity.png)

| Question | Answer | Details |
|---|---|---|
| How much drag? | 0.289 N at 0.5 m/s, 94 % of it pressure drag | [CFD](design/cfd/CFD-results.md) |
| How deep can it go? | At least 10× margin at 2 m | [Pressure](design/sim/pressure/PRESSURE-results.md) |
| Does it float level? | Yes on paper, with part of the lead behind the syringes | [Balance](design/sim/BALANCE-results.md) |
| Do the magnets slip? | Not in steady running, but the margin is small: 15.8 of 16.0 mN·m in the worst case | [Coupling](design/sim/coupling/COUPLING-results.md) |
| Are the drives strong enough? | Yes | [Mechanism](design/sim/mechanism/MECHANISM-results.md) |
| How long does the battery last? | 4.7–6 h mixed use, over 2 h at full speed | [Power](design/sim/power/POWER-results.md) |

The CFD and pressure models need ANSYS. The other models run with plain Python (`numpy`, `matplotlib`).

## Build one

### 1. Parts

| Group | Parts |
|---|---|
| Hull | Acrylic tube 50 × 46 × 410 mm, 3 mm clear window, 37 × 3.5 mm O-rings |
| Motors | 380 motor (6–12 V), 2 × N20 gear motor (6 V, 300 rpm), MG90S servo |
| Boards | Seeed XIAO ESP32-S3, ESP-01, L9110S and TB6612 motor drivers, MP1584 regulator |
| Power | 2S 2200 mAh LiPo, 8 A fuse, IP2326 charger, 5 V 2 A wireless charging set |
| Mechanics | 5 × 3 mm round magnets, 2 mm steel spokes, 2 × M5 × 60 bolts, 2 × 5 mL syringes, 6 × 4 mm hose |

The bought parts cost about 3,700 TL in December 2026. That leaves out parts we already had, such as the battery and the tube.

### 2. Print

PETG, 0.2 mm layers, 4 walls, 15 % infill. The files are set up for an Ender-3 V3 SE. Some files also hold older versions of a part, so take each part from the file listed here:

| File (`Submarine-print-…`) | Use it for |
|---|---|
| `6-plates` | Front sled, propeller, bushings and other parts not listed below |
| `Motorobit-parts` | Rear sled |
| `46mm-tube-reprint` | Drive couplers, nut carriers |
| `motor-parts` | Motor clamps, inner propeller disc |
| `magnet-discs-v2` | Outer propeller disc |
| `small-magnet-disc-tall` | Inner rudder disc |
| `gear-steering` | Tail body, tail ring, rudder, rudder gear, outer rudder disc |
| `duct`, `bow-cap`, `closed-rear-cap`, `charging-dock` | The part in the name |

### 3. Assemble

Download the repository and open `design/assembly-guide/index.html` in a browser. It goes one part at a time, with pictures.

The guide is older than the last bench changes. Where they differ, follow this list:

- The propeller driver is an **L9110S**, not a DRV8871. See the [wiring picture](design/pcb/l9110s-wiring.png).
- An **ESP-01** provides the Wi-Fi, because the antenna socket on our XIAO broke off. The XIAO can still do it alone. See the [wiring picture](design/pcb/esp01-pins.png).
- The rear cap is **closed**: no antenna cable goes through it.
- The battery-sense resistors R2 and R3 are removed.

The circuit board files are in [`design/pcb`](design/pcb).

### 4. Load the firmware

1. Copy `firmware/sub_control/wifi_name.example.h` to `wifi_name.h` in the same folder. Set your own password, at least 8 characters.
2. Open `firmware/sub_control` in the Arduino IDE (Arduino-ESP32 core 4.x) and upload it to the XIAO ESP32-S3.
3. If you use an ESP-01, build `firmware/esp01_radio` with `firmware/sub_control` on the include path. [`esp01_upload`](firmware/esp01_upload/esp01_upload.ino) turns the XIAO into a USB adapter for uploading it.
4. Join the submarine's Wi-Fi network and open `http://192.168.4.1`.

## Before you run it

- **Measure the battery before every dive.** The board cannot read it and gives no low-battery warning.
- **Keep it on a safety line.** Wi-Fi does not work under water, and the submarine does not surface by itself.
- **Stay at or below 90 % propeller power and 20° of rudder.** The propeller only starts at about 60–70 %. If it does not turn, set it back to zero at once: a stalled motor overloads the driver (L9110S, 0.8 A). The control page allows more than the analysis says is safe.
- **Charge with the tube open**, and never leave a charging LiPo alone.

## Folders

| Folder | Contents |
|---|---|
| `docs` | Report, slides and pictures |
| `cad` | The whole submarine as a Fusion file (`.f3d`) and a STEP file |
| `design` | The script that generates the CAD model, wiring |
| `design/print` | Print files and filament profile |
| `design/assembly-guide` | Step-by-step guide |
| `design/pcb` | Circuit board, drill and laser files, wiring pictures |
| `design/cfd`, `design/sim` | Simulation scripts, results and figures |
| `firmware` | Submarine code, Wi-Fi radio code and bench tests |

## Team

Dağlar Duman, Alper Sarıbal and Ahmet Fazlı Akyol. Supervisor: Dr. Eren Tosyalı.

## Licence

[MIT](LICENSE)

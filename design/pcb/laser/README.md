# Submarine PCB • copper side

Use **copper-side-36x50mm.png** at **36.00 × 50.00 mm** with the copper facing the laser.
The SVG is the same artwork for software that supports filled compound paths.
Choose one file. Turn off mirroring, inversion, dithering and outline tracing.
The nose is at the top. The XIAO's 5 V pad is on the left of its two rows in this view.

**Engrave black. Keep white copper.** Check the job preview for white traces with round
white pads and small black dots. The dots are 0.40 mm drill guides. Use the original
drill diameters of 1.00, 1.10 and 1.40 mm. The original drill file uses the component-side
coordinate system, so do not overlay it directly on this mirrored artwork.

## Test on scrap first

Engrave **scrap-test-14x12mm.png** at **14.00 × 12.00 mm**. This is the upper left
corner of the board. The bottom edge crops the last pad in the right column.
The three complete pads above it are 2.54 mm apart centre to centre.
Check that adjacent pads in that column are electrically isolated
and that the top two large pads in the far left column are connected. Inspect the
copper rings after drilling. The artwork has no compensation for the laser spot.

| Pad | Original diameter | Laser diameter |
| --- | ---: | ---: |
| XIAO and TB6612 | 1.54 mm | 2.00 mm |
| Other wires and components | 2.20 mm | 2.60 mm |
| Battery | 2.40 mm | 2.80 mm |

The laser version reduces the minimum spacing between different nets from 1.00 to
0.54 mm at the sockets and from 1.50 to 1.10 mm around other pads. Check for shorts
and continuity on the finished board before applying power.

Regenerate from the repository root with `rtk proxy python.exe -B design/pcb/make_pcb.py --laser`.
The original DXF and Gerber files still use the original pad sizes.

"""Every port of every part, in the order it sits on the part, with the wire colour and where it goes.
Empty ports are listed too. Source of truth: cable_spec.py + pcb/check_connections.py (run that first)."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch

C = {'red': '#d01c1c', 'black': '#202020', 'orange': '#f08010', 'yellow': '#f0cc10', 'blue': '#1c5ad2', 'green': '#1c9a3c',
     'purple': '#8432c0', 'grey': '#9a9a9e', 'brown': '#7a4620', 'white': '#f4f4f4', 'cu': '#c8a050', 'none': None}
E = ('none', 'EMPTY - leave free')

# (title, note, [(port, colour, goes to)])  colour 'cu' = no wire, joined by the board's copper through the socket
PARTS = [
 ('XIAO ESP32-S3', 'Plugs into the socket, USB toward the NOSE. Left row, nose to tail:', [
   ('D0', 'cu', 'DRV8871 IN1 (board pad IN1, yellow wire)'), ('D1', 'cu', 'DRV8871 IN2 (board pad IN2, blue wire)'),
   ('D2', 'cu', 'Servo signal (board pad SRV sig, orange)'), ('D3', 'cu', 'Battery check (R2 / R3 on the board)'),
   ('D4', *E), ('D5', *E), ('D6', *E),
   ('-', None, 'Right row, nose to tail:'),
   ('5V', 'cu', '5 V from MP1584, through D1'), ('GND', 'cu', 'Ground'), ('3V3', 'cu', 'TB6612 VCC, STBY, PWMA, PWMB'),
   ('D10', 'cu', 'TB6612 AIN2'), ('D9', 'cu', 'TB6612 AIN1'), ('D8', 'cu', 'TB6612 BIN1'), ('D7', 'cu', 'TB6612 BIN2'),
   ('-', None, 'Other connections:'),
   ('Antenna', 'black', 'U.FL plug of the antenna cable (to the float)'), ('BAT+ pad', *E), ('BAT- pad', *E),
   ('USB-C', 'none', 'EMPTY in the sub (only for uploading code)')]),
 ('TB6612 (red board)', 'Plugs into the socket, VM + PWMA at the TAIL. Left row, nose to tail:', [
   ('GND', 'cu', 'Ground'), ('BO1', 'grey', 'Right N20 (board pad BO1, grey wire)'), ('BO2', 'brown', 'Right N20 (board pad BO2, brown wire)'),
   ('AO2', 'purple', 'Left N20 (board pad AO2, purple wire)'), ('AO1', 'green', 'Left N20 (board pad AO1, green wire)'),
   ('GND', 'none', 'EMPTY on the board (joined inside the red board)'),
   ('VCC', 'cu', '3.3 V from the XIAO'), ('VM', 'cu', 'Fused battery + (board pad BAT+)'),
   ('-', None, 'Right row, nose to tail:'),
   ('GND', 'none', 'EMPTY on the board (joined inside the red board)'), ('PWMB', 'cu', '3.3 V (always on)'),
   ('BIN2', 'cu', 'XIAO D7'), ('BIN1', 'cu', 'XIAO D8'), ('STBY', 'cu', '3.3 V (always on)'),
   ('AIN1', 'cu', 'XIAO D9'), ('AIN2', 'cu', 'XIAO D10'), ('PWMA', 'cu', '3.3 V (always on)')]),
 ('DRV8871 (propeller driver)', '8 ports: 2 screw terminals (4 screws) + 4 pins.', [
   ('VM', 'red', 'Screw: red from the fuse  +  red BAT+ wire from the board'),
   ('GND', 'black', 'Screw: black from MP1584 IN-  +  black BAT- wire from the board'),
   ('OUT1', 'red', 'Propeller motor, one tab'), ('OUT2', 'black', 'Propeller motor, other tab'),
   ('IN1', 'yellow', 'Board pad IN1 (XIAO D0)'), ('IN2', 'blue', 'Board pad IN2 (XIAO D1)'),
   ('VM (pin)', 'none', 'EMPTY - it carries battery voltage, touch nothing'), ('GND (pin)', *E)]),
 ('MP1584 (5 V regulator)', 'Turn its screw to 5.0 V BEFORE connecting the board.', [
   ('IN+', 'red', 'Board pad VIN+ (battery + after the switch)'),
   ('IN-', 'black', 'XT60 black  +  black on to DRV8871 GND'),
   ('OUT+', 'orange', 'Board pad 5V'), ('OUT-', 'black', 'Board pad GND')]),
 ('Circuit board: wire pads', 'Every pad that takes a wire:', [
   ('BAT+', 'red', 'DRV8871 VM screw (thick)'), ('BAT-', 'black', 'DRV8871 GND screw (thick)'),
   ('VIN+', 'red', 'MP1584 IN+'), ('5V', 'orange', 'MP1584 OUT+'), ('GND', 'black', 'MP1584 OUT-'),
   ('IN1', 'yellow', 'DRV8871 IN1'), ('IN2', 'blue', 'DRV8871 IN2'),
   ('AO1', 'green', 'Left N20'), ('AO2', 'purple', 'Left N20'), ('BO1', 'grey', 'Right N20'), ('BO2', 'brown', 'Right N20'),
   ('SRV sig', 'orange', 'Servo orange'), ('SRV+', 'red', 'Servo red'), ('SRV-', 'brown', 'Servo brown'),
   ('REED', 'white', 'Reed switch, one leg (pad by Q1)'), ('REED', 'white', 'Reed switch, other leg (pad by BAT+)')]),
 ('Battery 2S 7.4 V', 'Main lead and balance plug:', [
   ('Red lead', 'red', 'XT60 +'), ('Black lead', 'black', 'XT60 -'),
   ('Balance red', 'red', 'Charger B+'), ('Balance middle', 'white', 'Charger BM (any colour, the middle wire)'),
   ('Balance black', 'black', 'Charger B-')]),
 ('XT60 + fuse holder (8 A)', '', [
   ('XT60 +', 'red', 'Fuse holder, one end'), ('Fuse, other end', 'red', 'DRV8871 VM screw'),
   ('XT60 -', 'black', 'MP1584 IN-')]),
 ('IP2326 charger', '', [
   ('IN+', 'red', 'Wireless receiver +'), ('IN-', 'black', 'Wireless receiver -'),
   ('B+', 'red', 'Balance red'), ('BM', 'white', 'Balance middle'), ('B-', 'black', 'Balance black'),
   ('USB-C', *E), ('Any other pad', *E)]),
 ('Wireless receiver (in the nose)', '', [
   ('Coil', 'red', 'The copper coil (comes attached)'), ('OUT+', 'red', 'Charger IN+'), ('OUT-', 'black', 'Charger IN-')]),
 ('Motors (100 nF capacitor across each)', 'Wrong direction? Swap that motor\'s two wires.', [
   ('Propeller tab 1', 'red', 'DRV8871 OUT1'), ('Propeller tab 2', 'black', 'DRV8871 OUT2'),
   ('Left N20 tab 1', 'green', 'Board AO1'), ('Left N20 tab 2', 'purple', 'Board AO2'),
   ('Right N20 tab 1', 'grey', 'Board BO1'), ('Right N20 tab 2', 'brown', 'Board BO2')]),
 ('Servo MG90S (through the extension cable)', '', [
   ('Brown', 'brown', 'Board SRV-'), ('Red', 'red', 'Board SRV+'), ('Orange', 'orange', 'Board SRV sig')]),
 ('Reed switch', 'Either way round.', [
   ('Leg 1', 'white', 'Board REED pad by Q1'), ('Leg 2', 'white', 'Board REED pad by BAT+')]),
]

RH, HH, GAP, W = 0.62, 1.55, 0.55, 15.5
cols = [[], [], []]
order = [[0, 4, 11], [1, 3, 5, 6], [2, 7, 8, 9, 10]]
H = [sum(HH + RH * len(PARTS[i][2]) + GAP for i in o) for o in order]
TOP = max(H) + 2.2
fig = plt.figure(figsize=(3 * W * 0.62, TOP * 0.62))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 3 * W); ax.set_ylim(0, TOP); ax.axis('off')
ax.text(0.4, TOP - 0.7, 'Every port of every part', fontsize=26, weight='bold', va='center')
ax.text(0.4, TOP - 1.5, 'Colour = wire colour.   Copper box = no wire, joined by the board through the socket.   EMPTY = leave that port free.'
        '   Checked pin to pin: 30 wires, 31 connections, no shorts.', fontsize=13, va='center', color='#444')
for ci, o in enumerate(order):
    x0, y = ci * W + 0.3, TOP - 2.3
    for i in o:
        title, note, rows = PARTS[i]
        h = HH + RH * len(rows)
        ax.add_patch(FancyBboxPatch((x0, y - h), W - 0.6, h, boxstyle='round,pad=0,rounding_size=0.25', fc='#fafafa', ec='#555', lw=1.4))
        ax.add_patch(Rectangle((x0, y - 0.85), W - 0.6, 0.85, fc='#ffeeb0', ec='none'))
        ax.text(x0 + 0.25, y - 0.43, title, fontsize=15, weight='bold', va='center')
        ax.text(x0 + 0.25, y - 1.2, note, fontsize=10.5, va='center', color='#333', style='italic')
        yy = y - HH - RH / 2
        for port, col, to in rows:
            if port == '-':
                ax.text(x0 + 0.25, yy, to, fontsize=10.5, va='center', color='#333', style='italic')
            else:
                empty = col == 'none'
                ax.text(x0 + 0.3, yy, port, fontsize=12, va='center', weight='bold', color='#999' if empty else 'black')
                sx = x0 + 3.9
                if empty:
                    ax.add_patch(Rectangle((sx, yy - 0.18), 1.3, 0.36, fc='white', ec='#aaa', lw=1, ls='--'))
                else:
                    ax.add_patch(Rectangle((sx, yy - 0.18), 1.3, 0.36, fc=C[col], ec='#555', lw=0.8))
                ax.text(sx + 1.6, yy, to, fontsize=11, va='center', color='#999' if empty else 'black',
                        style='italic' if empty else 'normal')
            yy -= RH
        y -= h + GAP
out = __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'Connections-all-ports.png')
fig.savefig(out, dpi=100)
print('saved', out)

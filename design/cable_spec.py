# Where every cable starts and ends (hull frame, mm). Used by route_cables.py (finds paths that
# do not touch each other) and by build_cartridge_sub.py (draws them from cable_routes.json).
# The circuit board itself is laid out in pcb/make_pcb.py; its pads are read from pcb/pads.json.
import json as _json, os as _os
PCB = _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'pcb', 'pads.json')))

PCB_Z0, PCB_Z1 = -8.15, -6.55       # circuit board, resting on the sled ledges
BB_TOP = PCB_Z1 + 8.5               # top of the sockets: the modules sit here
COL = {'c': -8.89, 'g': 6.35}       # module pin columns
BATT = (-16.9, 16.9, -70.5, -179.0, -13.0, 5.5)     # 33.8 wide x 108.5 long x 18.5 thick
ON = BATT[5] + 1.0                  # top of the foam tape on the battery


def row(n):
    return -21.5 - (n - 1) * 2.54


def pad(x, y, z, rise=2.8):
    """Wire soldered to a pad: straight up from the board."""
    return [(x, y, z), (x, y, z + rise)]


def brd(label, net=None):
    q = [p for p in PCB if p['label'] == label and net in (None, p['net'])]
    assert len(q) == 1, (label, q)
    return pad(q[0]['x'], q[0]['y'], PCB_Z1)


# DRV8871 and MP1584 sit on top of the battery; the charger sits on foam above the MP1584
DR_Z, MP_Z, CH_Z0 = ON + 1.6, ON + 1.2, 12.5
CH_Z = CH_Z0 + 1.6
DR = {'IN1': (-10.0, -90.4), 'IN2': (-10.0, -93.7),
      'VM': (9.5, -81.0), 'GND': (9.5, -87.0), 'OUT1': (9.5, -93.0), 'OUT2': (9.5, -99.0)}
MP = {'OUT+': (8.0, -109.8), 'OUT-': (-9.0, -109.8), 'IN+': (8.0, -123.2), 'IN-': (-9.0, -123.2)}
CH = {'B+': (5.0, -92.5), 'BM': (0.0, -92.5), 'B-': (-5.0, -92.5), 'IN+': (7.5, -118.5), 'IN-': (-7.5, -118.5)}
dr = lambda n: pad(*DR[n], DR_Z)
mp = lambda n: pad(*MP[n], MP_Z, 2.0)
ch = lambda n: pad(*CH[n], CH_Z, 1.5)

XT60 = (-14.0, -2.0, -126.0, -147.0, ON, ON + 8.0)          # mated plug pair lying on the battery
FUSE = ((8.0, -132.0, 10.5), (8.0, -145.0, 10.5))           # inline fuse holder, 5 mm
JST = (-9.0, 9.0, -71.0, -77.5, ON, ON + 6.0)               # balance plug pair, across the battery's front end
REED = ((19.45, -20.0, -3.85), (19.45, -34.0, -3.85))        # magnetic switch lying on the starboard rail top, beside the board, 2.5 mm glass
RX_BOARD = (-12.0, 12.0, -8.8, 1.2, -11.4, -6.0)            # wireless receiver board in the bow cap
RXP = {'+': (5.0, -8.8, -9.0), '-': (9.0, -8.8, -9.0)}


def n20_term(x):
    return [(x, -153.0, 11.4), (x, -150.0, 11.4)]


def motor_term(x):
    return [(x, -352.5, -3.0), (x, -349.5, -3.0)]


def servo_lead(x):
    return [(x, -317.0, -2.0), (x, -314.0, -2.0)]


def jst(y):                          # charger side of the balance plug (port end)
    return [(JST[1], y, ON + 3), (JST[1] + 2.5, y, ON + 3)]


def rx(s):
    x, y, z = RXP[s]
    return [(x, y, z), (x, y - 3.0, z)]


# (name, net, colour, diameter, end A, end B); wires of one net are merged into one body.
# Listed in routing order: the cables that must share narrow places come first.
WIRES = [
    ('OUT1 to RS380', 'OUT1 to RS380', 'wred', 1.8, dr('OUT1'), motor_term(-9.0)),
    ('OUT2 to RS380', 'OUT2 to RS380', 'wblk', 1.8, dr('OUT2'), motor_term(9.0)),
    ('Antenna coax', 'Antenna coax', 'black', 1.13, [(4.8, -38.2, BB_TOP + 5.25), (4.8, -38.2, BB_TOP + 11.0)],
     [(-15.5, -403.0, -3.0), (-15.5, -396.0, -3.0)]),
    ('Servo signal', 'Servo signal', 'worg', 1.0, brd('SRV sig'), servo_lead(-2.0)),
    ('Servo 5 V', 'Servo 5 V', 'wred', 1.0, brd('SRV+'), servo_lead(0.0)),
    ('Servo GND', 'Servo GND', 'wblk', 1.0, brd('SRV-'), servo_lead(2.0)),
    ('Battery lead +', 'Battery lead + (to XT60)', 'wred', 2.6,
     [(7.0, -70.5, -3.0), (7.0, -67.0, -3.0)], [(-5.0, -126.0, ON + 5.8), (-5.0, -122.5, ON + 5.8)]),
    ('Battery lead -', 'Battery lead - (to XT60)', 'wblk', 2.6,
     [(-7.0, -70.5, -3.0), (-7.0, -67.0, -3.0)], [(-11.0, -126.0, ON + 5.8), (-11.0, -122.5, ON + 5.8)]),
    ('XT60 + to fuse', 'Battery + to fuse', 'wred', 2.2,
     [(-5.0, -147.0, ON + 4), (-5.0, -149.8, ON + 4)], [FUSE[1], (8.0, -148.0, 10.5)]),
    ('XT60 - to regulator', 'Battery -', 'wblk', 2.2, [(-11.0, -147.0, ON + 4), (-11.0, -149.8, ON + 4)], mp('IN-')),
    ('Fused + to DRV8871 VM', 'Fused battery +', 'wred', 2.0, [FUSE[0], (8.0, -129.5, 10.5)], dr('VM')),
    ('Fused + to board BAT+', 'Fused battery +', 'wred', 1.3, dr('VM'), brd('BAT+')),
    ('Battery - to DRV8871', 'Battery -', 'wblk', 2.0, mp('IN-'), dr('GND')),
    ('Battery - to board BAT-', 'Battery -', 'wblk', 1.3, dr('GND'), brd('BAT-')),
    ('AO1 to N20 port', 'AO1 to N20 port', 'wgrn', 1.1, brd('AO1'), n20_term(-9.5)),
    ('AO2 to N20 port', 'AO2 to N20 port', 'wpur', 1.1, brd('AO2'), n20_term(-6.5)),
    ('BO2 to N20 starboard', 'BO2 to N20 starboard', 'wbrn', 1.1, brd('BO2'), n20_term(6.5)),
    ('BO1 to N20 starboard', 'BO1 to N20 starboard', 'wgry', 1.1, brd('BO1'), n20_term(9.5)),
    ('Board VIN+ to regulator', 'Switched battery +', 'wred', 1.2, brd('VIN+'), mp('IN+')),
    ('5V from regulator', '5 V', 'worg', 1.2, mp('OUT+'), brd('5V')),
    ('GND from regulator', 'GND', 'wblk', 1.2, mp('OUT-'), brd('GND')),
    ('Board IN1 to DRV8871', 'IN1', 'wyel', 1.0, brd('IN1'), dr('IN1')),
    ('Board IN2 to DRV8871', 'IN2', 'wblu', 1.0, brd('IN2'), dr('IN2')),
    ('Reed A', 'Reed A', 'wwht', 0.9, brd('REED', 'GATE'), [REED[0], (19.45, -18.3, -3.85)]),
    ('Reed B', 'Reed B', 'wwht', 0.9, brd('REED', 'BAT'), [REED[1], (19.45, -36.0, -3.85)]),
    ('Charge +', 'Charge +', 'wred', 1.0, rx('+'), ch('IN+')),
    ('Charge -', 'Charge -', 'wblk', 1.0, rx('-'), ch('IN-')),
    ('Balance red', 'Balance red', 'wred', 0.9, jst(-72.0), ch('B+')),
    ('Balance white', 'Balance white', 'wwht', 0.9, jst(-74.2), ch('BM')),
    ('Balance black', 'Balance black', 'wblk', 0.9, jst(-76.4), ch('B-')),
]

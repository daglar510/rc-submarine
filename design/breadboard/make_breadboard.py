"""Breadboard version of the circuit board. One list of parts and wires is used BOTH for the check against the
board's own net list (board_geom.json, from pcb/make_pcb.py) and for the drawing, so they cannot disagree."""
import json, os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = 30
RAILS = ('L-', 'L+', 'R+', 'R-')
RED, BLU, BLK, GRY = (215, 0, 0), (0, 70, 220), (0, 0, 0), (95, 95, 95)
PINK, ORG, YEL, GRN, PUR, BRN, CYA, OLV = (235, 0, 150), (235, 120, 0), (190, 150, 0), (0, 140, 60), (130, 40, 180), (120, 70, 20), (0, 150, 170), (110, 110, 0)

# ---------- modules: pins in columns c and g (0.6 inch apart)
XL = ['D0', 'D1', 'D2', 'D3', 'D4', 'D5', 'D6']; XR = ['5V', 'GND', '3V3', 'D10', 'D9', 'D8', 'D7']
TL = ['GND', 'BO1', 'BO2', 'AO2', 'AO1', 'GND2', 'VCC', 'VM']; TR = ['GND3', 'PWMB', 'BIN2', 'BIN1', 'STBY', 'AIN1', 'AIN2', 'PWMA']
PINS = {}
for i in range(7): PINS['XIAO.' + XL[i]] = ('c', 1 + i); PINS['XIAO.' + XR[i]] = ('g', 1 + i)
for i in range(8): PINS['TB.' + TL[i]] = ('c', 11 + i); PINS['TB.' + TR[i]] = ('g', 11 + i)
PINS.update({'Q1.G': ('c', 22), 'Q1.D': ('c', 23), 'Q1.S': ('c', 24),
             'R1.a': ('a', 22), 'R1.b': ('L-', 22), 'R2.a': ('e', 23), 'R2.b': ('e', 27), 'R3.a': ('a', 27), 'R3.b': ('L-', 27),
             'D1.stripe': ('j', 1), 'D1.plain': ('R+', 1), 'C1.+': ('R+', 22), 'C1.-': ('R-', 22)})
# holes hidden under a module body (XIAO 17.8 mm wide, TB6612 20.3 mm wide)
HIDDEN = {(c, r) for r in range(1, 8) for c in 'def'} | {(c, r) for r in range(11, 19) for c in 'bdefh'}
# ---------- wires that leave the breadboard
OFF = {'DRV8871 IN1': ('a', 1, YEL), 'DRV8871 IN2': ('a', 2, BLU), 'Servo signal': ('a', 3, ORG),
       'Starboard N20, wire 1': ('a', 12, GRY), 'Starboard N20, wire 2': ('a', 13, GRY), 'Port N20, wire 2': ('a', 14, GRY), 'Port N20, wire 1': ('a', 15, GRY),
       'Reed switch, wire B': ('L+', 20, GRY), 'Reed switch, wire A': ('b', 22, GRY), 'MP1584 IN+': ('a', 23, RED),
       'DRV8871 VM (fused +)': ('L+', 28, RED), 'DRV8871 GND': ('L-', 29, BLU),
       'Servo + (red)': ('R+', 25, ORG), 'Servo - (brown)': ('R-', 26, BRN), 'MP1584 OUT+': ('R+', 28, ORG), 'MP1584 OUT-': ('R-', 29, BLU)}
# ---------- jumpers on the breadboard (from, to, colour)
J = [(('j', 2), ('R-', 2), BLU), (('j', 11), ('R-', 11), BLU), (('a', 11), ('L-', 11), BLU), (('a', 16), ('L-', 16), BLU), (('L-', 30), ('R-', 30), BLU),
     (('a', 18), ('L+', 18), RED), (('a', 24), ('L+', 24), RED),
     (('j', 3), ('j', 12), PINK), (('i', 12), ('i', 15), PINK), (('j', 15), ('j', 18), PINK), (('i', 18), ('a', 17), PINK),
     (('j', 4), ('j', 17), PUR), (('j', 5), ('j', 16), GRN), (('j', 6), ('j', 14), CYA), (('j', 7), ('j', 13), BRN), (('b', 27), ('a', 4), OLV)]

# ================= CHECK =================
def strip(h):
    c, r = h
    return c if c in RAILS else ('abcde' if c in 'abcde' else 'fghij', r)
par = {}
def find(x):
    par.setdefault(x, x)
    while par[x] != x: x = par[x]
    return x
for a, b, _ in J: par[find(strip(a))] = find(strip(b))
TERM = {k: h for k, h in PINS.items()}; TERM.update({k: v[:2] for k, v in OFF.items()})
got = {}
for k, h in TERM.items(): got.setdefault(find(strip(h)), set()).add(k)
# expected nets, straight from the board
G = json.load(open(os.path.join(HERE, 'board_geom.json')))
want = {}
merge = {'GNDM': 'GND', 'ncG': 'GND', 'ncG2': 'GND'}      # one ground (joined inside the MP1584 / TB6612)
nl = {'IN1': 'DRV8871 IN1', 'IN2': 'DRV8871 IN2', 'SRV sig': 'Servo signal', 'SRV+': 'Servo + (red)', 'SRV-': 'Servo - (brown)', '5V': 'MP1584 OUT+', 'GND': 'MP1584 OUT-',
      'VIN+': 'MP1584 IN+', 'BAT+': 'DRV8871 VM (fused +)', 'BAT-': 'DRV8871 GND', 'BO1': 'Starboard N20, wire 1', 'BO2': 'Starboard N20, wire 2',
      'AO1': 'Port N20, wire 1', 'AO2': 'Port N20, wire 2', 'G': 'Q1.G', 'D': 'Q1.D', 'S': 'Q1.S', 'D1 stripe': 'D1.stripe', 'D1': 'D1.plain', 'C1 +': 'C1.+', 'C1 -': 'C1.-'}
two = {('GATE', 'R1'): 'R1.a', ('GND', 'R1'): 'R1.b', ('VSW', 'R2'): 'R2.a', ('VBAT', 'R2'): 'R2.b', ('VBAT', 'R3'): 'R3.a', ('GNDM', 'R3'): 'R3.b',
       ('GATE', 'REED'): 'Reed switch, wire A', ('BAT', 'REED'): 'Reed switch, wire B'}
for net, x, y, dia, h, lab in G['pads']:
    if lab == '':
        r = round((-21.5 - y) / 2.54) + 1; left = x < 0
        t = ('XIAO.' + (XL if left else XR)[r - 1]) if r <= 7 else ('TB.' + (TL if left else TR)[r - 9])
    else: t = two.get((net, lab)) or nl[lab]
    want.setdefault(merge.get(net, net), set()).add(t)
g, w = {frozenset(v) for v in got.values()}, {frozenset(v) for v in want.values()}
bad = 0
for s in w - g: print('MISSING/WRONG net:', sorted(s)); bad += 1
for s in g - w: print('EXTRA net:', sorted(s)); bad += 1
use = {}
for k, h in TERM.items(): use.setdefault(h, []).append(k)
for a, b, _ in J: use.setdefault(a, []).append('jumper'); use.setdefault(b, []).append('jumper')
for h, k in use.items():
    if len(k) > 1: print('HOLE USED TWICE', h, k); bad += 1
    if h in HIDDEN: print('HOLE UNDER A MODULE', h, k); bad += 1
print(len(TERM), 'pins and wire ends,', len(J), 'jumpers,', len(g), 'nets:', 'ALL MATCH THE BOARD, one wire per hole' if not bad else f'{bad} PROBLEMS')

# ================= DRAW =================
S, Y0 = 36, 200
CX = {'L-': 380, 'L+': 380 + S}
for i, c in enumerate('abcde'): CX[c] = 520 + i * S
for i, c in enumerate('fghij'): CX[c] = CX['e'] + (3 + i) * S
CX['R+'] = CX['j'] + 170; CX['R-'] = CX['R+'] + S
P = lambda h: (CX[h[0]], Y0 + (h[1] - 1) * S)
Y = lambda r: Y0 + (r - 1) * S
im = Image.new('RGB', (2060, Y(ROWS) + 90), 'white'); d = ImageDraw.Draw(im)
f = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf', s)
d.rounded_rectangle([CX['L-'] - 28, Y(1) - 62, CX['R-'] + 28, Y(ROWS) + 34], 14, fill=(246, 246, 241), outline=(150, 150, 150), width=2)
d.rectangle([CX['e'] + 22, Y(1) - 50, CX['f'] - 22, Y(ROWS) + 26], fill=(224, 224, 218))
for c, col, t in (('L-', BLU, 'GND'), ('L+', RED, '8 V'), ('R+', ORG, '5 V'), ('R-', BLU, 'GND')):
    d.line([CX[c], Y(1) - 18, CX[c], Y(ROWS) + 18], fill=col, width=3); d.text((CX[c], Y(1) - 78), t, fill=col, font=f(15), anchor='mm')
for c in 'abcdefghij': d.text((CX[c], Y(1) - 34), c, fill=GRY, font=f(16), anchor='mm')
for c in CX:
    for r in range(1, ROWS + 1):
        x, y = P((c, r)); d.rectangle([x - 4, y - 4, x + 4, y + 4], fill=(80, 80, 80))
def body(r0, r1, x0, x1, name, col):
    d.rectangle([x0, Y(r0) - 16, x1, Y(r1) + 16], fill=col, outline=BLK, width=2)
    d.text(((CX['c'] + CX['g']) / 2, (Y(r0) + Y(r1)) / 2), name, fill='white', font=f(17), anchor='mm', align='center')
mid = (CX['c'] + CX['g']) / 2; d.rectangle([mid - 24, Y(1) - 58, mid + 24, Y(1) - 16], fill=(170, 170, 175), outline=BLK); d.text((mid, Y(1) - 38), 'USB-C', fill=BLK, font=f(12), anchor='mm')
body(1, 7, CX['c'] - 16, CX['g'] + 16, 'XIAO', (40, 110, 40)); body(11, 18, CX['b'] + 6, CX['h'] - 6, 'TB6612', (150, 20, 20))
for k, h in PINS.items():
    if k[:3] in ('XIA', 'TB.'):
        x, y = P(h); d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(235, 205, 60), outline=BLK)
        t = k.split('.')[1]; t = 'GND' if t.startswith('GND') else t
        d.text((x + (12 if h[0] == 'c' else -12), y), t, fill='white', font=f(14), anchor='lm' if h[0] == 'c' else 'rm')
def path(pts, col, w=6):
    d.line(pts, fill='white', width=w + 4, joint='curve'); d.line(pts, fill=col, width=w, joint='curve')
    for p in (pts[0], pts[-1]): d.ellipse([p[0] - 8, p[1] - 8, p[0] + 8, p[1] + 8], fill=col, outline='white')
def tag(x, y, t, col, right=False, s=16):
    n = d.textlength(t, font=f(s)); x0 = x - n if right else x
    d.rectangle([x0 - 5, y - 13, x0 + n + 5, y + 13], fill='white', outline=col, width=2); d.text((x0, y), t, fill=col, font=f(s), anchor='lm')
lane = lambda n: CX['j'] + 24 + n * 22
for a, b, col in J:
    A, B = P(a), P(b)
    if a == ('i', 12): q = [A, (A[0] - 17, A[1] + 14), (A[0] - 17, B[1] - 14), B]
    elif a == ('i', 18): q = [A, (A[0], Y(19.5)), (CX['a'] - 18, Y(19.5)), (CX['a'] - 18, B[1]), B]
    elif a == ('b', 27): q = [A, (A[0], Y(26)), (CX['L+'] + 24, Y(26)), (CX['L+'] + 24, B[1]), B]
    elif a[0] == b[0] == 'j':
        n = {PINK: 0, BRN: 1, CYA: 2, GRN: 3, PUR: 4}[col]; q = [A, (lane(n), A[1]), (lane(n), B[1]), B]
    else: q = [A, B]
    path(q, col)
for k, (c, r, col) in OFF.items():
    x, y = P((c, r)); left = c in ('a', 'b', 'L+', 'L-')
    if k == 'Reed switch, wire A': path([(330, Y(21.2)), (x, Y(21.2)), (x, y)], col); tag(322, Y(21.2), k, col, True)
    else: path([(330 if left else CX['R-'] + 50, y), (x, y)], col); tag(322 if left else CX['R-'] + 58, y, k, col, left)
def res(a, b, t, pos, right=False):
    A, B = P(a), P(b); d.line([A, B], fill=GRY, width=4); mx, my = (A[0] + B[0]) / 2, (A[1] + B[1]) / 2
    r = [mx - 20, my - 8, mx + 20, my + 8] if A[1] == B[1] else [mx - 8, my - 22, mx + 8, my + 22]
    d.rectangle(r, fill=(225, 190, 130), outline=BLK, width=2)
    for p in (A, B): d.ellipse([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], fill=GRY)
    tag(*pos, t, BLK, right)
# Q1: legs in column c, printed face toward column a, metal tab toward the centre
d.rectangle([CX['c'] + 8, Y(22) - 16, CX['c'] + 28, Y(24) + 16], fill=(30, 30, 30)); d.rectangle([CX['c'] + 28, Y(22) - 16, CX['c'] + 36, Y(24) + 16], fill=(180, 180, 185), outline=BLK)
for r, t in ((22, 'G'), (23, 'D'), (24, 'S')):
    x, y = P(('c', r)); d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(235, 205, 60), outline=BLK); d.text((x + 18, y), t, fill='white', font=f(14), anchor='mm')
res(('a', 22), ('L-', 22), 'R1 100k', (322, Y(22)), True)
res(('a', 27), ('L-', 27), 'R3 100k', (322, Y(27)), True)
res(('e', 23), ('e', 27), 'R2 220k', (CX['f'] + 14, Y(25)))
tag(CX['f'] + 14, Y(22.5), 'Q1: printed side faces column a', BLK)
A, B = P(('j', 1)), P(('R+', 1)); d.line([A, B], fill=GRY, width=4); mx = (A[0] + B[0]) / 2
d.rectangle([mx - 28, A[1] - 10, mx + 28, A[1] + 10], fill=(30, 30, 30)); d.rectangle([mx - 22, A[1] - 10, mx - 13, A[1] + 10], fill=(225, 225, 225))
tag(CX['R-'] + 58, Y(1), 'D1: stripe toward XIAO', BLK)
A, B = P(('R+', 22)), P(('R-', 22)); d.ellipse([A[0] - 8, A[1] - 26, B[0] + 8, A[1] + 26], fill=(30, 40, 120), outline=BLK); d.text(((A[0] + B[0]) / 2, A[1]), '+   -', fill='white', font=f(16), anchor='mm')
tag(CX['R-'] + 58, Y(22), 'C1 220 uF: long leg in 5 V', BLK)
for r in range(1, ROWS + 1):
    x = CX['a'] - 40; d.rectangle([x - 11, Y(r) - 9, x + 11, Y(r) + 9], fill='white'); d.text((x, Y(r)), str(r), fill=BLK, font=f(14), anchor='mm')
d.text((30, 20), 'SUBMARINE BREADBOARD, VERSION 2 (bench test only)', fill=BLK, font=f(26))
d.text((30, 58), 'One wire per hole. PINK = 3.3 V. RED = 8 V. They must never touch or share a row.', fill=RED, font=f(18))
x0, y0 = 1420, 200
def block(title, lines, y, col=BLK):
    d.text((x0, y), title, fill=col, font=f(19)); y += 32
    for t, c in lines: d.text((x0, y), t, fill=c, font=f(16)); y += 27
    return y + 20
y0 = block('Jumpers', [('j3 to j12   3.3 V', PINK), ('i12 to i15   3.3 V', PINK), ('j15 to j18   3.3 V', PINK), ('i18 to a17   3.3 V', PINK),
    ('j4 to j17   D10 - AIN2', PUR), ('j5 to j16   D9 - AIN1', GRN), ('j6 to j14   D8 - BIN1', CYA), ('j7 to j13   D7 - BIN2', BRN),
    ('b27 to a4   battery sense - D3', OLV), ('a18 to 8 V rail   TB6612 VM', RED), ('a24 to 8 V rail   Q1 S', RED),
    ('a11, a16 to left GND rail', BLU), ('j2, j11 to right GND rail', BLU), ('left GND rail to right GND rail', BLU)], y0)
y0 = block('Parts', [('R1 100k   a22 to left GND', BLK), ('R2 220k   e23 to e27', BLK), ('R3 100k   a27 to left GND', BLK), ('D1   j1 (stripe) to 5 V rail', BLK),
    ('C1   long leg 5 V, short leg GND', BLK), ('Q1   G c22, D c23, S c24', BLK)], y0)
y0 = block('Measure before the XIAO goes in', [('Black probe on GND, battery in, magnet away', BLK), ('h1 (XIAO 5V)   4.6 - 5.0 V', BLK), ('b4 (XIAO D3)   2.3 - 2.7 V', BLK), ('h3 (XIAO 3V3)   about 0 V', BLK),
    ('b1, b2, b3   about 0 V', BLK), ('h4, h5, h6, h7   about 0 V', BLK)], y0, RED)
im.save(os.path.join(HERE, 'breadboard-wiring.png'))
raise SystemExit(bad)

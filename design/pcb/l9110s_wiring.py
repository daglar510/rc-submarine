"""Wiring picture: L9110S in place of the DRV8871 -> l9110s-wiring.png"""
import os
from PIL import Image, ImageDraw, ImageFont
f = lambda s, b=True: ImageFont.truetype(r'C:\Windows\Fonts\arial%s.ttf' % ('bd' if b else ''), s)
W, H = 1500, 1060
im = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(im)
RED, BLK, YEL, BLU, GRY, INK = (210, 0, 0), (20, 20, 20), (225, 165, 0), (0, 90, 220), (120, 120, 120), (25, 35, 45)
def box(x0, y0, x1, y1, t, fill):
    d.rounded_rectangle([x0, y0, x1, y1], 12, fill=fill, outline=INK, width=3)
    d.text(((x0 + x1) / 2, (y0 + y1) / 2), t, fill=INK, font=f(23), anchor='mm', align='center')
def wire(pts, c, w=9): d.line(pts, fill=c, width=w, joint='curve')
def dot(x, y, c, r=15): d.ellipse([x - r, y - r, x + r, y + r], fill=c, outline=INK, width=3)
d.text((40, 22), 'L9110S instead of the DRV8871 (battery UNPLUGGED while wiring)', fill=INK, font=f(32))
d.text((40, 66), 'Go by the names printed on your module: the pin order can differ from this picture.', fill=GRY, font=f(23, False))
MX0, MX1 = 930, 1200                                     # module
d.rounded_rectangle([MX0, 130, MX1, 800], 14, fill=(205, 225, 245), outline=INK, width=4)
d.text(((MX0 + MX1) / 2, 165), 'L9110S', fill=INK, font=f(32), anchor='mm')
pins = {'VCC': 255, 'GND': 415, 'B-IA': 555, 'B-IB': 635, 'A-IA': 705, 'A-IB': 755}
for n, y in pins.items():
    d.text((MX0 + 30, y), n, fill=GRY if n[0] == 'A' else INK, font=f(26), anchor='lm')
box(40, 200, 400, 250, 'Fuse (battery +)', (255, 225, 225)); box(40, 265, 400, 315, 'Board BAT+ pad', (255, 225, 225))
box(40, 360, 400, 410, 'MP1584 IN-  (battery -)', (228, 228, 228)); box(40, 425, 400, 475, 'Board BAT- pad', (228, 228, 228))
box(40, 530, 400, 580, 'Board IN1  (XIAO D0)', (255, 243, 205)); box(40, 610, 400, 660, 'Board IN2  (XIAO D1)', (215, 230, 255))
for ya, yb, yc, c, was in ((225, 290, 255, RED, 'VM'), (385, 450, 415, BLK, 'GND')):
    wire([(400, ya), (560, ya), (600, yc)], c); wire([(400, yb), (560, yb), (600, yc)], c); wire([(600, yc), (MX0, yc)], c)
    dot(600, yc, c); d.text((630, yc - 26), '3 wires joined', fill=c, font=f(20), anchor='lm')
    d.text((630, yc + 26), 'was: DRV8871 ' + was, fill=GRY, font=f(20), anchor='lm')
# unused channel A inputs: joined, then one black wire to GND, passing behind IN1 and IN2
wire([(MX0, 705), (880, 705), (880, 415)], BLK, 6); wire([(MX0, 755), (880, 755), (880, 705)], BLK, 6)
for y in (555, 635): wire([(850, y), (910, y)], 'white', 23)
for y, c, was in ((555, YEL, 'IN1'), (635, BLU, 'IN2')):
    wire([(400, y), (MX0, y)], c); d.text((630, y + 24), 'was: DRV8871 ' + was, fill=GRY, font=f(20), anchor='lm')
for n, y in pins.items():
    dot(MX0, y, (255, 214, 0), 13)
d.text((862, 730), 'channel A (not used): join both to GND,\nwith insulated wire (VCC is in between)', fill=BLK, font=f(20), anchor='rm', align='right')
cx, cy = 1390, 335
wire([(MX1, 290), (cx, 290)], (110, 110, 110)); wire([(MX1, 380), (cx, 380)], (110, 110, 110))
for y in (290, 380): dot(MX1, y, (0, 150, 80), 15)
d.text((MX1 - 25, 335), 'Motor B', fill=INK, font=f(24), anchor='rm')
d.text((MX1 - 25, 290), 'OA (+)', fill=INK, font=f(20), anchor='rm'); d.text((MX1 - 25, 380), 'OB (-)', fill=INK, font=f(20), anchor='rm')
d.ellipse([cx - 80, cy - 80, cx + 80, cy + 80], fill=(225, 225, 225), outline=INK, width=4)
d.text((cx, cy), 'Propeller\nmotor', fill=INK, font=f(22), anchor='mm', align='center')
d.text((cx - 30, 450), 'was: DRV8871\nmotor screws.\nWrong direction?\nSwap these two.', fill=GRY, font=f(20), anchor='ma', align='center')
y = 850
for t, c in (('1. Join and insulate each 3-wire joint. Red must never touch black: that shorts the battery.', RED),
             ('2. IN1 and IN2 go ONLY to B-IA and B-IB, never to VCC. All four 103 resistors are off.', RED),
             ('3. Keep both joints: the board gets its battery + and - through them.', INK),
             ('4. Before the XIAO goes in: D0 and D1 under 3.3 V, BAT- pad 0 V (black probe on XT60 -).', INK)):
    d.text((40, y), t, fill=c, font=f(24)); y += 44
im.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'l9110s-wiring.png'))

# Draws battery-path-check.png: where to measure when the sub is dead on battery but fine on USB.
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
b = Image.open(os.path.join(HERE, 'board-parts.png')).convert('RGB').crop((130, 25, 900, 985)); S = 1.35
im = Image.new('RGB', (1900, 1470), 'white'); d = ImageDraw.Draw(im)
F = lambda s: ImageFont.truetype('arialbd.ttf', s)
INK, RED, ORG, BLK, GRN = '#16262e', '#d32f2f', '#d97700', '#111111', '#2e9e4f'
def t(x, y, s, size, fill=INK, a='la'): d.text((x, y), s, font=F(size), fill=fill, anchor=a)
def tag(x, y, n, c, r=33):
    d.ellipse((x-r-5, y-r-5, x+r+5, y+r+5), fill='white'); d.ellipse((x-r, y-r, x+r, y+r), fill=c); t(x, y, n, 40, 'white', 'mm')
t(40, 24, 'Dead on battery: measure 1, 2, 3, 4, 5 in this order', 50)
t(40, 88, 'USB OUT, battery IN. Multimeter on DC volts (20 V).', 38, RED)
im.paste(b.resize((int(770*S), int(960*S)), 3), (30, 150))
d.rectangle((0, 150, 1100, 208), fill='white'); t(40, 160, 'Top view, nose of the sub is up', 32, '#6b7a82')
at = lambda x, y: (30+(x-130)*S, 150+(y-25)*S)
for p, n, c in (((680, 677), '1', RED), ((747, 520), '2', RED), ((747, 178), '3', ORG), ((576, 145), '4', ORG), ((576, 237), '5', GRN)): tag(*at(*p), n, c)
x, y = at(227, 453); d.ellipse((x-33, y-33, x+33, y+33), fill=BLK, outline='white', width=5); t(x, y, '-', 46, 'white', 'mm')
X = 1130
d.ellipse((X, 175, X+66, 241), fill=BLK); t(X+33, 208, '-', 46, 'white', 'mm'); t(X+90, 208, 'BLACK probe stays on BAT-', 38, a='lm')
t(X, 275, 'RED probe:', 38, RED)
for i, (n, c, s, v, bad) in enumerate((
        ('1', RED, 'BAT+', '6.6 to 8.4 V', 'low: empty battery / 0: fuse or plug'),
        ('2', RED, 'VIN+', 'same as 1', 'lower: Q1 (the MOSFET)'),
        ('3', ORG, '5V', '5.0 V', 'wrong: MP1584 or its wires'),
        ('4', ORG, 'XIAO pin 5V', '4.6 to 5.0 V', 'low: diode D1'),
        ('5', GRN, 'XIAO pin 3V3', '3.3 V', 'low: XIAO or a short on 3V3'))):
    y = 370+i*190
    tag(X+33, y+30, n, c); t(X+90, y-12, s, 42, c); t(X+720, y-12, v, 42, INK, 'ra'); t(X+90, y+48, bad, 32, RED)
t(X, 1320, 'The first wrong one is the fault.', 42)
t(X, 1380, 'More than 5.3 V on 3 or 4: battery out!', 36, RED)
im.save(os.path.join(HERE, 'battery-path-check.png'))

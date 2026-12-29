# Draws esp01-pins.png: the user's ESP-01 with its pins named, and where each one goes.
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1800, 1500
im = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(im)
F = lambda s: ImageFont.truetype('arialbd.ttf', s)
INK, DIM, RED, BLK, GRN, BLU, ORG = '#16262e', '#6b7a82', '#d32f2f', '#111111', '#2e9e4f', '#1e6fd0', '#c77700'
def t(x, y, s, size=32, fill=INK, a='la'): d.multiline_text((x, y), s, font=F(size), fill=fill, anchor=a, spacing=8)
t(40, 24, 'Your ESP-01: antenna at the top, chips facing you', 44)
PX, PY = 405, 330
im.paste(Image.open(os.path.join(HERE, 'esp01-photo.png')).convert('RGB').crop((40, 40, 940, 1480)).resize((675, 1080), 3), (PX, PY - 230))
def at(x, y): return PX + (x-40)*.75, PY - 230 + (y-40)*.75
# name, photo position, label side and height, colour, what it connects to
pins = [('GND', (298, 1205), 'L', 700, BLK, 'XIAO GND'), ('TX', (303, 1355), 'L', 1010, GRN, 'XIAO D4'),
        ('GPIO2', (442, 1195), 'L', 560, DIM, 'nothing'), ('CH_PD', (450, 1345), 'L', 1160, RED, 'XIAO 3V3'),
        ('GPIO0', (585, 1190), 'R', 560, ORG, 'GND, only during upload'), ('RST', (593, 1338), 'R', 1160, DIM, 'nothing'),
        ('RX', (728, 1182), 'R', 700, BLU, 'XIAO D5'), ('VCC', (740, 1330), 'R', 1010, RED, 'XIAO 3V3')]
for n, p, side, y, c, to in pins:
    x0, y0 = at(*p); edge = 385 if side == 'L' else 1100
    d.line((x0, y0, edge, y), fill='white', width=13); d.line((x0, y0, edge, y), fill=c, width=7)
    d.ellipse((x0-27, y0-27, x0+27, y0+27), outline='white', width=11); d.ellipse((x0-24, y0-24, x0+24, y0+24), outline=c, width=7)
    a = 'rm' if side == 'L' else 'lm'; x = edge + (-14 if side == 'L' else 14)
    t(x, y-20, n, 44, c, a); t(x, y+26, to, 32, INK if to != 'nothing' else DIM, a)
d.rounded_rectangle((40, 1235, W-40, 1470), 18, outline=RED, width=5)
t(66, 1252, 'Only 3.3 V! Never 5 V and never the battery.', 38, RED)
t(66, 1308, 'VCC and CH_PD both go to 3V3. RST and GPIO2 stay empty.', 32)
t(66, 1354, 'TX and RX cross over to D4 and D5 of the XIAO.', 32)
t(66, 1400, 'Flip the board over and left and right swap. Always count with the chips facing you.', 32)
im.save(os.path.join(HERE, 'esp01-pins.png'))

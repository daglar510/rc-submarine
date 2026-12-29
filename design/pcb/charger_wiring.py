# Draws charger-wiring.png: receiver coil board -> IP2326 charger -> the battery's balance plug.
import os
from PIL import Image, ImageDraw, ImageFont
W, H = 1800, 1010
im = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(im)
F = lambda s: ImageFont.truetype('arialbd.ttf', s)
INK, RED, BLK, WHT = '#16262e', '#d32f2f', '#111111', '#9aa5ab'
def t(x, y, s, size=30, fill=INK, a='la'): d.text((x, y), s, font=F(size), fill=fill, anchor=a)
def box(x0, x1, name, sub, fill):
    d.rounded_rectangle((x0, 150, x1, 600), 18, fill=fill, outline=INK, width=4)
    t((x0+x1)/2, 190, name, 36, a='mm'); t((x0+x1)/2, 232, sub, 26, '#566a75', 'mm')
def pin(x, y, s, a): d.ellipse((x-15, y-15, x+15, y+15), fill='#ffd21f', outline=INK, width=3); t(x + (28 if a == 'l' else -28), y, s, 34, a=a+'m')
t(40, 30, 'Wireless charger wires', 46)
t(40, 90, 'Go by the names printed on your boards. Battery and 12 V adapter unplugged while you solder.', 28, '#566a75')
box(40, 440, 'Receiver', 'the coil board in the nose', '#e7f3e9')
box(720, 1120, 'Charger (IP2326)', 'IN on one side, B on the other', '#dfeaf7')
box(1400, 1760, 'Battery', 'small 3-wire balance plug', '#fdeaea')
for y, a, b, c, n in ((330, '5V  +', 'IN+ or VIN', RED, 'red'), (500, 'GND  -', 'IN- or GND', BLK, 'black')):
    d.line((440, y, 720, y), fill=c, width=11); t(580, y-34, n, 28, c, 'mm'); pin(440, y, a, 'r'); pin(720, y, b, 'l')
for y, b, e, c, n in ((330, 'B+', 'red', RED, 'red'), (415, 'BM', 'white (middle)', WHT, 'white'), (500, 'B-', 'black', BLK, 'black')):
    d.line((1120, y, 1400, y), fill=c, width=11); t(1260, y-28, n, 26, INK if n == 'white' else c, 'mm'); pin(1120, y, b, 'r'); pin(1400, y, e, 'l')
d.rounded_rectangle((40, 640, W-40, 980), 18, outline=RED, width=5)
t(66, 660, 'Measure before you join them (DC volts, black probe on the minus)', 34, RED)
for i, s in enumerate(('Receiver, dock on:  + to -  = about 5 V, and not negative',
                       'Balance plug:  black to red  = 6.0 to 8.4 V',
                       'Balance plug:  black to white  = half of that, 3.0 to 4.2 V',
                       'Never use the coil and the USB-C socket of the charger at the same time.')): t(66, 722 + i*60, s, 32)
im.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'charger-wiring.png'))

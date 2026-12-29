# Draws antenna-wiring.png: what the Wi-Fi antenna connects to, on the table and in the submarine.
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1700, 1330
im = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(im)
F = lambda s, b=True: ImageFont.truetype('arialbd.ttf' if b else 'arial.ttf', s)
INK, DIM, GOLD, RED, BLUE = '#16262e', '#55666f', '#d8a520', '#c62828', '#1565c0'

def text(x, y, s, size=30, fill=INK, bold=True, anchor='la'): d.multiline_text((x, y), s, font=F(size, bold), fill=fill, anchor=anchor, spacing=8)
def socket(x, y, r=17): d.ellipse((x-r, y-r, x+r, y+r), fill=GOLD, outline=INK, width=3); d.ellipse((x-5, y-5, x+5, y+5), fill=INK)
def xiao(x, y):          # USB at the top, chip side facing you; returns the socket centre
    d.rounded_rectangle((x, y, x+200, y+250), 22, fill='#1b1f22')
    d.rounded_rectangle((x+62, y-22, x+138, y+42), 9, fill='#b9bfc3', outline=INK, width=2)
    d.rectangle((x+36, y+62, x+164, y+182), fill='#e4e7e8', outline='#9aa4a9', width=3)
    text(x+100, y+122, 'XIAO', 28, anchor='mm'); text(x+100, y-46, 'USB-C', 24, DIM, anchor='mm')
    for i in range(7):
        for px in (x+10, x+190): d.ellipse((px-8, y+28+i*30, px+8, y+44+i*30), fill=GOLD)
    socket(x+52, y+216); return x+52, y+216
def flat(x, y):          # the flat sticker antenna
    d.rounded_rectangle((x, y, x+230, y+78), 10, fill='#2b2f33'); d.line((x+22, y+26, x+205, y+26, x+205, y+52, x+22, y+52), fill=GOLD, width=5)

text(40, 26, '1.  ON THE TABLE', 42)
sx, sy = xiao(90, 160)
d.line((sx, sy, sx, 470, 760, 470, 760, 300, 900, 300), fill=INK, width=9, joint='curve'); socket(sx, sy, 20); flat(900, 261)
text(1015, 215, 'Flat antenna', 30, anchor='mm')
text(330, 170, 'Gold ring, bottom left\n= antenna socket', 30, RED); d.line((325, 215, 300, 215, sx+24, sy-14), fill=RED, width=5)
text(330, 392, 'Press the round plug straight\ndown until it clicks', 30, BLUE)
text(1180, 265, 'Nothing to solder.\nNo other wire.', 32)

d.line((0, 540, W, 540), fill='#c9d3d8', width=4)
text(40, 566, '2.  IN THE SUBMARINE', 42)
d.rounded_rectangle((50, 690, 700, 1130), 40, outline='#6fa8bd', width=6, fill='#eef6f9'); text(75, 1140, 'Inside the tube', 28, DIM)
d.rectangle((700, 670, 745, 1150), fill='#8f9aa0', outline=INK, width=3); text(722, 652, 'Rear cap', 28, anchor='mm')
sx, sy = xiao(110, 760)
d.line((sx, sy, sx, 1070, 722, 1070, 960, 1070, 960, 800, 1130, 800), fill=INK, width=9, joint='curve'); socket(sx, sy, 20)
text(345, 960, '2 m antenna cable:\nits round plug goes on\nthe same gold socket', 30, BLUE)
d.ellipse((688, 1036, 756, 1104), outline=RED, width=6); text(775, 1096, 'Glued watertight\nwith epoxy', 28, RED)
d.line((900, 735, W-30, 735), fill='#4aa3c7', width=5); text(W-35, 760, 'water surface', 26, '#2f86a6', anchor='ra')
flat(1130, 640); d.line((1130, 800, 1130, 679), fill=INK, width=9); d.ellipse((1108, 740, 1152, 784), fill=RED, outline=INK, width=3)
text(1245, 612, 'Flat antenna on the float', 30, anchor='mm')
d.rounded_rectangle((1010, 850, W-30, 1210), 16, outline=RED, width=5, fill='white'); text(1035, 866, 'The joint at the float (red dot)', 30, RED)
def coax(x, y, flip, s):
    k = -1 if flip else 1
    d.rectangle(sorted_box(x, y-26, x+k*150, y+26), fill='#23282b'); d.rectangle(sorted_box(x+k*150, y-17, x+k*195, y+17), fill='#b9bfc3', outline=INK, width=2)
    d.rectangle(sorted_box(x+k*195, y-9, x+k*225, y+9), fill='#f4f1e6', outline=INK, width=2)
    text(x+k*75, y, s, 24, 'white', anchor='mm')
def sorted_box(a, b, c, e): return (min(a, c), b, max(a, c), e)
coax(1040, 1000, False, 'Cable'); coax(1640, 1000, True, 'Antenna')
d.line((1265, 1000, 1415, 1000), fill=GOLD, width=9)
d.line((1213, 1017, 1213, 1062, 1467, 1062, 1467, 1017), fill='#7d888d', width=9)
text(1340, 972, 'core', 26, '#9a7200', anchor='mm'); text(1340, 1040, 'shield', 26, DIM, anchor='mm')
text(1035, 1090, 'Thin middle wire to thin middle wire.\nOuter shield to outer shield.\nThe two must never touch each other.', 28)
text(40, 1240, 'The antenna uses only the gold socket. It never goes to D0 to D10, 5V, 3V3 or GND.', 32, RED)
im.save(os.path.join(HERE, 'antenna-wiring.png'))

# the damaged board, from the user's own photo
b = Image.open(os.path.join(HERE, 'xiao-antenna-corner-photo.png')).convert('RGB').crop((60, 270, 760, 630)).resize((1400, 720), 3)
o = Image.new('RGB', (1400, 960), 'white'); o.paste(b, (0, 240)); d = ImageDraw.Draw(o)
text(24, 18, 'YOUR XIAO: the bigger pads are only GND (blue).', 40, BLUE)
text(24, 74, 'The antenna signal pad was here (red). I see brown board,', 40, RED); text(24, 124, 'not metal, so it looks torn off with the socket.', 40, RED)
d.rounded_rectangle((452, 362, 768, 478), 12, outline='#2196f3', width=8); d.rounded_rectangle((408, 704, 708, 872), 12, outline='#2196f3', width=8)
d.rounded_rectangle((692, 548, 882, 692), 12, outline='#ff2828', width=9); d.line((880, 176, 800, 545), fill='#ff2828', width=6)
o.save(os.path.join(HERE, 'xiao-antenna-damage.png'))

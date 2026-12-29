# ESP32 RC submarine - "Cartridge" design, generated in Autodesk Fusion.
# Run inside Fusion (MCP script or Scripts dialog): exec this file, then call build().
# Units in this file: millimetres. Hull axis = Y (bow at +Y), x = starboard, z = up.
# Tube front face is y = 0, rear face y = -TUBE_L.
#
# v3: full 5 ml stroke with UNCUT syringes, no thin walls (>= 2 mm on structural
# and pressure parts, >= 1.4 mm only around glued magnets), every part has a flat
# print face and no unsupported overhang (see CARTRIDGE-DESIGN.md, "Printing").
#
# Two frames: everything forward of the sled joint (y > -183) is drawn in hull
# coordinates. Everything aft of it is drawn in the "aft frame" (the v2 numbers) and
# moved by SHIFT when it is placed, so the ballast bay grows without renumbering.

import adsk.core, adsk.fusion, math, json, os

app = adsk.core.Application.get()
T = adsk.fusion.TemporaryBRepManager.get()
BT = adsk.fusion.BooleanTypes

# ---------------------------------------------------------------- key numbers
R_IN, R_OUT, TUBE_L = 23.0, 25.0, 410.0   # 46 mm bore (user, 2026-12-18; was 44)
SHIFT = -30.0           # aft frame -> hull frame
R_FIT = 21.7            # sled/printed parts clip radius inside the 44 mm bore
GLAND_ROOT_R = 20.3     # 40.6 mm gland root, 2.7 mm gap to the 46 bore: 37 x 3.5 ring stretched ~10 % (cord ~3.34) -> ~19 % squeeze; a 40 x 3.5 ring -> ~22 %
MZ = -7.0               # RS380 / propeller axis height
# Propeller motor variant. 'rs380' = the original design (RS380 18 V, 28.6 x 47 can).
# 'motorobit' = Motorobit "380 6-12V 3800Rpm" from shop specs: can 38 long, 29.0 wide (measured by the user 2026-12-21, shop says 27.5), D-shaft 17 mm long (measured 2.1 round, 1.6 across the flat, shop says 2.3).
MOTOR = globals().get('MOTOR', 'rs380')
STEER = globals().get('STEER', 'gear')  # 'gear' (user's choice 2026-12-20): 1:1 bevel gears, rudder slides in from the front; 'arm': crank pin + arm (rudder v2)
if MOTOR == 'motorobit':
    CAN_D, CAN_Y0, CAN_Y1 = 29.0, -324.8, -362.8     # can rear / front face; shaft tip at -379.8 (no cutting)
else:
    CAN_D, CAN_Y0, CAN_Y1 = 28.6, -322.5, -369.5
BAY_D = CAN_D + 0.3     # cradle and clamp bore
SZ = 9.4                # servo output / spoke / rudder coupling axis height
BX = 9.4                # syringe axis +/- x
BZ = -3.0               # syringe axis height
SX, NZ = 8.0, 11.4      # N20 + lead screw axis (+/- x, z); N20 sits over the battery
FLOOR_TOP = -13.0
FLAT_Z = -19.5          # sled print flat; 45 deg chamfers up to the bore

# 5 ml syringe as modelled: the generic one from the ESP32 sub (reassembly v42) until the
# caliper numbers come in. The holders stay sized for the user's larger real syringe
# (14.2 seat as in their edited syringe-frame-2, flange pocket 18.6 x 30.6 x 2.6, thumb slot 17.8 x 2.4).
SY_OD, SY_ID = 14.0, 12.0          # barrel, caliper 14.0 (seat 14.2)
FL_W, FL_H, FL_T = 17.7, 26.25, 1.1  # finger flange, oval, caliper 26.25 x 17.69, mounted long axis vertical
TH_D, TH_T = 15.0, 1.2              # plunger thumb pad (about 15 from the photo; slot is 17.8)
SEAT_D = 14.2                       # barrel seat
NOZ_L, NOZ_D = 9.7, 3.9             # nozzle length and diameter (caliper)
NOZ_OFF = 2.5                       # eccentric luer slip: tip axis 6 / 11 mm from the flange edges -> 2.5 off the barrel axis; modelled outward (toward the rear-cap barbs at 12)
FL_POCKET_W, FL_POCKET_H = 18.6, 30.6
TH_SLOT_D = 17.8
ROD_W = 11.5                        # plunger cross
F_A = -218.4                        # flange front face (aft frame): barrel 65 mm (caliper) ends at -284.5 where the nozzle starts, so the flange moved 6.1 mm forward
D_F = F_A + 224.5                   # shift of the flange cradle against the first design (the 58.9 mm barrel)
T_EMPTY = F_A - FL_T + 15.3          # thumb front face, plunger fully in: 15.3 above the flange's barrel face (caliper: 90 overall)
STROKE = 45.0                       # 45 mm x 12.0 bore = 5.1 ml per syringe
T_FULL = T_EMPTY + STROKE
PITCH = 0.8                         # TR8x1.5 trapezoidal lead screw (Fusion modeled thread)
NUT_CLEAR = 0.2                     # nut thread = screw thread grown by this, for printing
SCREW_DIR = -1                      # screw turn direction that matches the nut travel


# ---------------------------------------------------------------- primitives
def P(x, y, z):
    return adsk.core.Point3D.create(x / 10.0, y / 10.0, z / 10.0)


def cy(x, z, y0, y1, d, d1=None):
    """Cylinder/cone along Y at (x, z) from y0 to y1, diameter d (and d1 at y1)."""
    return T.createCylinderOrCone(P(x, y0, z), d / 20.0, P(x, y1, z), (d1 if d1 else d) / 20.0)


def cz(x, y, z0, z1, d, d1=None):
    return T.createCylinderOrCone(P(x, y, z0), d / 20.0, P(x, y, z1), (d1 if d1 else d) / 20.0)


def seg(p0, p1, d):
    return T.createCylinderOrCone(P(*p0), d / 20.0, P(*p1), d / 20.0)


def bx(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    ob = adsk.core.OrientedBoundingBox3D.create(
        P((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
        adsk.core.Vector3D.create(1, 0, 0), adsk.core.Vector3D.create(0, 1, 0),
        (x1 - x0) / 10.0, (y1 - y0) / 10.0, (z1 - z0) / 10.0)
    return T.createBox(ob)


def ann(x, z, y0, y1, d_in, d_out):
    a = cy(x, z, y0, y1, d_out)
    sub(a, cy(x, z, y0 - 0.5 if y0 < y1 else y0 + 0.5, y1 + 0.5 if y0 < y1 else y1 - 0.5, d_in))
    return a


def uni(a, *bs):
    for b in bs:
        T.booleanOperation(a, b, BT.UnionBooleanType)
    return a


def sub(a, *bs):
    for b in bs:
        T.booleanOperation(a, b, BT.DifferenceBooleanType)
    return a


def isect(a, b):
    T.booleanOperation(a, b, BT.IntersectionBooleanType)
    return a


def fit(body, y0, y1, r=R_FIT):
    return isect(body, cy(0, 0, y0, y1, 2 * r))


def rot(body, deg, axis=(0, 1, 0), origin=(0, 0, 0)):
    m = adsk.core.Matrix3D.create()
    m.setToRotation(math.radians(deg), adsk.core.Vector3D.create(*axis), P(*origin))
    T.transform(body, m)
    return body


def move(body, dx, dy, dz):
    m = adsk.core.Matrix3D.create()
    m.translation = adsk.core.Vector3D.create(dx / 10.0, dy / 10.0, dz / 10.0)
    T.transform(body, m)
    return body


def A(body):
    """Aft frame -> hull frame."""
    return move(body, 0, SHIFT, 0)


def print_flat(body, y0, y1):
    """Sled underside: flat at FLAT_Z plus 45 deg chamfers tangent to the bore, so it
    prints upright with no overhang steeper than 45 deg."""
    sub(body, bx(-40, 40, y0 + 1, y1 - 1, -40, FLAT_Z))
    for s in (1, -1):
        b = bx(R_FIT, 70, y0 + 1, y1 - 1, -60, 60)
        rot(b, 45 if s > 0 else 135, (0, 1, 0), (0, 0, 0))
        sub(body, b)
    return body


# ---------------------------------------------------------------- feature-built shapes
# Revolve / loft / spline extrude in Fusion, copy the body out as a temporary BRep,
# then delete the scratch features so the timeline stays clean.
_ROOT = []


def _poly(sk, pts):
    first = sk.sketchPoints.add(P(pts[0][0], pts[0][1], 0))
    prev = first
    for q in pts[1:]:
        ln = sk.sketchCurves.sketchLines.addByTwoPoints(prev, P(q[0], q[1], 0))
        prev = ln.endSketchPoint
    sk.sketchCurves.sketchLines.addByTwoPoints(prev, first)


def arc_pts(cx, cy_, r, a0, a1, n=8):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
             cy_ + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def revolve(pts):
    """pts = (radius, y) outline in mm, revolved 360 deg about the hull (Y) axis."""
    root = _ROOT[0]
    sk = root.sketches.add(root.xYConstructionPlane)
    _poly(sk, pts)
    assert sk.profiles.count == 1, sk.profiles.count
    ri = root.features.revolveFeatures.createInput(sk.profiles.item(0), root.yConstructionAxis,
                                                   adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    ri.setAngleExtent(False, adsk.core.ValueInput.createByString('360 deg'))
    f = root.features.revolveFeatures.add(ri)
    b = T.copy(f.bodies.item(0))
    f.deleteMe(); sk.deleteMe()
    return b


def _plane_y(y):
    root = _ROOT[0]
    pi = root.constructionPlanes.createInput()
    pi.setByOffset(root.xZConstructionPlane, adsk.core.ValueInput.createByReal(y / 10.0))
    pl = root.constructionPlanes.add(pi)
    if abs(pl.geometry.origin.y * 10 - y) > 0.01:
        pl.deleteMe()
        pi = root.constructionPlanes.createInput()
        pi.setByOffset(root.xZConstructionPlane, adsk.core.ValueInput.createByReal(-y / 10.0))
        pl = root.constructionPlanes.add(pi)
    assert abs(pl.geometry.origin.y * 10 - y) < 0.01
    return pl


def loft(secs):
    """secs = [(y, cx, cz, r)] circles normal to Y; smooth solid loft through them."""
    root = _ROOT[0]
    planes, sks = [], []
    li = root.features.loftFeatures.createInput(adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    for (y, cx, cz_, r) in secs:
        pl = _plane_y(y)
        sk = root.sketches.add(pl)
        sk.sketchCurves.sketchCircles.addByCenterRadius(sk.modelToSketchSpace(P(cx, y, cz_)), r / 10.0)
        li.loftSections.add(sk.profiles.item(0))
        planes.append(pl); sks.append(sk)
    li.isSolid = True
    f = root.features.loftFeatures.add(li)
    b = T.copy(f.bodies.item(0))
    f.deleteMe()
    for sk in sks:
        sk.deleteMe()
    for pl in planes:
        pl.deleteMe()
    return b


def ellipse_y(x, z, y0, y1, w, h):
    """Elliptic prism along Y: width w (x), height h (z), from y0 to y1."""
    root = _ROOT[0]
    pl = _plane_y(y0)
    sk = root.sketches.add(pl)
    c = sk.modelToSketchSpace(P(x, y0, z))
    major = sk.modelToSketchSpace(P(x, y0, z + max(w, h) / 2 if h >= w else z))
    if h < w:
        major = sk.modelToSketchSpace(P(x + w / 2, y0, z))
    other = sk.modelToSketchSpace(P(x + w / 2, y0, z) if h >= w else P(x, y0, z + h / 2))
    sk.sketchCurves.sketchEllipses.add(c, major, other)
    ext = root.features.extrudeFeatures
    f = ext.addSimple(sk.profiles.item(0), adsk.core.ValueInput.createByReal(abs(y1 - y0) / 10.0),
                      adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    bb = f.bodies.item(0).boundingBox
    if abs(bb.minPoint.y * 10 - min(y0, y1)) > 0.05 or abs(bb.maxPoint.y * 10 - max(y0, y1)) > 0.05:
        f.deleteMe()
        f = ext.addSimple(sk.profiles.item(0), adsk.core.ValueInput.createByReal(-abs(y1 - y0) / 10.0),
                          adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    b = T.copy(f.bodies.item(0))
    f.deleteMe(); sk.deleteMe(); pl.deleteMe()
    return b


def foil(le_y, chord, t, z0, z1, x=0.0, trunc=0.9):
    """Symmetric NACA-00xx fin: chord along -Y from le_y, thickness along X, span z0..z1.
    Cut square at trunc*chord so the trailing edge is >= 1 mm thick (printable)."""
    root = _ROOT[0]
    sk = root.sketches.add(root.xYConstructionPlane)
    n = 14
    ss = [trunc * 0.5 * (1 - math.cos(math.pi * k / n)) for k in range(n + 1)]

    def yt(u):
        return 5 * t * chord * (0.2969 * math.sqrt(u) - 0.1260 * u - 0.3516 * u ** 2 + 0.2843 * u ** 3 - 0.1036 * u ** 4)
    le = sk.sketchPoints.add(P(x, le_y, 0))
    ends = []
    for side in (1, -1):
        pts = adsk.core.ObjectCollection.create()
        pts.add(le)
        for u in ss[1:]:
            pts.add(P(x + side * yt(u), le_y - u * chord, 0))
        sp = sk.sketchCurves.sketchFittedSplines.add(pts)
        ends.append(sp.endSketchPoint)
    sk.sketchCurves.sketchLines.addByTwoPoints(ends[0], ends[1])
    assert sk.profiles.count == 1, sk.profiles.count
    f = root.features.extrudeFeatures.addSimple(sk.profiles.item(0), adsk.core.ValueInput.createByReal((z1 - z0) / 10.0),
                                                adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    b = T.copy(f.bodies.item(0))
    f.deleteMe(); sk.deleteMe()
    return move(b, 0, 0, z0)


# ---------------------------------------------------------------- appearances
_apps = {}


def appearance(design, name, rgb, opacity=1.0):
    if name in _apps:
        return _apps[name]
    a = design.appearances.itemByName(name)
    if not a:
        lib = app.materialLibraries.itemByName('Fusion Appearance Library')
        base = None
        want = 'Glass' if opacity < 1 else 'Plastic'
        for i in range(lib.appearances.count):
            cand = lib.appearances.item(i)
            if cand.name.startswith(want):
                base = cand
                break
        a = design.appearances.addByCopy(base, name)
        for p in a.appearanceProperties:
            cp = adsk.core.ColorProperty.cast(p)
            if cp and cp.value is not None:
                cp.value = adsk.core.Color.create(rgb[0], rgb[1], rgb[2], int(255 * opacity))
    _apps[name] = a
    return a


# ---------------------------------------------------------------- parts: hull frame
def bow_cap():
    # Printed spigot-down: tube seat step, 45 deg flare to a 2.4 mm bezel wall,
    # window recess opens upward. No overhang steeper than 45 deg.
    # 2.2 mm seat step for the tube, 45 deg flare, >= 2 mm everywhere around the recess.
    pts = [(17, -10.5), (22.3, -10.5), (22.8, -10), (22.8, 0), (24, 0), (27.6, 3.6), (27.6, 7.0)]   # spigot 45.6: 0.2 gap in the 46 bore
    pts += arc_pts(27.0, 7.0, 0.6, 0, 90, 4)[1:]
    # window seat 50.35 (was 50.4, user wanted it 0.05 tighter 2026-12-21). Pocket for the receiver
    # coil, measured by the user 2026-12-21: 20 inside, 42 outside, 2.5 thick -> 42.8 wide, 3.0 deep; 1.7 mm left to the tube seat
    pts += [(25.175, 7.6), (25.175, 4.0), (21.4, 4.0), (21.4, 1.0), (17, 1.0)]
    b = revolve(pts)
    sub(b, ann(0, 0, -7.4, -2.7, 2 * GLAND_ROOT_R, 50))   # O-ring gland 4.7 wide (~77 % fill), 3.3 mm under it
    return b


def sled_front():
    y0, y1 = -10.5, -183
    f = fit(bx(-30, 30, y0, y1, -30, FLOOR_TOP), y0, y1)
    for s in (1, -1):
        rail = fit(bx(16.4 * s, 20.5 * s, -17, -119, FLOOR_TOP, -5), -17, -119)
        sub(rail, bx(16.3 * s, 18.4 * s, -16, -120, -8.15, -4))            # PCB ledge, open on top: the board drops in (a lipped slot could not be loaded from either end)
        sub(rail, bx(16.3 * s, 17.2 * s, -16, -120, -6.3, -4))            # clear edge parts (J_EXP, C3)
        uni(f, rail)
        uni(f, fit(bx(17 * s, 19.4 * s, -121, -179, FLOOR_TOP, -4), -121, -179))   # battery walls 2.4
    sub(f, bx(-17.1, 17.1, -69.5, -122, FLOOR_TOP, -4))     # room for the 33.8 wide 2200 mAh battery: no stop wall, ledges trimmed
    sub(f, bx(16.3, 17.3, -17.0, -51.5, -9.95, -8.0))       # groove in the starboard ledge: the board's right pad column (x 15.8) has its solder joints over it
    for s in (1, -1):   # behind the board the side walls would be 0.3-0.8 mm slivers against the bore: the tube guides the battery
        sub(f, bx(17.0 * s, 25 * s, -69.5, -178.9, FLOOR_TOP, -4))
    uni(f, bx(-5.5, 5.5, -14.5, -17.3, FLOOR_TOP, 8.5))                              # front post: stops the board (it held the old camera)
    bulk = fit(bx(-30, 30, -179, -183, -30, 20), -179, -183)                      # battery stop + N20 mount
    wp = bx(-6, 6, -178, -184, -8, 0)                                              # wire pass, 45 deg roof (no 12 mm ceiling)
    uni(wp, rot(bx(-4.3, 4.3, -178, -184, -4.3, 4.3), 45, (0, 1, 0), (0, 0, 0)))
    sub(bulk, wp)
    sub(bulk, bx(-2.2, 2.2, -178, -184, 4, 30))    # wire slot above the battery: the battery covers the pass below
    for s in (1, -1):
        sub(bulk, cy(SX * s, NZ, -178, -184, 3.6), cy(SX * s, NZ, -178.9, -180, 4.4))   # N20 shaft + gearbox boss
        for dx in (-4.5, 4.5):
            sub(bulk, cy(SX * s + dx, NZ, -178, -184, 1.8))                        # 2x M1.6 into the N20 face
    uni(f, bulk)
    # wheel-weight ballast trays, open on top, 2 mm skin to the flat and the bore
    for ya, yb in FRONT_TRAYS:
        sub(f, tray(ya, yb))
    # T-slot for the rear sled's tongue (slides up from below; the tube keeps it in)
    sub(f, bx(-3, 3, -180.9, -184, -21, -13.8), bx(-6, 6, -179, -181.1, -21, -13.8))
    return print_flat(f, y0, y1)


def n20(s, ang=0.0):
    x = SX * s
    b = bx(x - 5.9, x + 5.9, -153, -179, NZ - 4.95, NZ + 4.95)
    for dx in (-4.5, 4.5):
        sub(b, cy(x + dx, NZ, -179.1, -176, 1.4))            # M1.6 tapped holes in the gearbox face
    uni(b, rot(d_cut(x, NZ, -179, -189, 3.0, 1.0), ang, (0, 1, 0), (x, 0, NZ)))   # 3 mm D-shaft
    return b


def battery():
    return bx(-16.9, 16.9, -70.5, -179, FLOOR_TOP, FLOOR_TOP + 18.5)     # JSumo 2S 2200 mAh, 33.8 x 108.5 x 18.5 measured


# ---------------------------------------------------------------- parts: aft frame
def rear_cap():
    # Printed outer face down. Spigot bore 34.4 -> 2.0 mm under the gland.
    b = revolve([(0, -386), (27, -386), (27, -380.5), (26.5, -380), (22.8, -380), (22.8, -372),
                 (22.3, -371.5), (17.2, -371.5), (17.2, -380), (0, -380)])
    sub(b, uni(cy(0, MZ, -380, -384.5, 18.0), cy(0, SZ, -380, -384.5, 16.6), bx(-4.5, 4.5, -380, -384.5, -2, 3.5)))   # wells, 1.5 floor; 0.75 clear round both discs like the tail ring (were 17.2 / 15.8, user 2026-12-22)
    for s in (1, -1):
        uni(b, cy(11 * s, -13, -380, -371.5, 6))      # sled locating bosses
        uni(b, cy(11 * s, -13, -371.5, -369.6, 2.8))  # locating pins
        uni(b, cy(12 * s, 10, -380, -372, 7))         # hose barb root
        uni(b, cy(12 * s, 10, -372, -362, 4.6))       # barb for 4 x 6 PU hose (10 mm push-on), 1.6 wall
        uni(b, cy(12 * s, 10, -366, -363.5, 5.1, 4.6))  # barb ridge
        uni(b, cy(12 * s, 10, -372, -370, 7, 4.6))    # cone at the barb's foot, where it would snap (user asked for stronger barbs 2026-12-22)
        sub(b, cy(12 * s, 10, -361, -374, 1.7), cy(12 * s, 10, -374, -374.5, 1.7, 2.2), cy(12 * s, 10, -374.5, -387, 2.2))   # water port 1.7 in the barb (was 2.2): 1.45 wall. 1.4 printed shut, so clear it with a 1.5 drill
        sub(b, cy(12 * s, 10, -386.01, -385.4, 3.4, 2.2))   # 45 deg flare at the bed face so the first layer can't close it
        sub(b, cy(19 * s, 8, -386.1, -381.5, 4.0))    # M3 brass insert for the tail screws
    # no antenna cable through the cap any more (user, 2026-12-23): its boss and hole are gone
    sub(b, ann(0, 0, -378.35, -373.65, 2 * GLAND_ROOT_R, 50))   # gland last, 4.7 wide
    return b


# Ballast trays for steel wheel weights. Section: 28.8 mm wide, z -17.5 up to the floor
# top, cut off by a 19.7 mm radius (2 mm inside the sled's 21.7 fit). Weights may stack
# above the floor top under the PCB, up to z -10.3 (1 mm under the solder tails).
FRONT_TRAYS = ((-22, -68), (-70, -117), (-123, -148.5), (-150.5, -176.5))     # hull frame
REAR_TRAYS = ((-155.1, -219.7 + D_F), (-233.0 + D_F, -254.0))                           # aft frame


def tray(y0, y1, ztop=FLOOR_TOP):
    return isect(bx(-14.4, 14.4, y0, y1, -17.5, ztop), cy(0, 0, y0, y1, 2 * 19.7))


def sled_rear():
    y0, y1 = -153, -322
    f = fit(bx(-30, 30, y0, y1, -30, FLOOR_TOP), y0, y1)
    uni(f, bx(-2.8, 2.8, -150.9, -153.1, FLAT_Z, -14.0), bx(-5.8, 5.8, -149.2, -151.0, FLAT_Z, -14.0))   # T-tongue
    # flange cradle: front wall (rod slots), oval flange pocket, back wall (barrel U)
    cr = fit(bx(-30, 30, -221.7 + D_F, -231 + D_F, -30, 4.0), -221.7 + D_F, -231 + D_F)
    for s in (1, -1):
        x = BX * s
        sub(cr, bx(x - 6.2, x + 6.2, -221.6 + D_F, -224.3 + D_F, BZ, 30), cy(x, BZ, -221.6 + D_F, -224.3 + D_F, 12.4))
        sub(cr, cy(x, BZ, -226.7 + D_F, -231.1 + D_F, SEAT_D), bx(x - 7.1, x + 7.1, -226.7 + D_F, -231.1 + D_F, BZ, 30))
    uni(f, cr)
    for s in (1, -1):       # flange pocket goes down into the floor (1.2 mm left under it)
        x = BX * s
        sub(f, ellipse_y(x, BZ, -224.2 + D_F, -226.8 + D_F, FL_POCKET_W, FL_POCKET_H), bx(x - 9.3, x + 9.3, -224.2 + D_F, -226.8 + D_F, BZ, 30))
    sub(f, bx(-2, 2, -224.2 + D_F, -226.8 + D_F, BZ - 8, 30))   # join the two pockets: no knife wall between flanges
    # barrel tail block: open-top 14.2 troughs, nozzle exits
    blk = fit(bx(-30, 30, -256, -287, -30, 4.0), -256, -287)
    for s in (1, -1):
        x = BX * s
        sub(blk, cy(x, BZ, -255, -285.6, SEAT_D), bx(x - 7.1, x + 7.1, -255, -285.6, BZ, 30))
        xn = x + NOZ_OFF * s
        sub(blk, cy(xn, BZ, -284, -288, 6.6), bx(xn - 3.3, xn + 3.3, -284, -288, BZ, 30))
    sub(blk, bx(-6.3, 6.3, -271, -288, -7.8, 30))   # servo goes in from above here, then slides back 13 mm
    uni(f, blk)
    # servo plate (ears screw to its aft face), 2.0 mm side bars
    sp = fit(bx(-8.3, 8.3, -305.4, -307.9, FLOOR_TOP, 21), -305.4, -307.9)
    sub(sp, bx(-6.3, 6.3, -305, -308.5, -7.6, 16.4))     # servo window
    sub(sp, rot(bx(-4.45, 4.45, -305, -308.5, 8.65, 17.55), 45, (0, 1, 0), (0, 0, 13.1)))   # 45 deg pointed roof: no flat bridge over 3.3 mm
    for z in (-10.4, 18.4):
        sub(sp, cy(0, z, -305, -308.5, 1.6))
    uni(f, sp)
    for s in (1, -1):
        if MOTOR == 'motorobit':   # the shorter can sits further aft; stops reach 2.5 mm over its rim, clear of the tabs at x 9
            uni(f, fit(bx(11.2 * s, 19 * s, CAN_Y0 + 4, CAN_Y0, -16, -4), CAN_Y0 + 4, CAN_Y0))
        else:
            uni(f, fit(bx(13.5 * s, 19 * s, -318, -322, -16, -4), -318, -322))      # can rear stops
    cr = fit(bx(-30, 30, -322, -369.5, -30, MZ), -322, -369.5)                   # motor cradle rails
    sub(cr, cy(0, MZ, -321, -370, BAY_D))
    for s in (1, -1):
        for yc in (-334, -358):
            sub(cr, cz(17.2 * s, yc, -11.5, MZ + 0.1, 1.6))                       # M2 pilots
    uni(f, cr)
    plate = fit(bx(-30, 30, -369.5, -371.5, -30, 1.5), -369.5, -371.5)
    if MOTOR == 'motorobit':   # thick front wall up to the can face: the 17 mm shaft then ends inside the coupling hub
        uni(plate, fit(bx(-30, 30, CAN_Y1 - 0.1, -369.5, -30, 1.5), CAN_Y1 - 0.1, -369.5))
        sub(plate, cy(0, MZ, CAN_Y1, -372, 10.6), cy(-15.5, -3, CAN_Y1, -369.4, 4.6))   # boss room; coax still dropping here
        sub(plate, bx(-17.8, -13.2, CAN_Y1, -369.4, -3, 2))     # ...so its hole is a slot open on top: lay the coax in
    sub(plate, cy(0, MZ, -369, -372, 10.6), cy(-15.5, -3, -369, -372, 3.8))
    sub(plate, bx(-5.3, 5.3, CAN_Y1 if MOTOR == 'motorobit' else -369, -372, MZ, 5))     # slot open upward: the motor's boss and shaft drop in
    for s in (1, -1):
        sub(plate, cy(11 * s, -13, -369, -372, 3.2))
    uni(f, plate)
    for ya, yb in REAR_TRAYS:
        sub(f, tray(ya, yb))
    return print_flat(f, y0, -371.5)


def screw_angle(t):
    """Lead screw rotation (deg) that puts the nut at thumb position t."""
    return SCREW_DIR * (t - T_EMPTY) / PITCH * 360.0


def d_cut(x, z, y0, y1, d, flat, axis='y', up=(0, 1)):
    """D-shaped hole/shaft: circle d with a flat `flat` mm from the centre, toward +z
    (or +y for vertical posts)."""
    if axis == 'y':
        return isect(cy(x, z, y0, y1, d), bx(x - d, x + d, y0, y1, z - d, z + flat))
    return isect(cz(x, z, y0, y1, d), bx(x - d, x + d, z - d, z + flat, y0, y1))   # here z is the y position


def hex_y(x, z, y0, y1, af):
    """Hexagon prism along Y, `af` across the flats (flats left and right, corners up and down)."""
    h = bx(x - af / 2, x + af / 2, y0, y1, z - af, z + af)
    for a in (60, -60):
        isect(h, rot(bx(x - af / 2, x + af / 2, y0, y1, z - af, z + af), a, (0, 1, 0), (x, 0, z)))
    return h


BOLT_HEAD = -163.2          # underside of the M5 bolt head (aft frame)
BOLT_L = 54.0               # M5 fully threaded, 55 mm (a 60 mm one cut by 5): longer hits the syringe flange
NUT_A, NUT_B = 7.1, 11.3    # nut pocket: this far behind the thumb face
HEX_POCKET = 8.30          # M5 nut / bolt head (8.0 across flats): 8.25 printed too tight, +0.05 as on the magnets


def drive_coupler(s):
    """Printed cup on the N20 D-shaft that holds the bolt's hex head. The head slides in from
    the side. The 5.4 collar clears the M1.6 heads and takes the push load on the bulkhead."""
    x = SX * s
    w = uni(cy(x, NZ, -153.2, -154.5, 5.4), cy(x, NZ, -154.4, -164.8, 11.8))
    sub(w, d_cut(x, NZ, -153.1, -159.3, 3.1, 1.05))                              # D-bore on the N20 shaft
    sub(w, hex_y(x, NZ, -159.5, BOLT_HEAD, HEX_POCKET), bx(x - HEX_POCKET / 2, x + HEX_POCKET / 2, -159.5, BOLT_HEAD, NZ, NZ + 9))
    sub(w, cy(x, NZ, BOLT_HEAD + 0.1, -165, 5.3), bx(x - 2.65, x + 2.65, BOLT_HEAD + 0.1, -165, NZ, NZ + 9))
    return w


def bolt(s):
    x = SX * s
    return uni(hex_y(x, NZ, -159.65, BOLT_HEAD + 0.05, 8.0), cy(x, NZ, BOLT_HEAD + 0.1, BOLT_HEAD - BOLT_L, 5.0))


def m5_nut(s, t):
    x = SX * s
    return sub(hex_y(x, NZ, t - NUT_A - 0.1, t - NUT_B + 0.1, 8.0), cy(x, NZ, t, t - 15, 5.0))


def nut_carrier(s, t):
    """Yoke dropped over the UNCUT thumb pad from above; an M5 nut slides into the slot on
    top. The front is bored out so the carrier can pass over the drive coupler."""
    x, xs = BX * s, SX * s
    c = fit(bx(1.0 * s, 21.5 * s, t + 3, t - 5.2, -12.5, NZ + 7.0), t + 3, t - 5.2, 21.4)
    uni(c, fit(cy(xs, NZ, t + 3, t - 13.0, 14.4), t + 3, t - 13.0, 21.4))
    uni(c, fit(bx(xs - 6, xs + 6, t + 3, t - 13.0, NZ, NZ + 7.0), t + 3, t - 13.0, 21.4))
    sub(c, bx(-30, 30, t + 4, t - 14, NZ + 7.0, 40))      # one flat top: this face goes on the print bed
    sub(c, cy(x, BZ, t + 0.2, t - 2.2, TH_SLOT_D), bx(x - 8.9, x + 8.9, t + 0.2, t - 2.2, BZ, -14))   # thumb pad
    sub(c, bx(x - 6.2, x + 6.2, t - 2.1, t - 5.3, -14, BZ + 6.2))                                    # plunger cross
    sub(c, cy(xs, NZ, t + 3.1, t - 5.7, 12.4))                                                        # coupler
    sub(c, cy(xs, NZ, t - 5.6, t - 13.1, 5.4))                                                        # bolt passes through
    sub(c, hex_y(xs, NZ, t - NUT_A, t - NUT_B, HEX_POCKET), bx(xs - HEX_POCKET / 2, xs + HEX_POCKET / 2, t - NUT_A, t - NUT_B, NZ, NZ + 12))
    return c


def motor_clamp(y0, y1):
    """Top strap over the RS380 can; its boss doubles as a bushing for the spoke."""
    c = isect(ann(0, MZ, y0, y1, BAY_D, 33.4), bx(-20, 20, y0, y1, MZ, 20))
    sub(c, bx(-3.4, 3.4, y0, y1, 0, SZ - 1.2))                    # notch: the spoke runs 1 mm over the can
    for s in (1, -1):
        uni(c, bx(14.45 * s, 20.3 * s, y0, y1, MZ, MZ + 4))
        sub(c, cz(17.2 * s, (y0 + y1) / 2, MZ - 1, MZ + 5, 2.3))   # M2 clearance
        sub(c, cz(17.2 * s, (y0 + y1) / 2, MZ + 4, MZ + 9, 4.2))   # spot face for the screw head
    sub(c, cy(0, MZ, y0 + 1, y1 - 1, BAY_D))                       # ears never reach into the motor's bore
    uni(c, bx(-3.4, 3.4, y0, y1, SZ - 1.2, 13.0))
    sub(c, cy(0, SZ, y0 + 1, y1 - 1, 2.4), bx(-1.2, 1.2, y0 + 1, y1 - 1, 0, SZ))   # open-bottom spoke bushing
    return c


PROP_MAG = [(4.57 * math.cos(math.radians(45 + 90 * k)), 4.57 * math.sin(math.radians(45 + 90 * k))) for k in range(4)]   # 4.57: 0.8 web between the wide pockets, 0.86 rim
RUD_MAG = [(3.6, 0), (-3.6, 0)]
CRANK = 5.0             # crank pin radius on the outer rudder disc


MAG_POCKET = 5.40      # 5 x 3 magnets (4.98 measured). The user's printer made 5.65 pockets 5.3 wide (2026-12-20),
                       # so drawn 5.40 to print about 5.05. Depth drawn about 0.8 deeper than wanted (3.1 printed 2.2)


def mags(z, pos, y0, y1, d=5.0):
    return [cy(dx, z + dz, y0, y1, d) for dx, dz in pos]


def coupling(z, d, pos, disc, pocket, hub=None, bore=None, pip=None):
    """Disc with magnet pockets open on the face toward the cap wall; the shaft only
    enters the hub, so no thin web between bore and magnets."""
    b = cy(0, z, disc[0], disc[1], d)
    if pip:             # 2 mm thrust pip on the axis: the magnets' pull rubs here, not on the rim
        uni(b, cy(0, z, pip, pip + (0.35 if pip > disc[1] else -0.35), 2.0))
    if hub:
        uni(b, cy(0, z, hub[0], hub[1], hub[2]))
    for m in mags(z, pos, pocket[0], pocket[1], MAG_POCKET):
        sub(b, m)
    if bore:
        if len(bore) > 3:
            sub(b, d_cut(0, z, bore[0], bore[1], bore[2], bore[3]))
        else:
            sub(b, cy(0, z, bore[0], bore[1], bore[2]))
    return b


def spoke_hub():
    h = cy(0, SZ, -314, -321.8, 9)
    sub(h, cy(0, SZ, -313.9, -318.4, 4.7))           # press on MG90S spline + M2 horn screw
    sub(h, d_cut(0, SZ, -318.4, -322, 2.2, 0.85))      # D-bore on the spoke's filed flat
    return h


TAIL_SPLIT = -392.6      # tail = ring (flange, disc pockets as through holes) + body, glued; the
                         # body prints face down on this plane, so the pocket ceiling is the bed


def tail():
    """Whole tail, before it is split into ring + body."""
    P = TAIL_SPLIT
    t = loft([(-386, 0, 0, 27), (-393, 0, -0.8, 25.6), (-399, 0, -1.5, 23.5), (-404, 0, -4, 17.2),
              (-408, 0, -6, 11), (-410, 0, -7, 7)])
    uni(t, cy(0, MZ, -409.9, -414.5, 14))           # bearing hub, duct sleeve sits on it
    fin = foil(-386, 42, 0.12, -38, -20)            # lower fin
    sub(fin, bx(-5, 5, -409.9, -430, -27.2, -19))   # its top edge carries the duct
    uni(t, fin)
    sub(t, cy(0, MZ, -385.9, P, 18.0), cy(0, MZ, P, -394.9, 9.2))   # outer prop disc + hub; 9.2 so the forward bearing passes to its seat
    sub(t, cy(0, SZ, -385.9, P, 16.6), bx(-4.5, 4.5, -385.9, P, -2, 3.5))   # outer rudder disc, merged; prop 0.75, rudder 0.65 clear all round (were 0.35, user asked for bigger 2026-12-21)
    if STEER == 'gear':
        G = GD; c = 0.45; rc = G['rt'] + c; top = SZ + G['UB'] + 0.15
        # disc gear: its tip radius + 0.45, ending in a 45 deg cone (prints without support)
        sub(t, cy(0, SZ, -391.0, YR + G['ht'], 2 * rc), cy(0, SZ, YR + G['ht'], YR + G['ht'] - rc + 1.2, 2 * rc, 2.4))
        # rudder gear: same envelope (its back follows the back cone, so the tail's sloping top keeps its skin)
        sub(t, cz(0, YR, SZ + G['tt'] - 0.4, SZ + G['ht'], 2 * rc),
            cz(0, YR, SZ + G['ht'], top, 2 * rc, 2 * ((G['ub'] - G['UB']) * G['cot'] + c)),
            bx(-rc, rc, YR, -385.9, SZ + G['tt'] - 0.4, top))          # and its way in from the front
        sub(t, bx(-rc, rc, YR + 2.0, -385.9, SZ, SZ + G['tt'] - 0.3))    # no thin floor between the two gear pockets
        sub(t, cz(0, YR, top - 0.1, 21.0, 3.4), bx(-1.7, 1.7, YR, P, top - 0.1, 21.0))   # shaft slot; the ring's tongue closes it
        sub(t, cz(0, YR, 20.6, 30, 7.0), bx(-3.5, 3.5, YR, P, 20.6, 30))             # rudder hub recess, open forward
        sub(t, cy(0, SZ, YR + 2.0, YR - 6.4, 2.4))                # disc axle runs here (drill 2.1)
    else:
        sub(t, sub(cy(0, SZ, -391.5, -394.3, 13.4), cy(0, SZ, -391.4, -394.4, 6.8)))   # crank pin sweep around the axle boss
        sub(t, cy(0, SZ, -391.5, P, 6.8))               # clears the disc hub; the boss top is the split plane
        sub(t, cy(0, SZ, P, -394.4, 2.2))               # axle runs in the boss
        sub(t, bx(-5.6, 5.6, -391.5, -399.4, 12.4, 19.2))   # rudder arm pocket
        sub(t, bx(-5.6, 5.6, -390.4, -391.6, 14.5, 19.2))   # arm corners swing forward over the disc
    sub(t, cy(0, MZ, -385, -415, 3.4))              # shaft clearance
    sub(t, cy(0, MZ, -394.9, -398.2, 9.2), cy(0, MZ, -411, -414.6, 9.2))   # 3x9x3 bearing seats
    if STEER != 'gear':
        sub(t, cz(0, -396, 0, 13, 2.1))                 # rudder post lower bearing
        sub(t, cz(0, -396, 18.5, 30, 7.4))              # rudder hub exit (7.4 so it crosses the split plane, not grazes it)
    for s in (1, -1):
        sub(t, cy(12 * s, 10, -385, -402.5, 4))     # water to the ballast barbs
        sub(t, cy(19 * s, 8, -385, -391, 3.4))      # M3 x 10 tail screws
        sub(t, cy(19 * s, 8, -390.9, -404, 6.2))    # counterbores, open aft for the driver
    sub(t, cy(-15.5, -3, -385, -407, 3.6))            # coax exit
    return t


def tail_parts():
    """(ring, body): the ring holds the discs' pockets, the body prints face down on the
    split plane. Two 2 mm spoke-offcut dowels (holes 2.2 x 3) align them for the glue joint."""
    P = TAIL_SPLIT
    whole = tail()
    ring = sub(T.copy(whole), bx(-60, 60, P, -470, -80, 80))
    body = sub(T.copy(whole), bx(-60, 60, -370, P, -80, 80))
    for s in (1, -1):
        sub(ring, cy(14 * s, -17, P + 3.0, P - 0.1, 2.2))
        sub(body, cy(14 * s, -17, P + 0.1, P - 3.0, 2.2))
    if STEER == 'gear':     # tongue in the body's shaft slot: with the slot's round end it makes the rudder's bearing
        uni(ring, bx(-1.6, 1.6, P + 0.05, YR + 1.75, SZ + GD['UB'] + 0.2, 20.95))   # flat end 0.25 in front of the shaft
    return ring, body


def duct():
    # Separate print, front face down: duct ring 1.2 wall (was 2.2; user had it thinned from the
    # inside 2026-12-21, tip gap now 2), 3 stators, sleeve that slides onto the tail's bearing hub, then epoxy.
    d = revolve([(18, -410), (19.2, -410), (20.2, -411), (20.2, -428), (19, -428), (19, -411)])
    skin = move(revolve([(0, -410), (19.2, -410), (20.2, -411), (20.2, -414), (0, -414)]), 0, 0, MZ)
    move(d, 0, 0, MZ)
    uni(d, ann(0, MZ, -410, -414.5, 14.2, 18.2))
    for a in (90, 210, 330):
        st = bx(-1.0, 1.0, -410, -414, MZ + 8.6, MZ + 19.7)
        rot(st, a - 90, (0, 1, 0), (0, 0, MZ))
        uni(d, isect(st, skin))      # stop at the ring's outer face
    return d


def propeller():
    p = cy(0, MZ, -415, -423, 7)
    for k in range(4):
        bl = bx(-4.5, 4.5, -418.1, -419.9, MZ + 3, MZ + 17)
        rot(bl, 25, (0, 0, 1), (0, -419, 0))
        rot(bl, 90 * k, (0, 1, 0), (0, 0, MZ))
        uni(p, bl)
    uni(p, cy(0, MZ, -414.05, -415, 4.6))               # thrust boss on the aft bearing's inner race
    sub(p, d_cut(0, MZ, -414, -424, 2.1, 0.85))         # D-bore on the spoke's filed flat
    return p


def rudder():
    if STEER == 'gear':     # same blade on the gear version's hinge (YR); shaft ends in the gear's D-bore
        dy = YR + 396
        r = foil(-391.2 + dy, 24, 0.15, 25, 45)
        sub(r, bx(-5, 5, -390 + dy, -394.6 + dy, 24, 27))
        uni(r, cz(0, YR, 21, 45, 6))
        uni(r, d_cut(0, YR, SZ + GD['tr'] + 0.3, 21.1, 3.0, 1.0, 'z'))
        return r
    r = foil(-391.2, 24, 0.15, 25, 45)              # hinge at 20 % chord (y -396)
    sub(r, bx(-5, 5, -390, -394.6, 24, 27))         # clears the fairing ahead of the hinge
    uni(r, cz(0, -396, 21, 45, 6))
    # one piece with its own printed shaft (no metal post): D-shaft through the arm, flat
    # forward; its step rests on the arm pocket floor (z 12.4); the 2 mm pin below runs in
    # the tail's old post hole (drawn 2.1, drilled 2.1 by hand)
    uni(r, d_cut(0, -396, 12.45, 21.1, 3.0, 1.0, 'z'))
    uni(r, cz(0, -396, 8.0, 12.5, 2.0))
    return r


GEAR_N, GEAR_R, GEAR_B = 8, 4.25, 2.0          # 1:1 straight bevel pair: 8 teeth, module 1.0625, 45 deg cones, face 2.0
GEAR_HAK, GEAR_BL = 0.85, 0.35                  # addendum / module (short teeth = wider tips), backlash at the heel pitch circle
DISC_BACK = -390.8                              # gear version: back plane of the disc gear, 0.6 inside the outer rudder disc


def gear_dims():
    d = math.radians(45)
    R, N, B = GEAR_R, GEAR_N, GEAR_B
    m = 2 * R / N
    Re = R / math.sin(d); ha, hf = GEAR_HAK * m, 1.25 * m
    fa = d + math.atan(ha / Re); ra = d - math.atan(hf / Re)
    ub = Re / math.cos(d); k = (Re - B) / Re; ut = k * ub; cot = 1 / math.tan(d)
    hr = ub * cot / (math.tan(ra) + cot)            # heel root (u along the axis from the apex)
    ht = ub * cot / (math.tan(fa) + cot)            # heel tip
    tt = ut * cot / (math.tan(fa) + cot)            # toe tip
    tr = ut * cot / (math.tan(ra) + cot)            # toe root
    return dict(d=d, m=m, Re=Re, fa=fa, ra=ra, ub=ub, ut=ut, cot=cot, hr=hr, ht=ht, rt=ht * math.tan(fa),
                tt=tt, rtt=tt * math.tan(fa), tr=tr, UB=hr + 0.6)


GD = gear_dims()
YR = DISC_BACK - GD['UB'] if STEER == 'gear' else -396.0     # rudder hinge axis; gear version: disc gear's back on the disc


def _add(a, b, k=1.0):
    return tuple(a[i] + k * b[i] for i in range(3))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _unit(a):
    n = math.sqrt(sum(c * c for c in a))
    return tuple(c / n for c in a)


def bevel(axis, e1, phase, bore, plate):
    """Straight bevel gear with its cone apex at (0, YR, SZ). axis: unit vector from the
    apex to the gear's back; e1: angle 0; phase 0 = tooth on e1, 0.5 = gap on e1.
    Flanks are planes through the apex (straight 20 deg rack profile at every section).
    Back at GD['UB'] from the apex: it prints on the bed, teeth up (back cone 45 deg).
    plate: flat back plate as wide as the teeth (glue face); else the back follows the back cone.
    bore: (diameter, D-flat or None)."""
    O = (0.0, YR, SZ)
    a = axis; e2 = _cross(a, e1)
    N, Rp = GEAR_N, GEAR_R
    G = GD; d = G['d']; al = math.radians(20); Re = G['Re']; ub, ut, cot, UB = G['ub'], G['ut'], G['cot'], G['UB']

    def cone(u0, r0, u1, r1):
        return T.createCylinderOrCone(P(*_add(O, a, u0)), max(r0, 0.001) / 10.0, P(*_add(O, a, u1)), max(r1, 0.001) / 10.0)
    def heel():
        return cone(0, ub * cot, ub, 0)
    def toe():
        return cone(0, ut * cot, ut, 0)
    blank = isect(cone(0.01, 0.01 * math.tan(G['fa']), 9, 9 * math.tan(G['fa'])), heel())
    sub(blank, toe())
    pitch = 2 * math.pi / N
    psi = (math.pi * Rp / N + GEAR_BL) / 2 / Rp           # half gap at the heel pitch circle (gap = half the circular pitch + backlash)
    for j in range(N):
        pc = (j + 0.5 - phase) * pitch
        gap = None
        for sgn in (1, -1):
            pf = pc + sgn * psi
            rd = _add(tuple(math.cos(pf) * c for c in e1), e2, math.sin(pf))
            td = _add(tuple(-math.sin(pf) * c for c in e1), e2, math.cos(pf))
            Pp = _add(_add(O, a, Re * math.cos(d)), rd, Rp)
            g = _unit(_add(tuple(math.cos(d) * c for c in a), rd, math.sin(d)))
            nc = _unit(_add(tuple(math.cos(d) * c for c in rd), a, -math.sin(d)))
            dd = _add(tuple(math.cos(al) * c for c in nc), td, sgn * math.sin(al))
            dd = _unit(_add(dd, g, -sum(dd[i] * g[i] for i in range(3))))
            n = _cross(g, dd)
            rc = _add(tuple(math.cos(pc) * c for c in e1), e2, math.sin(pc))
            Q = _add(_add(O, a, Re * math.cos(d)), rc, Rp)
            if sum(n[i] * (Q[i] - Pp[i]) for i in range(3)) < 0:
                n = tuple(-c for c in n)
            S = 24.0
            ob = adsk.core.OrientedBoundingBox3D.create(P(*_add(Pp, n, S / 2)), adsk.core.Vector3D.create(*g),
                                                        adsk.core.Vector3D.create(*dd), S / 10, S / 10, S / 10)
            hb = T.createBox(ob)
            gap = hb if gap is None else isect(gap, hb)
        sub(blank, gap)
    root = isect(cone(0.01, 0.01 * math.tan(G['ra']), 9, 9 * math.tan(G['ra'])), heel())
    sub(root, toe())
    uni(blank, root)
    if plate:
        uni(blank, cone(G['hr'], G['rt'], UB, G['rt']))
    if bore[1] is None:
        uni(blank, cone(G['tr'] - 0.5, 2.2, UB, 2.2))       # hub
    else:
        uni(blank, cone(G['tr'] + 0.3, 2.6, UB, 2.6))
    isect(blank, cone(0, 9, UB, 9))
    if bore[1] is None:
        sub(blank, cone(0, bore[0] / 2, UB + 1, bore[0] / 2))
    else:
        sub(blank, d_cut(0, YR, SZ, SZ + UB + 1, bore[0], bore[1], 'z'))
    return blank


DISC_FLAT = 6.6     # gear version: flat on the outer rudder disc, this far below the axis (shows which way is down)
DRIVE_POCKET = 5.45  # magnet pockets of this disc, printed pocket side down: 5.40 once came out 5.15, 5.28 came out 4.85; user asked for bigger again 2026-12-21
DRIVE_BORE, DRIVE_OD = 2.4, 15.3     # 2 mm axle glued in (small holes print about 0.35 under); disc 0.2 wider to keep the rim
DRIVE_MAG = [(4.375, 0), (-4.375, 0)]     # further out than the inner disc's 3.6: leaves a 0.45 wall to the axle hole, 0.55 to the rim; same magnet grip (computed)
AXLE_Y = (-386.15, YR - 6.0)     # spoke through the outer rudder disc; its front end is the thrust pip on the cap wall


def disc_gear():
    """The teeth on the back of the outer rudder disc."""
    return bevel((0, 1, 0), (0, 0, 1), 0.5, (2.0, None), True)


def rudder_drive():
    """Outer rudder disc + bevel gear in one print: magnet face on the bed, teeth up. No printed
    pip (it would lift the face off the bed): the axle goes right through and does that job."""
    b = cy(0, SZ, -386.5, DISC_BACK - 0.6, DRIVE_OD)
    uni(b, disc_gear())
    for m in mags(SZ, DRIVE_MAG, -386.4, -390.4, DRIVE_POCKET):
        sub(b, m)
    for x, z in DRIVE_MAG:           # small 45 deg flare at the bed face, against elephant foot
        sub(b, cy(x, SZ + z, -386.4, -386.7, DRIVE_POCKET + 0.3, DRIVE_POCKET - 0.3))
    sub(b, cy(0, SZ, -386, YR, DRIVE_BORE), bx(-9, 9, -385, -392, SZ - 9, SZ - DISC_FLAT))
    return b


def rudder_gear():
    """On the rudder's D-shaft (glue)."""
    return bevel((0, 0, 1), (0, 1, 0), 0.0, (3.4, 1.2), False)


def rudder_arm():
    a = bx(-3.3, 3.3, -391.6, -395, 13.2, 18.7)
    uni(a, cz(0, -396, 13.2, 18.7, 6.4))            # 0.2 short of the pocket's back wall (-399.4)
    sub(a, bx(-1.3, 1.3, -391.5, -393.2, 12.4, 16.2))   # slot for the crank pin, open below
    sub(a, d_cut(0, -396, 12, 19, 3.4, 1.2, 'z'))   # on the rudder's 3.0 D-shaft: +0.4 because this printer prints small holes ~0.35 under
    return a


# ---------------------------------------------------------------- hardware (aft frame)
def barrel(s):
    x = BX * s
    b = ann(x, BZ, F_A - FL_T, -284.5, SY_ID, SY_OD)
    uni(b, sub(ellipse_y(x, BZ, F_A, F_A - FL_T, FL_W, FL_H), cy(x, BZ, F_A + 0.5, F_A - FL_T - 0.5, SY_ID)))
    xn = x + NOZ_OFF * (1 if x > 0 else -1)
    uni(b, cy(x, BZ, -284.5, -285.5, SY_OD), cy(xn, BZ, -285.5, -285.5 - NOZ_L, NOZ_D))
    sub(b, cy(xn, BZ, -284, -286 - NOZ_L, 1.6))
    return b


def plunger(s, t):
    x = BX * s
    p = cy(x, BZ, t, t - TH_T, TH_D)
    uni(p, bx(x - ROD_W / 2, x + ROD_W / 2, t - TH_T, t - 72.3, BZ - 0.6, BZ + 0.6))
    uni(p, bx(x - 0.6, x + 0.6, t - TH_T, t - 72.3, BZ - ROD_W / 2, BZ + ROD_W / 2))
    uni(p, cy(x, BZ, t - 72.3, t - 80.3, SY_ID))      # plunger 80.3 long: thumb top to nozzle tip is 90 with the nozzle 9.7
    return p


def spoke():
    sp = cy(0, SZ, -318.5, -380.2, 2)
    for y0, y1 in ((-318.4, -322.2), (-375.6, -380.3)):
        sub(sp, bx(-2, 2, y0, y1, SZ + 0.75, SZ + 2))       # filed flats: servo hub and inner disc
    return sp


def prop_shaft():
    sh = cy(0, MZ, -390.0, -424.5, 2)
    for y0, y1 in ((-389.9, -394.7), (-414.05, -424.6)):
        sub(sh, bx(-2, 2, y0, y1, MZ + 0.75, MZ + 2))       # filed flats: outer disc and propeller
    return sh


def fasteners():
    """Screws shown at their minor diameter where they cut their own thread."""
    out = []
    for s in (1, -1):                       # N20 gearbox face, M1.6 x 6 (hull frame)
        for dx in (-4.5, 4.5):
            x = SX * s + dx
            out.append(('M1.6x6 N20', uni(cy(x, NZ, -183, -184, 3.0), cy(x, NZ, -177, -183, 1.4))))
    aft = []
    for s in (1, -1):                       # motor clamps, M2 x 8
        for yc in (-334, -358):
            aft.append(('M2x8 clamp', uni(cz(17.2 * s, yc, -3, -1.6, 3.8), cz(17.2 * s, yc, -11, -3, 1.6))))
    for z in (-10.4, 18.4):                 # MG90S ear screws (supplied with the servo)
        aft.append(('MG90S screw', uni(cy(0, z, -301.9, -302.9, 3.6), cy(0, z, -302.9, -307.5, 1.6))))
    for s in (1, -1):                       # tail: M3 x 8 into heat-set brass inserts
        aft.append(('M3 brass insert', ann(19 * s, 8, -382.0, -386.0, 2.5, 4.0)))
        aft.append(('M3x8 tail', uni(cy(19 * s, 8, -390.9, -393.9, 5.5), cy(19 * s, 8, -382.9, -390.9, 2.4))))
    return out + [(n, A(b)) for n, b in aft]


def servo():
    b = bx(-6.1, 6.1, -287, -309.7, 4 - 11.4, 4 + 11.4)
    ears = bx(-6.1, 6.1, -302.9, -305.4, 4 - 16.25, 4 + 16.25)
    for z in (-10.4, 18.4):
        sub(ears, cy(0, z, -302, -306, 2))
    uni(b, ears, cy(0, SZ, -309.7, -313.7, 11.8), cy(0, SZ, -313.7, -318.2, 4.6))
    return b


def rs380():
    if MOTOR == 'motorobit':   # boss size not given by the shop: 7 x 1.5 assumed (the wall leaves 10.6 x 6.9 for it)
        b = cy(0, MZ, CAN_Y0, CAN_Y1, CAN_D)
        uni(b, cy(0, MZ, CAN_Y1, CAN_Y1 - 1.5, 7.0), d_cut(0, MZ, CAN_Y1, CAN_Y1 - 17.0, 2.1, 0.55))     # shaft as measured by the user
        for s in (1, -1):
            sub(b, cy(12.5 * s, MZ, CAN_Y1 + 3.6, CAN_Y1 - 0.1, 2.5))
        return b
    b = cy(0, MZ, -322.5, -369.5, 28.6)
    uni(b, cy(0, MZ, -369.5, -371.5, 9.8), cy(0, MZ, -371.5, -380.3, 2.3))
    for s in (1, -1):
        sub(b, cy(12.5 * s, MZ, -366, -369.6, 2.5))
    return b


def hose(s):
    pts = [((BX + NOZ_OFF) * s, -287, BZ), ((BX + NOZ_OFF) * s, -295, BZ), (11.6 * s, -304, 0.5), (12 * s, -312, 6),
           (12 * s, -322, 10), (12 * s, -370, 10)]
    h = None
    for a, b in zip(pts[:-1], pts[1:]):
        o = seg(a, b, 6)
        h = o if h is None else uni(h, o)
    for p in pts[1:-1]:
        uni(h, T.createSphere(P(*p), 0.3))
    for a, b in zip(pts[:-1], pts[1:]):
        aa = a if a is not pts[0] else (a[0], a[1] + 1, a[2])
        bb = b if b is not pts[-1] else (b[0], b[1] - 1, b[2])
        sub(h, seg(aa, bb, 4))
    for p in pts[1:-1]:
        sub(h, T.createSphere(P(*p), 0.2))
    return h


# ---------------------------------------------------------------- electronics (looks + wiring)
# XIAO and TB6612 plug into a short breadboard (rows 1-16) on the sled ledges. Behind it the
# battery lies on the sled floor; TB9051, MP1584, fuse and XT60 are taped on top of it.
DESIGN_DIR = os.path.dirname(os.path.abspath(__file__))


def cable_spec():
    g = {'__file__': os.path.join(DESIGN_DIR, 'cable_spec.py')}
    exec(open(DESIGN_DIR + r'\cable_spec.py').read(), g)
    return g


def poly_wire(pts, d):
    """Round cable along a polyline."""
    w = T.createSphere(P(*pts[0]), d / 20.0 * 1.001)
    for a, b in zip(pts[:-1], pts[1:]):
        if math.dist(a, b) < 0.05:
            continue
        # joint ball slightly fatter than the cable: equal radii make the union fail
        uni(w, seg(a, b, d), T.createSphere(P(*b), d / 20.0 * 1.012))
    return w


def charging_dock():
    """One-piece cup, printed back face down with no supports: it slides over the nose and 20 mm of the tube.
    The coil sits inside, its small board is taped on a flat on the starboard side. Kept thin so it prints fast (user, 2026-12-23)."""
    d = cy(0, 0, -20.0, 12.1, 60)
    uni(d, bx(15, 30, -20.0, 12.1, -13, 13))          # flat 26 x 32 for the board (user: board on the side)
    sub(d, cy(0, 0, -21.0, 7.6, 56.0), cy(0, 0, -20.01, -19.5, 57.0, 56.0))   # 55.2 nose + 0.4 all round; the nose rests at y 7.6
    sub(d, cy(0, 0, 7.5, 10.1, 44.0))                 # coil 42 x 2.5, 2 mm behind it
    sub(d, cy(0, 0, 9.0, 13.0, 10))                   # lets the air out, and a push-out hole
    sub(d, bx(17.0, 25.0, 7.5, 13.0, -6, 6),          # both coil wires (and their tape) drop in here...
        bx(24.0, 31.0, 7.5, 13.0, -2.5, 2.5))         # ...and leave through the side, below the back face
    return d


def electronics(design, comp, cart, wiring):
    S = cable_spec()
    COL, row, BB_Z1, ON = S['COL'], S['row'], S['BB_TOP'], S['ON']
    C = {'bb': (238, 236, 228), 'gold': (212, 170, 60), 'black': (22, 22, 22),
         'silver': (190, 192, 196), 'xiao': (28, 30, 34), 'red': (170, 25, 35), 'green': (20, 100, 60),
         'blue': (25, 70, 160), 'trim': (40, 110, 220), 'grey': (80, 82, 86), 'white': (240, 240, 240),
         'wred': (215, 30, 30), 'wblk': (30, 30, 30), 'worg': (245, 140, 0), 'wpur': (140, 60, 190),
         'wblu': (0, 110, 210), 'wgrn': (0, 155, 90), 'wbrn': (140, 85, 35), 'wpnk': (225, 50, 140),
         'wyel': (240, 210, 20), 'wgry': (150, 150, 155), 'wcya': (0, 170, 190), 'wwht': (225, 225, 225), 'flex': (200, 140, 40),
         'xt': (235, 190, 20)}

    def part(name, bodies, grp):
        occ = comp(name, [(n, b) for n, b, c in bodies], None, grp)
        for k, (n, b, c) in enumerate(bodies):
            occ.component.bRepBodies.item(k).appearance = appearance(design, 'E ' + c, C[c])

    def many(boxes):
        w = bx(*boxes[0])
        for q in boxes[1:]:
            uni(w, bx(*q))
        return w

    def discs(points, z0, z1, d):
        w = None
        for x, y in points:
            o = cz(x, y, z0, z1, d)
            w = o if w is None else uni(w, o)
        return w

    # single-layer circuit board (pcb/make_pcb.py): board, solder joints, sockets, loose parts
    z0, z1 = S['PCB_Z0'], S['PCB_Z1']
    joints = discs([(q['x'], q['y']) for q in S['PCB']], z0 - 1.5, z0, 1.8)
    # standing parts at their body positions in pcb/make_pcb.py (BODIES)
    res = discs([(12.1, -34.9), (15.8, -49.7), (-13.0, -35.1)], z1, z1 + 8, 2.4)     # R1, R2, R3
    part('Circuit board 36 x 50 mm', [
        ('Board', bx(-18, 18, -67.6, -17.6, z0, z1), 'bb'), ('Solder joints', joints, 'silver'),
        ('Sockets', many([(COL[c] - 1.25, COL[c] + 1.25, row(f) + 1.27, row(f + n - 1) - 1.27, z1, BB_Z1)
                          for c in 'cg' for f, n in ((1, 7), (9, 8))]), 'black'),
        ('Resistors', res, 'blue'), ('Diode 1N5819', cz(12.1, -19.6, z1, z1 + 7, 2.7), 'black'),
        ('Capacitor 220 uF', cz(13.85, -30.1, z1, z1 + 11, 6.3), 'grey'),
        ('Q1 IRF9540N', uni(bx(9.8, 14.4, -47.4, -37.2, z1 + 5, z1 + 14), bx(13.1, 14.4, -47.4, -37.2, z1 + 14, z1 + 20),   # metal tab to the starboard edge
                            many([(11.7, 12.5, y - 0.4, y + 0.4, z1, z1 + 5) for y in (-38.6, -42.3, -46.0)])), 'black')], cart)
    part('Reed switch, on/off (taped to the starboard wall)', [('Glass', seg(S['REED'][0], S['REED'][1], 2.3), 'green')], cart)

    def headers(cols, first, count):
        plastic, pins = [], []
        for c in cols:
            x = COL[c]
            plastic.append((x - 1.2, x + 1.2, row(first) + 1.27, row(first + count - 1) - 1.27, BB_Z1, BB_Z1 + 2.5))
            for n in range(first, first + count):
                pins.append((x - 0.32, x + 0.32, row(n) - 0.32, row(n) + 0.32, BB_Z1 - 2.2, BB_Z1))
                pins.append((x - 0.32, x + 0.32, row(n) - 0.32, row(n) + 0.32, BB_Z1 + 4.1, BB_Z1 + 5.0))
        return many(plastic), many(pins)

    def pcb(x0, x1, y0, y1, pins):
        b = bx(x0, x1, y0, y1, BB_Z1 + 2.5, BB_Z1 + 4.1)
        sub(b, pins)
        return b

    top = BB_Z1 + 4.1

    # XIAO ESP32-S3 (no camera): USB-C at the nose end, U.FL socket on the board top
    pl, pn = headers('cg', 1, 7)
    usb = bx(-5.7, 3.2, -18.0, -25.0, top, top + 3.2)
    sub(usb, bx(-4.9, 2.4, -17.5, -20.5, top + 0.8, top + 2.4))
    part('XIAO ESP32-S3, ESP32 + Wi-Fi', [
        ('Header plastic', pl, 'black'), ('Pins', pn, 'gold'),
        ('Board', pcb(-10.17, 7.63, -18.6, -39.6, T.copy(pn)), 'xiao'),
        ('USB-C', usb, 'silver'),
        ('U.FL antenna socket', cz(4.8, -38.2, top, top + 1.2, 2.6), 'gold')], cart)

    pl, pn = headers('cg', 9, 8)
    silk = many([(x - 0.8, x + 0.8, row(n) - 0.35, row(n) + 0.35, top, top + 0.05)
                 for x in (COL['c'] + 2.4, COL['g'] - 2.4) for n in range(9, 17)])
    part('TB6612FNG, ballast motors', [
        ('Header plastic', pl, 'black'), ('Pins', pn, 'gold'),
        ('Board', pcb(-11.4, 8.9, -40.55, -60.85, T.copy(pn)), 'red'),
        ('Driver chip', bx(-4.8, 2.3, -46.5, -55, top, top + 1.5), 'black'),
        ('Labels', silk, 'white'),
        ('Capacitors', many([(0.2, 2.0, -57.6, -59.2, top, top + 1.2), (-4.7, -2.5, -42.4, -44.0, top, top + 1.2)]), 'wbrn')], cart)   # module turned 180 deg: capacitors swap ends

    z = S['DR_Z']
    part('DRV8871, propeller motor (taped on battery)', [
        ('Tape', bx(-10, 10, -80, -100, ON - 1, ON), 'white'),
        ('Board', bx(-12.2, 12.2, -78.8, -101.2, ON, z), 'blue'),
        ('Driver chip', bx(-3.0, 2.0, -87.5, -92.5, z, z + 1.5), 'black'),
        ('Solder pads', discs(S['DR'].values(), z, z + 0.3, 2.4), 'gold'),
        ('Capacitor', cz(-1.0, -83.0, z, z + 5.0, 5.0), 'grey')], cart)

    z = S['MP_Z']
    screw = cz(-4.0, -114.0, z + 2.4, z + 3.0, 2.8)
    sub(screw, bx(-5.7, -2.3, -113.7, -114.3, z + 2.5, z + 4))
    part('MP1584, 5 V regulator (taped on battery)', [
        ('Tape', bx(-10, 10, -109, -124, ON - 1, ON), 'white'),
        ('Board', bx(-11, 11, -108, -125, ON, z), 'blue'),
        ('Inductor', bx(-0.5, 5.5, -114, -121, z, z + 3.6), 'grey'),
        ('Trim pot', bx(-6.5, -1.5, -111.5, -116.5, z, z + 2.4), 'trim'), ('Trim screw', screw, 'gold'),
        ('Chip', bx(-6, -2, -118.5, -122, z, z + 1.4), 'black'),
        ('Pads', discs(S['MP'].values(), z, z + 0.3, 2.2), 'gold')], cart)

    x0, x1, y0, y1, z0, z1 = S['XT60']
    ym = (y0 + y1) / 2
    part('XT60 plug pair + fuse holder', [
        ('XT60 battery side', bx(x0, x1, y0, ym + 0.05, z0, z1), 'xt'),
        ('XT60 sub side', bx(x0 + 0.4, x1 - 0.4, ym - 0.05, y1, z0 + 0.3, z1 - 0.3), 'xt'),
        ('Fuse holder 8 A', seg(S['FUSE'][0], S['FUSE'][1], 5.0), 'black')], cart)

    # charger: the battery's balance plug stays plugged into it
    x0, x1, y0, y1, z0, z1 = S['JST']
    part('Balance plug pair (battery to charger)', [
        ('JST-XH plug', bx(x0, x1, y0, y1, z0, z1), 'white')] + [
        (n, poly_wire([(x, -70.0, 4.0), (x, -70.0, z0 + 3), (x0 - 1.5, y, z0 + 3), (x0, y, z0 + 3)], 0.9), c)
        for n, x, y, c in (('Red', -13.5, -72.0, 'wred'), ('White', -14.8, -74.2, 'wwht'), ('Black', -16.1, -76.4, 'wblk'))], cart)
    z0, z = S['CH_Z0'], S['CH_Z']
    part('IP2326 2S charger (on foam above the MP1584)', [
        ('Foam', bx(0, 5, -115, -120, 11.3, z0), 'white'),
        ('Board', bx(-9, 9, -90.0, -120.0, z0, z), 'green'), ('USB-C', bx(-4.5, 4.5, -113.5, -120.5, z, z + 3.2), 'silver'),
        ('Coil', bx(-4, 4, -100, -108, z, z + 3.2), 'grey'), ('Chip', bx(-2, 2, -108.5, -112.5, z, z + 0.9), 'black'),
        ('Pads', discs(S['CH'].values(), z, z + 0.2, 2.2), 'gold')], cart)
    part('Wireless receiver (in the bow cap)', [
        ('Coil', ann(0, 0, 1.35, 3.85, 20, 42), 'wbrn'), ('Receiver board', bx(*S['RX_BOARD']), 'green')], cart)

    # cables: paths come from route_cables.py; every wire of one net is merged into one body
    if wiring is None:
        return
    routes = json.load(open(DESIGN_DIR + r'\cable_routes.json'))
    nets = {}
    if MOTOR == 'motorobit':   # motor tabs moved aft with the can face (hull frame = generator - 30)
        for k in ('OUT1 to RS380', 'OUT2 to RS380'):
            r = [list(p) for p in routes[k]]
            r[-1][1] = CAN_Y0 - 30.0
            routes[k] = r
    for name, net, col, d, a, b in S['WIRES']:
        w = poly_wire(routes[name], d)
        if net in nets:
            uni(nets[net][0], w)
        else:
            nets[net] = [w, col]
    part('Cables', [(n, b, c) for n, (b, c) in nets.items()], wiring)


# ---------------------------------------------------------------- build
ARM_R = 3.7             # post axis to the middle of the pin's engagement in the slot (along Y)
SERVO_MAX = 20.0        # servo throw limit in firmware: +/-20 deg -> about +/-25 deg rudder


def rudder_angle(servo_deg):
    """Rudder angle (deg, about +z) for a servo angle: the crank pin (radius CRANK)
    moves sideways by CRANK*sin; the pin runs along Y, so the arm's slot centres on it
    ARM_R in front of the post: tan(rudder) = offset / ARM_R."""
    if STEER == 'gear':
        return -servo_deg       # 1:1 bevel pair
    p = CRANK * math.sin(math.radians(servo_deg))
    return -math.degrees(math.atan2(p, ARM_R))


def build(new_document=True, thumb=None, design=None, servo_deg=0.0):
    thumb = T_FULL if thumb is None else thumb
    rud = rudder_angle(servo_deg)

    def rs(b):          # parts turning with the servo output
        return rot(b, servo_deg, (0, 1, 0), (0, 0, SZ))

    def rr(b):          # parts turning with the rudder post
        return rot(b, rud, (0, 0, 1), (0, YR, 0))
    if new_document:
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    if design is None:
        design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    root = design.rootComponent
    _apps.clear()
    _ROOT[:] = [root]
    petg = appearance(design, 'Kingroon PETG green', (60, 170, 60))
    petg2 = appearance(design, 'PETG dark', (40, 60, 45))
    clear = appearance(design, 'Clear acrylic', (215, 235, 245), 0.25)
    metal = appearance(design, 'Steel', (170, 172, 176))
    black = appearance(design, 'Black rubber', (25, 25, 25))
    blue = appearance(design, 'Hardware blue', (40, 60, 140))
    mag = appearance(design, 'Magnet', (120, 120, 130))
    white = appearance(design, 'Syringe', (235, 240, 245), 0.6)

    def comp(name, bodies, ap, group=None):
        parent = group if group else root
        occ = parent.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        c = occ.component
        c.name = name
        bf = c.features.baseFeatures.add()
        bf.startEdit()
        for nm, b in bodies:
            c.bRepBodies.add(b, bf)
        bf.finishEdit()
        for i, (nm, b) in enumerate(bodies):
            body = c.bRepBodies.item(i)
            body.name = nm
            if ap:
                body.appearance = ap
        return occ

    def group(name):
        occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        occ.component.name = name
        return occ.component

    hull = group('1 Pressure hull')
    comp('Acrylic tube 46 ID x 50 OD x 410', [('Tube', ann(0, 0, 0, -TUBE_L, 2 * R_IN, 2 * R_OUT))], clear, hull)
    comp('Bow cap (PETG)', [('Bow cap', bow_cap())], petg, hull)
    comp('Bow window 50 x 3 cut plexi', [('Window', cy(0, 0, 4.05, 6.95, 50))], clear, hull)
    comp('Rear cap (PETG)', [('Rear cap', A(rear_cap()))], petg, hull)
    comp('O-rings 37 x 3.5 NBR', [
        ('Bow O-ring', T.createTorus(P(0, -5, 0), adsk.core.Vector3D.create(0, 1, 0), (2 * GLAND_ROOT_R + 3.5) / 20, 0.175)),
        ('Rear O-ring', A(T.createTorus(P(0, -376, 0), adsk.core.Vector3D.create(0, 1, 0), (2 * GLAND_ROOT_R + 3.5) / 20, 0.175)))], black, hull)

    cart = group('2 Cartridge (slides out the back)')
    comp('Sled front (PETG)', [('Sled front', sled_front())], petg2, cart)
    comp('Sled rear (PETG)', [('Sled rear', A(sled_rear()))], petg2, cart)
    routed = os.path.exists(DESIGN_DIR + r'\cable_routes.json')
    electronics(design, comp, cart, group('6 Wiring') if routed else None)
    comp('JSumo 2S 2200 mAh 35C', [('Battery', battery())], blue, cart)
    # Lead 6 (tray F, under the syringe barrels) and Lead 7 (pad G, stuck on the floor under the servo, 1 mm
    # below it) added 2026-12-22: the trim calc (sim/mass_balance.py) needs this much lead this far aft
    # for a level hull. Tray F lead stacks 2 mm over the floor top, 1 mm under the barrels.
    comp('Lead wheel weights ~220 g (trays A-F + pad G, trim to suit)',
         [('Lead %d' % (i + 1), b) for i, b in enumerate([tray(*t) for t in FRONT_TRAYS] + [A(tray(*REAR_TRAYS[0])),
                                                          A(tray(*REAR_TRAYS[1], ztop=-11.0)),
                                                          A(isect(bx(-14.4, 14.4, -288.0, -300.0, FLOOR_TOP, -8.8),
                                                                  cy(0, 0, -288.0, -300.0, 2 * 19.7)))])],
         appearance(design, 'Lead', (95, 98, 105)), cart)

    dock = group('7 Charging dock (take off before diving)')
    comp('Charging dock (PETG)', [('Dock', charging_dock())], petg, dock)
    comp('Wireless transmitter', [('Coil', ann(0, 0, 7.6, 10.1, 20, 42)), ('Board', bx(31, 35, -17, 4, -6.5, 6.5))],
         appearance(design, 'E wbrn', (140, 85, 35)), dock)

    bal = group('3 Ballast (5 ml syringes, M5 bolts)')
    for s, side in ((1, 'starboard'), (-1, 'port')):
        comp('Syringe barrel 5 ml ' + side, [('Barrel', A(barrel(s)))], white, bal)
        comp('Syringe plunger ' + side, [('Plunger', A(plunger(s, thumb)))], black, bal)
        ang = screw_angle(thumb)
        comp('N20 300 rpm ' + side + ' (2x M1.6 to bulkhead)', [('N20', n20(s, ang))], metal, bal)
        spin = lambda b: A(rot(b, ang, (0, 1, 0), (SX * s, 0, NZ)))
        comp('Drive coupler ' + side + ' (PETG)', [('Coupler', spin(drive_coupler(s)))], petg2, bal)
        comp('M5 x 54 bolt ' + side, [('Bolt', spin(bolt(s)))], metal, bal)
        comp('Nut carrier ' + side + ' (PETG)', [('Carrier', A(nut_carrier(s, thumb)))], petg, bal)
        comp('M5 nut ' + side, [('Nut', A(m5_nut(s, thumb)))], metal, bal)
        comp('Euroflex PU 4 x 6 hose ' + side, [('Hose', A(hose(s)))], appearance(design, 'PU hose', (120, 180, 230), 0.7), bal)

    drv = group('4 Propulsion + steering')
    comp('RS380 motor', [('RS380', A(rs380()))], metal, drv)
    comp('MG90S servo', [('MG90S', A(servo()))], blue, drv)
    comp('Motor clamps (PETG, 4x M2)', [('Clamp fwd', A(motor_clamp(-330, -338))), ('Clamp aft', A(motor_clamp(-354, -362)))], petg, drv)
    comp('Spoke hub (PETG)', [('Hub', A(rs(spoke_hub())))], petg, drv)
    comp('2 mm spoke, filed flats both ends', [('Spoke', A(rs(spoke())))], metal, drv)
    ipc = coupling(MZ, 16.5, PROP_MAG, (-379.2, -384), (-380.1, -384.1),
                   (-372, -379.2, 7), (-371.9, -380.4, 2.3) if MOTOR != 'motorobit' else (-371.9, -380.4, 2.5, 0.8), -384)
    if MOTOR == 'motorobit':    # shaft measured by the user 2026-12-21: 2.1 round, 1.6 across the flat. Drawn 2.5 / 2.05: small holes print about 0.35 under
        sub(ipc, cy(0, MZ, -371.9, -372.4, 3.4, 2.4), cy(0, MZ, -380.3, -381.2, 2.0, 0.2))    # funnel at the bed face; pointed end, so no support inside
    comp('Inner prop coupling (PETG)', [('Disc', A(ipc))], petg, drv)
    irc = coupling(SZ, 15.1, RUD_MAG, (-379.2, -384), (-380.1, -384.1), (-372, -379.2, 6.4), (-375.9, -380.3, 2.2, 0.85), -384)
    sub(irc, cy(0, SZ, -371.9, -376, 2.4))      # same height as the motor disc (user, 2026-12-21). Round here: the rod's flat is only 4.6 long
    comp('Inner rudder coupling (PETG)', [('Disc', A(rs(irc)))], petg, drv)
    comp('Outer prop coupling (PETG)', [('Disc', A(coupling(MZ, 16.5, PROP_MAG, (-386.5, -391.3), (-386.4, -390.4),
                                                             (-391.3, -394.5, 7), (-390.0, -394.6, 2.1, 0.85), -386.5)))], petg, drv)
    if STEER == 'gear':     # flat back for the gear
        oc = rudder_drive()
    else:
        oc = coupling(SZ, 15.1, RUD_MAG, (-386.5, -391.3), (-386.4, -390.2), (-391.3, -392.0, 6), (-389.9, -392.1, 2.0), -386.5)
        sub(oc, cy(0, SZ + CRANK, -388.0, -391.4, 2.0))     # crank pin, 2.3 mm grip, 1.5 mm floor
    # 1 mm relief on the aft face above the magnets: the rudder arm's corners swing
    # into it at full rudder
    if STEER != 'gear':
        sub(oc, isect(cy(0, SZ, -390.3, -392.1, 16), bx(-8, 8, -390.3, -392.1, SZ + 2.7, SZ + 8)))   # hub top flattened too
    comp('Outer rudder disc + gear (PETG)' if STEER == 'gear' else 'Outer rudder coupling + crank (PETG)', [('Disc', A(rs(oc)))], petg, drv)
    ms = mags(MZ, PROP_MAG, -380.9, -383.9) + [rs(m) for m in mags(SZ, RUD_MAG, -380.9, -383.9)] + \
        mags(MZ, PROP_MAG, -386.6, -389.6) + [rs(m) for m in mags(SZ, DRIVE_MAG if STEER == 'gear' else RUD_MAG, -386.6, -389.6)]
    comp('Magnets 5 x 3 N35 (x12)', [('Magnet %d' % (i + 1), A(m)) for i, m in enumerate(ms)], mag, drv)
    if STEER == 'gear':
        comp('Rudder disc axle 2 mm (spoke, %.1f mm)' % (AXLE_Y[0] - AXLE_Y[1]), [('Axle', A(rs(cy(0, SZ, *AXLE_Y, 2))))], metal, drv)
    else:
        comp('Crank pin 2 mm (spoke offcut)', [('Pin', A(rs(cy(0, SZ + CRANK, -388.0, -393.0, 2))))], metal, drv)
        comp('Rudder disc axle 2 mm (spoke offcut)', [('Axle', A(rs(cy(0, SZ, -389.9, -394.3, 2))))], metal, drv)
    comp('Propeller shaft: 2 mm spoke, filed flats', [('Shaft', A(prop_shaft()))], metal, drv)
    comp('Shaft bushings (PETG, x2)', [('Bushing fwd', A(ann(0, MZ, -395, -398, 2.15, 9.1))), ('Bushing aft', A(ann(0, MZ, -411, -414, 2.15, 9.1)))], petg2, drv)
    tr, tb = tail_parts()
    comp('Tail fairing + fin (PETG, 2 parts)', [('Tail ring', A(tr)), ('Tail body', A(tb))], petg, drv)
    comp('Prop duct + stators (PETG)', [('Duct', A(duct()))], petg, drv)
    comp('Propeller 34 mm (PETG)', [('Propeller', A(propeller()))], petg2, drv)
    comp('Rudder (PETG)', [('Rudder', A(rr(rudder())))], petg, drv)
    if STEER == 'gear':
        comp('Rudder bevel gear (PETG)', [('Gear', A(rr(rudder_gear())))], petg, drv)
    else:
        comp('Rudder arm (PETG)', [('Arm', A(rr(rudder_arm())))], petg, drv)
    comp('Fasteners', fasteners(), appearance(design, 'Screws', (90, 90, 95)), root)

    fl = group('5 Surface antenna float (cable shown shortened)')
    comp('Ping-pong balls 40 mm', [('Ball A', A(T.createSphere(P(21, -360, 140), 2.0))), ('Ball B', A(T.createSphere(P(-21, -360, 140), 2.0)))],
         appearance(design, 'Ping-pong', (245, 245, 240)), fl)
    fb = bx(-22, 22, -355, -365, 138, 142)
    for s in (1, -1):
        sub(fb, T.createSphere(P(21 * s, -360, 140), 2.0))
    uni(fb, bx(-3, 3, -357, -363, 142, 150))
    comp('Float bridge (PETG)', [('Bridge', A(fb))], petg, fl)
    comp('XIAO antenna + 1.13 coax', [('Antenna', A(bx(-2, 2, -358, -362, 150, 175))),
                                       ('Coax', A(uni(seg((-15.5, -386, -3), (-15.5, -407, -3), 1.4), seg((-15.5, -407, -3), (0, -360, 140), 1.4))))], black, fl)
    return design


def report(design):
    root = design.rootComponent
    lo, hi = 1e9, -1e9
    for o in root.allOccurrences:
        if 'float' in o.fullPathName.lower():
            continue
        for b in o.bRepBodies:
            lo = min(lo, b.boundingBox.minPoint.y)
            hi = max(hi, b.boundingBox.maxPoint.y)
    return round((hi - lo) * 10, 1)

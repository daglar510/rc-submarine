"""Hull pressure check (report chapter 6, December build).

Hand calculations + three MAPDL (Ansys Student 2026 R1) models, all linear-elastic, run at the
2 m reference pressure and scaled linearly to other depths:
  1. tube   - SHELL181 acrylic tube 50 x 46 x 410, external pressure + cap end load,
              static then eigenvalue buckling (ends held round by the caps).
  2. bowcap - PLANE183 axisymmetric bow cap (PETG) + epoxied 3 mm acrylic window, exact profile
              from build_cartridge_sub.bow_cap().
  3. rearcap - SOLID187 3-D rear cap (PETG) rebuilt in MAPDL from build_cartridge_sub.rear_cap()
              (MAPDL Student reads neither the Fusion SAT nor its IGES): plate, spigot, O-ring gland,
              the two magnet-disc wells (1.5 mm floor), hose ports, M3 insert holes, coax hole,
              locating bosses. Left out: barb tips, pins and 0.5 mm edge chamfers (inside, unloaded).

Usage: python pressure.py            (runs all three, then writes results.json)
       python pressure.py --post     (re-reads the MAPDL outputs only)
"""
import json, os, re, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(HERE, 'run')
EXE = r'E:\ansys\ANSYS Inc\ANSYS Student\v261\ansys\bin\winx64\ANSYS261.exe'
os.makedirs(RUN, exist_ok=True)

RHO, G = 998.0, 9.81
DEPTHS = (0.5, 2.0, 5.0)
P_REF = RHO * G * 2.0 / 1e6           # MPa at the 2 m reference depth
depth_of = lambda p_mpa: p_mpa * 1e6 / (RHO * G)

# materials (MPa) - typical published values; strengths are the conservative end of the range
ACR = dict(E=3000.0, nu=0.37, sigma_t=60.0, sigma_long=10.0)   # PMMA; 10 MPa = long-term craze limit used for design
PETG = dict(E=1900.0, nu=0.38, sigma_xy=40.0, sigma_z=20.0)    # printed PETG: along layers / across layers

# ---------------------------------------------------------------- hand calculations
RO, RI, L = 25.0, 23.0, 410.0
T = RO - RI; RM = (RO + RI) / 2; DM = 2 * RM


def hand():
    h = {}
    k = ACR['E'] / (1 - ACR['nu'] ** 2)
    # Lame thick cylinder, external pressure: hoop stress at the bore = -2 p ro^2/(ro^2-ri^2)
    h['tube_hoop_per_MPa'] = 2 * RO ** 2 / (RO ** 2 - RI ** 2)
    h['tube_axial_per_MPa'] = RO ** 2 / (RO ** 2 - RI ** 2)           # closed ends, cap load on the wall
    # long-tube elastic collapse (Bresse) and the critical length beyond which it applies
    h['pcr_long'] = 2 * k * (T / DM) ** 3
    h['L_crit'] = 1.11 * 2 * RO * np.sqrt(2 * RO / T)
    # Windenburg-Trilling (finite length, ends held round) - for comparison only (L > L_crit here)
    D = 2 * RO
    h['pcr_WT'] = 2.42 * ACR['E'] * (T / D) ** 2.5 / ((1 - ACR['nu'] ** 2) ** 0.75 * (L / D - 0.45 * (T / D) ** 0.5))
    # collapse with an initial out-of-roundness u0 (Timoshenko & Gere, eq. 7-?): first yield in the ring
    m = RM / T
    h['ovality'] = {}
    for u0_pct in (0.25, 0.5, 1.0):
        n = u0_pct / 100.0
        for sy, lab in ((ACR['sigma_t'], 'tensile'), (ACR['sigma_long'], 'long-term')):
            a, b, c = 1.0, -(sy / m + (1 + 6 * m * n) * h['pcr_long']), sy * h['pcr_long'] / m
            p = (-b - np.sqrt(b * b - 4 * a * c)) / 2
            h['ovality']['%g%%_%s' % (u0_pct, lab)] = p
    # window: 3 mm acrylic disc, free span radius a = 21.4 (coil pocket edge); edge simply supported
    # (upper bound) and clamped (lower bound)
    a, t = 21.4, 2.95
    nu = ACR['nu']; Dp = ACR['E'] * t ** 3 / (12 * (1 - nu ** 2))
    h['window_ss_sigma_per_MPa'] = 3 * (3 + nu) * a ** 2 / (8 * t ** 2)
    h['window_cl_sigma_per_MPa'] = 3 * a ** 2 / (4 * t ** 2)
    h['window_ss_w_per_MPa'] = (5 + nu) * a ** 4 / (64 * Dp * (1 + nu))
    h['window_cl_w_per_MPa'] = a ** 4 / (64 * Dp)
    # rear-cap well floor: 1.5 mm PETG, short span 18 mm (well width), long clamped strip
    t, b = 1.5, 18.0
    h['floor_strip_sigma_per_MPa'] = 0.5 * (b / t) ** 2
    h['floor_strip_w_per_MPa'] = b ** 4 / (384 * PETG['E'] * t ** 3 / (12 * (1 - PETG['nu'] ** 2)))
    # end loads
    h['cap_force_per_MPa'] = np.pi * RO ** 2                                # N per MPa on each cap (to the tube OD)
    h['syringe_force_per_MPa'] = np.pi / 4 * 12.0 ** 2                      # N per MPa on a 12 mm plunger
    return h


# ---------------------------------------------------------------- MAPDL inputs
HEAD = """/BATCH
/NERR,200,10000
/PREP7
"""


def export_nodes(name, items):
    """*VGET node arrays (node numbers are contiguous after a single mesh) and write a CSV."""
    L = ['*GET,nmax,NODE,0,NUM,MAX']
    items = [('q' + a, it, c) for a, it, c in items]     # 'ux' etc. would clash with MAPDL's UX() functions
    for i, (arr, it, comp) in enumerate(items):
        L += ['*DEL,%s' % arr, '*DIM,%s,ARRAY,nmax' % arr, '*VGET,%s(1),NODE,1,%s,%s' % (arr, it, comp)]
    L += ['*CFOPEN,%s,csv' % name, '*VWRITE,' + ','.join('%s(1)' % a for a, _, _ in items),
          '(%d(E14.6,","))' % len(items), '*CFCLOS']
    return '\n'.join(L)


def export_elems(name, nodes, mat=False):
    L = ['*GET,emax,ELEM,0,NUM,MAX']
    arrs = []
    for k in range(1, nodes + 1):
        L += ['*DEL,en%d' % k, '*DIM,en%d,ARRAY,emax' % k, '*VGET,en%d(1),ELEM,1,NODE,%d' % (k, k)]
        arrs.append('en%d(1)' % k)
    if mat:
        L += ['*DEL,emt', '*DIM,emt,ARRAY,emax', '*VGET,emt(1),ELEM,1,ATTR,MAT']
        arrs.append('emt(1)')
    L += ['*CFOPEN,%s,csv' % name, '*VWRITE,' + ','.join(arrs), '(%d(F9.0,","))' % len(arrs), '*CFCLOS']
    return '\n'.join(L)


def tube_inp():
    p = P_REF
    fz = p * np.pi * RO ** 2          # cap load carried by the wall (N)
    return HEAD + f"""
ET,1,SHELL181
KEYOPT,1,3,2
MP,EX,1,{ACR['E']}
MP,PRXY,1,{ACR['nu']}
SECTYPE,1,SHELL
SECDATA,{T},1,0,5
K,1,{RM},0,0
K,2,{RM},0,{L}
K,10,0,0,0
K,11,0,0,{L}
L,1,2
AROTAT,1,,,,,,10,11,360,4
ESIZE,2.0
MSHAPE,0,2D
MSHKEY,1
AMESH,ALL
*GET,nnode,NODE,0,COUNT
*VWRITE,nnode
('MESH',E14.6)
CSYS,1
NROTAT,ALL
/COM, ends held round by the caps (radial + tangential), axial fixed at z=0
NSEL,S,LOC,Z,0
D,ALL,UX,0,,,,UY,UZ
NSEL,S,LOC,Z,{L}
D,ALL,UX,0,,,,UY
*GET,nend,NODE,0,COUNT
F,ALL,FZ,{-fz}/nend
ALLSEL
SFA,ALL,1,PRES,{-p}
/COM, shell normals from AROTAT point inward: negative face-1 pressure pushes the wall in
FINISH
/SOLU
ANTYPE,STATIC
PSTRES,ON
SOLVE
FINISH
/POST1
SET,LAST
RSYS,1
NSORT,U,X
*GET,urmin,SORT,0,MIN
*GET,urmax,SORT,0,MAX
SHELL,TOP
NSORT,S,Y
*GET,sh1,SORT,0,MIN
*GET,sh1x,SORT,0,MAX
SHELL,BOT
NSORT,S,Y
*GET,sh2,SORT,0,MIN
*GET,sh2x,SORT,0,MAX
SHELL,MID
NSORT,S,Z
*GET,szmin,SORT,0,MIN
*VWRITE,urmin,urmax,sh1,sh1x,sh2,sh2x,szmin
('STATIC',7E14.6)
FINISH
/SOLU
ANTYPE,BUCKLE
BUCOPT,LANB,4
MXPAND,4
SOLVE
FINISH
/POST1
*DO,i,1,4
SET,1,i
*GET,lam,ACTIVE,0,SET,FREQ
*VWRITE,i,lam
('BUCKLE',F4.0,E16.8)
*ENDDO
SET,1,1
RSYS,1
{export_nodes('tube_mode', [('cx', 'LOC', 'X'), ('cy', 'LOC', 'Y'), ('cz', 'LOC', 'Z'), ('ux', 'U', 'X'), ('uy', 'U', 'Y'), ('uz', 'U', 'Z')])}
FINISH
/EXIT,NOSAVE
"""


def sf_groups(groups, p, cs=0):
    """Each group: list of (axis, lo, hi) node-location filters applied S then R...; SF on that set."""
    L = []
    for g in groups:
        for i, (ax, lo, hi) in enumerate(g):
            L.append('NSEL,%s,LOC,%s,%g,%g' % ('S' if i == 0 else 'R', ax, lo, hi))
        L.append('SF,ALL,PRES,%g' % p)
    return '\n'.join(L)


def bowcap_inp():
    p = P_REF
    pts = [(17, -10.5), (22.3, -10.5), (22.8, -10), (22.8, 0), (24, 0), (27.6, 3.6), (27.6, 7.0)]
    pts += [(27.0 + 0.6 * np.cos(np.radians(a)), 7.0 + 0.6 * np.sin(np.radians(a))) for a in (22.5, 45, 67.5, 90)]
    pts += [(25.175, 7.6), (25.175, 4.0), (21.4, 4.0), (21.4, 1.0), (17, 1.0)]
    k = '\n'.join('K,%d,%.4f,%.4f' % (i + 1, x, y) for i, (x, y) in enumerate(pts))
    a = 'A,' + ','.join(str(i + 1) for i in range(len(pts)))
    # line-based wetted groups (LSEL on line centroids), applied one group at a time
    lines = [('Y', 6.94, 6.96, 'X', 0, 25.0),          # window front face
             ('X', 24.99, 25.01, 'Y', 4.0, 7.0),        # window edge (gap to the seat)
             ('X', 25.17, 25.18, 'Y', 4.0, 7.6),        # seat wall
             ('Y', 3.99, 4.01, 'X', 25.01, 25.2),       # ledge beyond the window edge
             ('Y', 7.59, 7.61, 'X', 25.17, 27.1),       # bezel front face
             ('X', 27.0, 27.7, 'Y', 7.0, 7.7),          # edge round
             ('X', 27.59, 27.61, 'Y', 3.6, 7.0),        # outside diameter
             ('X', 24.5, 27.5, 'Y', 0.5, 3.5),          # 45 deg flare over the tube end
             ('X', 22.79, 22.81, 'Y', -2.69, -0.01),    # spigot up to the gland
             ('Y', -2.71, -2.69, 'X', 20.3, 22.8)]      # gland front wall
    L = []
    for ax1, l1, h1, ax2, l2, h2 in lines:
        L += ['LSEL,S,LOC,%s,%g,%g' % (ax1, l1, h1), 'LSEL,R,LOC,%s,%g,%g' % (ax2, l2, h2),
              '*GET,nl,LINE,0,COUNT', '*IF,nl,EQ,0,THEN', "/COM,NO LINE FOUND", '*ENDIF',
              '*VWRITE,nl', "('LINES',F4.0)", 'NSLL,S,1', 'SF,ALL,PRES,%g' % p]
    L += ['LSEL,S,LOC,X,20.29,20.31', 'NSLL,S,1', 'NSEL,R,LOC,Y,-5.05,-2.7', 'SF,ALL,PRES,%g' % p]  # gland root to the ring centre
    wet = '\n'.join(L)
    return HEAD + f"""
ET,1,PLANE183
KEYOPT,1,3,1
MP,EX,1,{PETG['E']}
MP,PRXY,1,{PETG['nu']}
MP,EX,2,{ACR['E']}
MP,PRXY,2,{ACR['nu']}
{k}
{a}
RECTNG,20.3,23,-7.4,-2.7
ASBA,1,2
/COM, window: 50 x 3 disc, its 0.05 glue line merged into it -> 2.95 thick, bonded on the ledge r 21.4..25
RECTNG,0,25,4.0,6.95
AGLUE,ALL
ASEL,S,LOC,Y,4.01,6.94
ASEL,R,LOC,X,0,24.9
AATT,2,,1
ASEL,INVE
AATT,1,,1
ALLSEL
ESIZE,0.25
MSHAPE,0,2D
AMESH,ALL
*GET,nnode,NODE,0,COUNT
*VWRITE,nnode
('MESH',E14.6)
NSEL,S,LOC,Y,0
NSEL,R,LOC,X,23,24
D,ALL,UY,0
NSEL,S,LOC,X,0
D,ALL,UX,0
ALLSEL
{wet}
ALLSEL
FINISH
/SOLU
ANTYPE,STATIC
SOLVE
FINISH
/POST1
SET,LAST
ESEL,S,MAT,,2
NSLE,S,CORNER
NSORT,S,EQV
*GET,win_seqv,SORT,0,MAX
NSORT,S,1
*GET,win_s1,SORT,0,MAX
NSORT,U,Y
*GET,win_uy,SORT,0,MIN
ESEL,S,MAT,,1
NSLE,S,CORNER
NSORT,S,EQV
*GET,cap_seqv,SORT,0,MAX
NSORT,S,1
*GET,cap_s1,SORT,0,MAX
NSORT,U,SUM
*GET,cap_usum,SORT,0,MAX
ALLSEL
NSEL,S,LOC,X,20.3
NSEL,R,LOC,Y,-7.4,-2.7
NSORT,U,X
*GET,gl_ux,SORT,0,MIN
*GET,gl_uxx,SORT,0,MAX
ALLSEL
*VWRITE,win_seqv,win_s1,win_uy,cap_seqv,cap_s1,cap_usum,gl_ux,gl_uxx
('BOWCAP',8E14.6)
{export_nodes('bowcap_nodes', [('cx', 'LOC', 'X'), ('cy', 'LOC', 'Y'), ('ux', 'U', 'X'), ('uy', 'U', 'Y'), ('se', 'S', 'EQV'), ('s1', 'S', '1')])}
{export_elems('bowcap_elems', 8, mat=True)}
FINISH
/EXIT,NOSAVE
"""


def rearcap_inp(esize=1.2, floor=0.45, face=0.8):
    """Aft-frame rear cap mapped to Z = y_aft + 386 (outer face Z=0, inner face Z=6), X = x, Y = z.
    Built from primitives so every boolean is unambiguous."""
    p = P_REF
    MZ, SZ = -7.0, 9.4
    adds = [(11, -13, 3.0, 6, 14.5), (-11, -13, 3.0, 6, 14.5), (12, 10, 3.5, 6, 14), (-12, 10, 3.5, 6, 14),
            (-15.5, -3, 3.8, 6, 12)]
    cuts = [(0, MZ, 9.0, 1.5, 6.0), (0, SZ, 8.3, 1.5, 6.0),                    # wells
            (12, 10, 1.1, -0.1, 12.0), (-12, 10, 1.1, -0.1, 12.0),            # water ports 2.2
            (12, 10, 0.85, 11.9, 14.1), (-12, 10, 0.85, 11.9, 14.1),          # 1.7 in the barb root
            (19, 8, 2.0, -0.1, 4.5), (-19, 8, 2.0, -0.1, 4.5),                # M3 insert holes (blind)
            (-15.5, -3, 1.8, -0.1, 12.1)]                                     # coax hole
    L = ['CYL4,0,0,27,,,,6', 'WPOFFS,0,0,6', 'CYL4,0,0,17.2,,22.8,,8.5', 'WPOFFS,0,0,-6']
    for x, y, r, z0, z1 in adds:
        L += ['WPOFFS,0,0,%g' % z0, 'CYL4,%g,%g,%g,,,,%g' % (x, y, r, z1 - z0), 'WPOFFS,0,0,%g' % -z0]
    L += ['VADD,ALL', 'CM,BODY,VOLU']
    for x, y, r, z0, z1 in cuts:
        L += ['WPOFFS,0,0,%g' % z0, 'CYL4,%g,%g,%g,,,,%g' % (x, y, r, z1 - z0), 'WPOFFS,0,0,%g' % -z0]
    L += ['BLOCK,-4.5,4.5,-2,3.5,1.5,6.0', 'WPOFFS,0,0,7.65', 'CYL4,0,0,20.3,,30,,4.7', 'WPOFFS,0,0,-7.65',
          'CMSEL,S,BODY', 'VSEL,INVE', 'CM,TOOLS,VOLU', 'ALLSEL', 'VSBV,BODY,TOOLS', 'ALLSEL']
    geo = '\n'.join(L)
    wet_cyl = sf_groups([[('Z', -0.01, 0.01)],                                   # outer face
                         [('X', 26.99, 27.01)],                                  # rim
                         [('Z', 5.99, 6.01), ('X', 25.0, 27.01)],                # inner face beyond the tube OD
                         [('X', 22.79, 22.81), ('Z', 6.0, 7.65)],                # spigot up to the gland
                         [('Z', 7.64, 7.66), ('X', 20.3, 22.8)],                 # gland wall
                         [('X', 20.29, 20.31), ('Z', 7.65, 10.0)]], p)           # gland root to the ring centre
    holes = []
    for s in (1, -1):
        holes += ['LOCAL,12,1,%g,8,0' % (19 * s), sf_groups([[('X', 1.99, 2.01), ('Z', 0, 4.5)]], p), 'CSYS,0',
                  sf_groups([[('Z', 4.49, 4.51), ('X', 19 * s - 2.01, 19 * s + 2.01), ('Y', 5.99, 10.01)]], p),
                  'LOCAL,13,1,%g,10,0' % (12 * s), sf_groups([[('X', 0.84, 1.11), ('Z', 0, 14)]], p), 'CSYS,0']
    holes = '\n'.join(holes)
    return HEAD + f"""
ET,1,SOLID187
MP,EX,1,{PETG['E']}
MP,PRXY,1,{PETG['nu']}
{geo}
*GET,nvol,VOLU,0,COUNT
*GET,vmax,VOLU,0,NUM,MAX
VSUM
*GET,vol,VOLU,vmax,VOLU
*VWRITE,vol,nvol
('GEOM',2E14.6)
SMRTSIZE,OFF
ESIZE,{esize}
ASEL,S,LOC,Z,0
AESIZE,ALL,{face}
ASEL,S,LOC,Z,1.5
AESIZE,ALL,{floor}
ALLSEL
MSHAPE,1,3D
MSHKEY,0
VMESH,ALL
*GET,nnode,NODE,0,COUNT
*GET,nel,ELEM,0,COUNT
*VWRITE,nnode,nel
('MESH',2E14.6)
/COM, support: the tube end (r 23..25) bears on the inner face Z=6
LOCAL,11,1,0,0,0
NSEL,S,LOC,Z,5.99,6.01
NSEL,R,LOC,X,23,25
D,ALL,UZ,0
CM,SUPP,NODE
CSYS,0
NSEL,R,LOC,X,-0.4,0.4
D,ALL,UX,0
CMSEL,S,SUPP
NSEL,R,LOC,Y,-0.4,0.4
D,ALL,UY,0
CSYS,11
{wet_cyl}
{holes}
ALLSEL
FINISH
/SOLU
ANTYPE,STATIC
SOLVE
FINISH
/POST1
SET,LAST
NSORT,S,EQV
*GET,seqv,SORT,0,MAX
*GET,nseqv,SORT,0,IMAX
NSORT,S,1
*GET,s1,SORT,0,MAX
*GET,ns1,SORT,0,IMAX
NSORT,U,SUM
*GET,usum,SORT,0,MAX
*GET,nus,SORT,0,IMAX
*VWRITE,seqv,NX(nseqv),NY(nseqv),NZ(nseqv),s1,NX(ns1),NY(ns1),NZ(ns1)
('MAXS',8E14.6)
*VWRITE,usum,NX(nus),NY(nus),NZ(nus)
('MAXU',4E14.6)
NSEL,S,LOC,Z,1.49,1.51
NSEL,R,LOC,X,-0.7,0.7
NSEL,R,LOC,Y,{MZ - 0.7},{MZ + 0.7}
NSORT,U,Z
*GET,uf1,SORT,0,MAX
NSEL,S,LOC,Z,1.49,1.51
NSEL,R,LOC,X,-0.7,0.7
NSEL,R,LOC,Y,{SZ - 0.7},{SZ + 0.7}
NSORT,U,Z
*GET,uf2,SORT,0,MAX
CSYS,11
RSYS,11
NSEL,S,LOC,X,20.29,20.31
NSEL,R,LOC,Z,7.65,12.35
NSORT,U,X
*GET,gx0,SORT,0,MIN
*GET,gx1,SORT,0,MAX
RSYS,0
CSYS,0
NSEL,S,LOC,Z,0,1.5
NSEL,R,LOC,X,-9,9
NSEL,R,LOC,Y,-16,17.7
NSORT,S,EQV
*GET,fseqv,SORT,0,MAX
NSORT,S,1
*GET,fs1,SORT,0,MAX
ALLSEL
*VWRITE,uf1,uf2,gx0,gx1,fseqv,fs1
('FLOOR',6E14.6)
{export_nodes('rearcap_nodes', [('cx', 'LOC', 'X'), ('cy', 'LOC', 'Y'), ('cz', 'LOC', 'Z'), ('ux', 'U', 'X'), ('uy', 'U', 'Y'), ('uz', 'U', 'Z'), ('se', 'S', 'EQV'), ('s1', 'S', '1')])}
{export_elems('rearcap_elems', 4)}
FINISH
/EXIT,NOSAVE
"""


def run(job, text):
    path = os.path.join(RUN, job + '.inp')
    open(path, 'w').write(text)
    for f in os.listdir(RUN):
        if f.startswith(job + '.') and f.split('.')[-1] in ('lock', 'err', 'out'):
            try:
                os.remove(os.path.join(RUN, f))
            except OSError:
                pass
    r = subprocess.run([EXE, '-b', '-np', '4', '-i', job + '.inp', '-o', job + '.out', '-j', job, '-dir', RUN],
                       cwd=RUN, capture_output=True, text=True)
    out = open(os.path.join(RUN, job + '.out'), errors='replace').read()
    errs = re.findall(r'\*\*\* ERROR \*\*\*.*?\n(.*?)\n', out)
    print('%s: exit %d, %d errors' % (job, r.returncode, len(errs)))
    for e in errs[:8]:
        print('   ', e.strip())
    return out


def rows(out, tag):
    return [[float(v) for v in re.findall(r'-?\d\.\d+E[+-]\d+|-?\d+\.\d*', ln[len(tag):])]
            for ln in out.splitlines() if ln.startswith(tag)]


if __name__ == '__main__':
    post = '--post' in sys.argv
    only = [a for a in sys.argv[1:] if not a.startswith('--')]
    jobs = dict(tube=tube_inp, bowcap=bowcap_inp,
                rearcap_a=lambda: rearcap_inp(esize=2.0, floor=0.7, face=1.4),     # mesh study: coarse
                rearcap=lambda: rearcap_inp(esize=1.6, floor=0.5, face=1.0))       # finest under the 128k-node limit
    outs = {}
    for job, f in jobs.items():
        if only and job not in only:
            continue
        outs[job] = open(os.path.join(RUN, job + '.out'), errors='replace').read() if post else run(job, f())
    h = hand()
    print('p_ref (2 m) = %.5f MPa' % P_REF)
    print(json.dumps({k: (v if not isinstance(v, float) else round(v, 5)) for k, v in h.items()}, indent=1, default=float))
    for job, out in outs.items():
        for tag in ('STATIC', 'BUCKLE', 'BOWCAP', 'GEOM', 'MESH', 'MAXS', 'MAXU', 'FLOOR'):
            for r in rows(out, tag):
                print(job, tag, r)

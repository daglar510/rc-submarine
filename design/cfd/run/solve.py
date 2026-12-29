"""Fluent solve of the half model. usage: python solve.py <coarse|medium|fine> <sst|laminar> [iters] [U m/s]"""
import sys, json, time, re, os
import ansys.fluent.core as pf
LEVEL, MODEL = sys.argv[1], sys.argv[2]
ITERS = int(sys.argv[3]) if len(sys.argv) > 3 else 800
U = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
D = __import__("os").path.dirname(__import__("os").path.abspath(__file__)).replace("\\", "/")
TAG = f"{LEVEL}_{MODEL}" + ("" if U == 0.5 else f"_U{U:g}")
RHO, MU = 998.2, 1.003e-3
A_FULL, L = 0.0019635, 0.4656
t0 = time.time()
s = pf.launch_fluent(mode="solver", precision="double", processor_count=4, dimension=3, ui_mode="no_gui",
                     product_version="26.1.0", cwd=D)
s.transcript.start(D + f"/tr_{TAG}.txt")
st = s.settings
st.file.read_mesh(file_name=D + f"/hull_{LEVEL}.msh.h5")
import numpy as np
fd = s.fields.field_data

def verts(name):
    r = fd.get_field_data(pf.SurfaceFieldDataRequest(surfaces=[name], data_types=[pf.SurfaceDataType.Vertices]))
    v = r[name].vertices if hasattr(r[name], 'vertices') else r[name]['vertices']
    return np.asarray(v, float).reshape(-1, 3)

BC = st.setup.boundary_conditions
w0 = list(BC.wall.get_state().keys())
if len(w0) == 1:                                   # mesher gives one boundary zone: split and sort it
    v = verts(w0[0])
    if np.abs(v).max() > 10:                       # coordinates still in mm
        s.tui.mesh.scale("0.001", "0.001", "0.001")
        print('scaled mm -> m', flush=True)
    s.tui.mesh.modify_zones.sep_face_zone_angle(w0[0], "40", "yes")
    groups = {'inlet': [], 'outlet': [], 'far': [], 'symmetry': [], 'hull': []}
    for z in BC.wall.get_state().keys():
        v = verts(z); lo, hi = v.min(0), v.max(0); e = 1e-6
        if abs(lo[1] - 0.7) < e and abs(hi[1] - 0.7) < e: c = 'inlet'
        elif abs(lo[1] + 1.86) < e and abs(hi[1] + 1.86) < e: c = 'outlet'
        elif abs(lo[0] - 0.3) < e and abs(hi[0] - 0.3) < e: c = 'far'
        elif abs(abs(lo[2]) - 0.3) < e and abs(hi[2] - lo[2]) < e: c = 'far'
        elif abs(hi[0]) < 1e-4 and abs(lo[0]) < 1e-4 and hi[1] - lo[1] > 2.0: c = 'symmetry'
        else: c = 'hull'
        groups[c].append(z)
        print('zone', z, c, np.round(lo, 4), np.round(hi, 4), len(v), flush=True)
    print('groups', {k: len(g) for k, g in groups.items()}, flush=True)
    assert [len(groups[k]) for k in ('inlet', 'outlet', 'far', 'symmetry')] == [1, 1, 3, 1], groups
    for c, zs in groups.items():
        if len(zs) > 1:
            s.tui.mesh.modify_zones.merge_zones(*zs, "()")
        s.tui.mesh.modify_zones.zone_name(zs[0], c)
    for c, t in (('inlet', 'velocity-inlet'), ('outlet', 'pressure-outlet'), ('far', 'symmetry'), ('symmetry', 'symmetry')):
        s.tui.define.boundary_conditions.zone_type(c, t)
    st.file.write_case(file_name=D + f"/setup_{LEVEL}.cas.h5")
s.tui.mesh.check()
walls = list(BC.wall.get_state().keys())
inl = list(BC.velocity_inlet.get_state().keys())
outl = list(BC.pressure_outlet.get_state().keys())
print('bc', {k: list(BC.__getattribute__(k).get_state().keys()) for k in ('wall', 'velocity_inlet', 'pressure_outlet', 'symmetry')}, flush=True)
st.setup.materials.database.copy_by_name(type="fluid", name="water-liquid")
for z in st.setup.cell_zone_conditions.fluid.get_state().keys():
    st.setup.cell_zone_conditions.fluid[z].general.material = "water-liquid"
w = st.setup.materials.fluid["water-liquid"]
w.density.value = RHO
w.viscosity.value = MU

if MODEL == 'sst':
    st.setup.models.viscous.model = "k-omega"
    st.setup.models.viscous.k_omega_model = "sst"
else:
    st.setup.models.viscous.model = "laminar"

for z in inl:
    v = st.setup.boundary_conditions.velocity_inlet[z]
    v.momentum.velocity_magnitude.value = U
    if MODEL == 'sst':
        v.turbulence.turbulence_specification = "Intensity and Viscosity Ratio"
        v.turbulence.turbulent_intensity = 0.01
        v.turbulence.turbulent_viscosity_ratio = 1
for z in outl:
    o = st.setup.boundary_conditions.pressure_outlet[z]
    o.momentum.gauge_pressure.value = 0
    if MODEL == 'sst':
        o.turbulence.turbulence_specification = "Intensity and Viscosity Ratio"
        o.turbulence.backflow_turbulent_intensity = 0.01
        o.turbulence.backflow_turbulent_viscosity_ratio = 1

rv = st.setup.reference_values
rv.area = A_FULL / 2
rv.density = RHO
rv.velocity = U
rv.length = L
rv.viscosity = MU

rd = st.solution.report_definitions
rd.drag["drag_force"] = {}
rd.drag["drag_force"] = {"zones": walls, "force_vector": [0, -1, 0], "report_output_type": "Drag Force"}
rd.drag["cd"] = {}
rd.drag["cd"] = {"zones": walls, "force_vector": [0, -1, 0], "report_output_type": "Drag Coefficient"}
st.solution.monitor.report_files["drag-rfile"] = {}
st.solution.monitor.report_files["drag-rfile"] = {"report_defs": ["drag_force", "cd"], "file_name": D + f"/drag_{TAG}.out"}
res = st.solution.monitor.residual
for k in res.equations.get_state().keys():
    res.equations[k].absolute_criteria = 1e-6

meth = st.solution.methods
meth.p_v_coupling.flow_scheme = "Coupled"
ds = meth.spatial_discretization.discretization_scheme
eqs = [k for k in ds.get_state().keys() if k != 'pressure']
print('schemes', ds.get_state(), flush=True)
for k in eqs:
    ds[k] = "first-order-upwind"
init = st.solution.initialization
try:
    init.compute_defaults(from_zone_type="velocity-inlet", from_zone_name=inl[0])
except Exception as e:
    print('compute_defaults via tui', e, flush=True)
    s.tui.solve.initialize.compute_defaults.velocity_inlet(inl[0])
init.standard_initialize()
N1 = min(150, ITERS // 3)
st.solution.run_calculation.iterate(iter_count=N1)
for k in eqs:
    ds[k] = "second-order-upwind"
st.solution.run_calculation.iterate(iter_count=ITERS - N1)
print('iterated', round(time.time() - t0), flush=True)

s.tui.report.forces.wall_forces("yes", "0", "-1", "0", "no")
s.tui.report.surface_integrals.area_weighted_avg(*walls, "()", "y-plus", "no") if MODEL == 'sst' else None
s.tui.report.surface_integrals.facet_max(*walls, "()", "y-plus", "no") if MODEL == 'sst' else None
st.file.write_case_data(file_name=D + f"/case_{TAG}.cas.h5")
# exports for figures
syms = list(st.setup.boundary_conditions.symmetry.get_state().keys())
sym = [z for z in syms if z.lower().startswith('symmetry')]
print('symmetry zones', syms, 'midplane', sym, flush=True)
s.tui.file.export.ascii(D + f"/sym_{TAG}.csv", *sym, "()", "yes", "velocity-magnitude", "pressure", "y-velocity", "z-velocity", "()", "no")
s.tui.file.export.ascii(D + f"/hull_{TAG}.csv", *walls, "()", "yes", "pressure", "wall-shear", "()", "no")
s.transcript.stop()
s.exit()
print('done', round(time.time() - t0), flush=True)

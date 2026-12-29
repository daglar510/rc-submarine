"""Fluent Watertight meshing of the half fluid domain. usage: python mesh.py <coarse|medium|fine>"""
import sys, json, time
import ansys.fluent.core as pf
LEVEL = sys.argv[1]
G = {  # hull face size, min size, far max size, wake box size, prism layers
    'coarse': dict(h=2.6, mn=0.52, mx=60, boi=8.0, nl=10),
    'medium': dict(h=2.0, mn=0.4, mx=45, boi=6.0, nl=12),
    'fine':   dict(h=1.75, mn=0.35, mx=40, boi=5.3, nl=13),
}[LEVEL]
FIRST = 0.04  # mm, y+ ~ 1 for SST at 0.5 m/s
D = __import__("os").path.dirname(__import__("os").path.abspath(__file__)).replace("\\", "/") + "/.."
t0 = time.time()
m = pf.launch_fluent(mode="meshing", precision="double", processor_count=4, ui_mode="no_gui",
                     product_version="26.1.0", cwd=D + "/run")
w = m.workflow
mu = m.meshing_utilities
w.InitializeWorkflow(WorkflowType="Watertight Geometry")
T = w.TaskObject
T["Import Geometry"].Arguments.set_state({"FileName": D + "/fluid-half.step", "LengthUnit": "mm",
                                          "CadImportOptions": {"OneZonePer": "face"}})
T["Import Geometry"].Execute()

# classify the 56 CAD faces by their bounding boxes
ids = list(range(2, 58))
names = mu.convert_zone_ids_to_name_strings(zone_id_list=ids)
cls = {}
for i, n in zip(ids, names):
    bb = mu.get_bounding_box_of_zone_list(zone_id_list=[i])
    (x0, y0, z0), (x1, y1, z1) = bb[0], bb[1]
    if abs(y0 - 700) < 1e-3 and abs(y1 - 700) < 1e-3: c = 'inlet'
    elif abs(y0 + 1860) < 1e-3 and abs(y1 + 1860) < 1e-3: c = 'outlet'
    elif abs(x0 - 300) < 1e-3 and abs(x1 - 300) < 1e-3: c = 'far'
    elif abs(abs(z0) - 300) < 1e-3 and abs(z1 - z0) < 1e-3: c = 'far'
    elif abs(x1) < 1e-3 and (y1 - y0) > 2000: c = 'symmetry'
    else: c = 'hull'
    cls[n] = c
print('classes', {c: sum(1 for v in cls.values() if v == c) for c in set(cls.values())}, flush=True)
assert sum(1 for v in cls.values() if v == 'inlet') == 1 and sum(1 for v in cls.values() if v == 'outlet') == 1
assert sum(1 for v in cls.values() if v == 'far') == 3 and sum(1 for v in cls.values() if v == 'symmetry') == 1
old = mu.get_labels_on_face_zones(face_zone_name_list=list(cls))
print('old labels', sorted(set(old)), flush=True)
for n, c in cls.items():
    for ol in set(old):
        mu.remove_labels_on_face_zones(face_zone_name_list=[n], label_name_list=[ol])
    mu.add_labels_on_face_zones(face_zone_name_list=[n], label_name_list=[c])
print('new labels', sorted(set(mu.get_labels_on_face_zones(face_zone_name_list=list(cls)))), flush=True)
json.dump(cls, open(D + f"/run/zones_{LEVEL}.json", "w"), indent=1)

hull_labels = [n for n, c in cls.items() if c == 'hull']
T["Add Local Sizing"].Arguments.set_state({"AddChild": "yes", "BOIControlName": "hull_size", "BOIExecution": "Face Size",
                                           "BOISize": G['h'], "BOIGrowthRate": 1.15, "BOIFaceLabelList": ["hull"]})
T["Add Local Sizing"].AddChildAndUpdate()
T["Generate the Surface Mesh"].Arguments.set_state({"CFDSurfaceMeshControls": {
    "MinSize": G['mn'], "MaxSize": G['mx'], "GrowthRate": 1.15, "CurvatureNormalAngle": 12, "SizeFunctions": "Curvature & Proximity"}})
T["Generate the Surface Mesh"].Execute()
print('surface done', round(time.time() - t0), flush=True)

T["Describe Geometry"].Arguments.set_state({"SetupType": "The geometry consists of only fluid regions with no voids",
                                            "WallToInternal": "No", "InvokeShareTopology": "No", "Multizone": "No"})
T["Describe Geometry"].Execute()
TYPES = {'inlet': 'velocity-inlet', 'outlet': 'pressure-outlet', 'far': 'symmetry', 'symmetry': 'symmetry', 'hull': 'wall'}
T["Update Boundaries"].Arguments.set_state({"SelectionType": "label", "BoundaryZoneList": list(TYPES),
                                            "BoundaryZoneTypeList": list(TYPES.values())})
T["Update Boundaries"].Execute()
print('UB state', T["Update Boundaries"].Arguments.get_state(), flush=True)
m.tui.boundary.manage.list()
if '--test' in sys.argv:
    m.exit(); sys.exit(0)
try:
    T["Update Boundaries"].InsertNextTask(CommandName="CreateLocalRefinementRegions")
    T["Create Local Refinement Regions"].Arguments.set_state({
        "RefinementRegionsName": "wake", "CreationMethod": "Box", "BOIMaxSize": G['boi'], "SelectionType": "label",
        "LabelSelectionList": ["hull"],
        "BoundingBoxObject": {"SizeRelativeLength": "Ratio relative to geometry size",
                              "XminRatio": 0.0, "XmaxRatio": 0.6, "YminRatio": 1.2, "YmaxRatio": 0.15,
                              "ZminRatio": 0.6, "ZmaxRatio": 0.6}})
    T["Create Local Refinement Regions"].AddChildAndUpdate()
    print('refinement box added', flush=True)
except Exception as e:
    print('refinement box FAILED', e, flush=True)
print('tasks', list(T.get_object_names()), flush=True)
for nm in ("Create Regions", "Update Regions"):
    try:
        if nm in T.get_object_names() and T[nm].State() != "Up-to-date":
            T[nm].Execute()
    except Exception as e:
        print(nm, 'skipped:', e, flush=True)
T["Add Boundary Layers"].Arguments.set_state({"BLControlName": "hull_prisms", "OffsetMethodType": "uniform",
                                             "FirstHeight": FIRST, "Rate": 1.2, "NumberOfLayers": G['nl']})
T["Add Boundary Layers"].AddChildAndUpdate()
T["Generate the Volume Mesh"].Arguments.set_state({"VolumeFill": "poly-hexcore",
                                                  "VolumeFillControls": {"HexMaxCellLength": G['mx'], "GrowthRate": 1.15}})
T["Generate the Volume Mesh"].Execute()
print('volume done', round(time.time() - t0), flush=True)
m.tui.mesh.check_mesh()
m.meshing.File.WriteMesh(FileName=D + f"/run/hull_{LEVEL}.msh.h5")
print('written', round(time.time() - t0), flush=True)
m.exit()

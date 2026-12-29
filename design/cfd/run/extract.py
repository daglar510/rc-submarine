"""Pull mid-plane and hull-surface fields out of a solved case into an .npz. usage: python extract.py <TAG>"""
import sys, numpy as np
import ansys.fluent.core as pf
TAG = sys.argv[1]
D = __import__("os").path.dirname(__import__("os").path.abspath(__file__)).replace("\\", "/")
s = pf.launch_fluent(mode="solver", precision="double", processor_count=4, dimension=3, ui_mode="no_gui",
                     product_version="26.1.0", cwd=D)
s.settings.file.read_case_data(file_name=D + f"/case_{TAG}.cas.h5")
fd = s.fields.field_data
out = {}
fields = ['velocity-magnitude', 'pressure', 'y-velocity', 'z-velocity', 'y-plus', 'wall-shear', 'pressure-coefficient']
for surf in ('symmetry', 'hull'):
    r = fd.get_field_data(pf.SurfaceFieldDataRequest(surfaces=[surf], data_types=[pf.SurfaceDataType.Vertices, pf.SurfaceDataType.FacesConnectivity], flatten_connectivity=True))[surf]
    out[surf + '_v'] = np.asarray(r.vertices, float).reshape(-1, 3)
    out[surf + '_f'] = np.asarray(r.connectivity, dtype=np.int64)
    for f in fields:
        if surf == 'symmetry' and f in ('y-plus', 'wall-shear'):
            continue
        try:
            v = fd.get_field_data(pf.ScalarFieldDataRequest(surfaces=[surf], field_name=f, node_value=True))[surf]
            out[surf + '_' + f] = np.asarray(v, float)
        except Exception as e:
            print('skip', surf, f, e, flush=True)
np.savez_compressed(D + f"/fields_{TAG}.npz", **out)
print({k: v.shape for k, v in out.items()}, flush=True)
s.exit()

"""Bayonet (quarter-twist) lock for the corner drain funnel.

Assembled frame used for the cutter: hole axis = origin, z = 0 at plate bottom,
z = 3.175 is the ledge top the funnel flange rests on. u = height above ledge.
Lock = turn CLOCKWISE seen from above (toward decreasing angle).
"""
import sys, numpy as np, trimesh, manifold3d as mf
sys.path.insert(0, '.')
from load import load

SRC = sys.argv[1]          # extracted 3mf dir (3D/Objects/object_N.model)
OUTDIR = sys.argv[2]
FUNNEL_STL = sys.argv[3]   # funnel with 1.6 mm grate (local print frame)

LEDGE = 3.175
# ---- lug / groove geometry (mm, degrees) ----
R_FLANGE = 38.1            # funnel flange OD radius
R_LUG = 39.9               # lug tip radius (1.8 mm proud of the flange)
R_GROOVE = 40.2            # groove / slot outer radius (0.3 radial clearance)
R_IN = 38.2                # cutter inner radius (inside the 38.53 counterbore void)
LUG_BOT = 0.4              # lug underside height above ledge
LUG_EDGE = 1.0             # lug outer-face top; top face then rises 45 deg inward
LUG_DEG = 14.0             # lug angular width
SLOT_HALF = 8.0            # slot = lug + 1 deg clearance each side
TWIST = 25.0               # rotation to lock
C_OPEN, C_LOCK = 0.50, 0.15  # vertical clearance lug-top/ceiling: entry -> locked (ramp)
RAMP_END = 20.0            # deg past slot centre where ramp reaches C_LOCK
SLOTS = [72.5, 192.5, 312.5]  # slot centres; keeps cuts clear of the split seam (~90/270)

def ceiling(r, c):          # groove ceiling height (u) at radius r: lug top line + clearance
    return LUG_EDGE + (R_LUG - r) + c

def revolve(poly_rz, deg, start):
    cs = mf.CrossSection([np.array(poly_rz, float)])
    seg = max(3, int(np.ceil(deg / 0.5)))
    return mf.Manifold.revolve(cs, seg, deg).rotate((0, 0, start))

def cutter():
    parts = []
    for th in SLOTS:
        # vertical entry slot, ledge level up through the top of the plate
        parts.append(revolve([(R_IN, LEDGE), (R_GROOVE, LEDGE), (R_GROOVE, LEDGE + 40), (R_IN, LEDGE + 40)],
                             2 * SLOT_HALF, th - SLOT_HALF))
        # groove, clockwise from the slot, built in 1-deg slices so the ceiling ramps down
        a_end = th - (TWIST + LUG_DEG / 2 + 1.0)
        a = th + SLOT_HALF
        step = 1.0
        while a > a_end + 1e-9:
            a0 = max(a - step, a_end)
            mid = th - (a + a0) / 2          # degrees past slot centre (clockwise)
            t = np.clip((mid - SLOT_HALF) / (RAMP_END - SLOT_HALF), 0, 1)
            c = C_OPEN + (C_LOCK - C_OPEN) * t
            prof = [(R_IN, LEDGE), (R_GROOVE, LEDGE), (R_GROOVE, LEDGE + ceiling(R_GROOVE, c)),
                    (R_IN, LEDGE + ceiling(R_IN, c))]
            parts.append(revolve(prof, (a - a0) + 0.05, a0))   # tiny overlap between slices
            a = a0
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)

def lugs_use_frame():
    """Lugs in the assembled/use frame, at angle 0 (+120, +240)."""
    prof = [(37.6, LEDGE + LUG_BOT), (R_LUG, LEDGE + LUG_BOT), (R_LUG, LEDGE + LUG_EDGE),
            (R_FLANGE, LEDGE + LUG_EDGE + (R_LUG - R_FLANGE)), (37.6, LEDGE + LUG_EDGE + (R_LUG - R_FLANGE))]
    return mf.Manifold.batch_boolean([revolve(prof, LUG_DEG, k * 120 - LUG_DEG / 2) for k in range(3)], mf.OpType.Add)

def to_mf(t):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))

def to_tm(M):
    g = M.to_mesh()
    t = trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=False)
    t.merge_vertices()
    return t

# plate halves: local = assembled + offset
HALVES = {1: (42.86, 4.762, -27.78125), 2: (-38.50, 4.763, -22.7684326)}
C = cutter()
res = {}
for k, off in HALVES.items():
    P = to_mf(load(f'{SRC}/3D/Objects/object_{k}.model'))
    newP = P - C.translate(off)
    t = to_tm(newP)
    print(f'half {k}: removed {P.volume() - newP.volume():.1f} mm3, watertight {t.is_watertight}, bodies {len(t.split(only_watertight=False))}')
    t.export(f'{OUTDIR}/half{k}.stl'); res[k] = t

# funnel (print frame: flange/grate on the bed at z=-42.8625, use frame flipped)
F = to_mf(trimesh.load(FUNNEL_STL))
# use-frame z (above plate bottom) -> print z:  u = zuse-LEDGE ; zprint = -39.6875 - u ; flip y too
L = lugs_use_frame()
g = L.to_mesh(); V = np.asarray(g.vert_properties)[:, :3].copy()
V[:, 2] = -39.6875 - (V[:, 2] - LEDGE); V[:, 1] = -V[:, 1]
Lp = mf.Manifold(mf.Mesh(vert_properties=V.astype(np.float32), tri_verts=np.asarray(g.tri_verts).copy()))
Fn = F + Lp
tf = to_tm(Fn)
print(f'funnel: added {Fn.volume() - F.volume():.1f} mm3, watertight {tf.is_watertight}, bodies {len(tf.split(only_watertight=False))}, bounds {tf.bounds.round(2).tolist()}')
tf.export(f'{OUTDIR}/funnel_bayonet.stl')

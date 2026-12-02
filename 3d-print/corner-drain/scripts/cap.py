"""Square cap for the 2.22" tube socket on plate half 1.

Socket (measured): opening 46.83 x 46.83 mm, outer 56.36 x 56.36 mm, straight walls.
Cap prints lid-down (no supports): z=0 is the lid's top face in use.
"""
import sys, numpy as np, trimesh, manifold3d as mf

OPEN = 46.83          # socket opening
OUTER = 56.36         # socket outer
LID = OUTER + 0.04    # flush with the socket's outside
LID_T = 3.0           # lid thickness
CHAMF = 0.8           # chamfer on the lid's top edge (first layers on bed)
CLR = 0.25            # plug clearance per side
PLUG = OPEN - 2 * CLR # 46.33
DEPTH = 10.0          # plug depth into the socket
WALL = 2.4            # plug wall (4 lines @ 0.6)
RIB_R, RIB_PROUD = 0.6, 0.35   # crush ribs: 0.1 mm interference per side
TIP = 1.0             # lead-in chamfer at the plug tip
PRY_W, PRY_D = 12.0, 1.2       # pry notch under one lid edge for removal

def box(x, y, z, cx=0, cy=0, z0=0):
    return mf.Manifold.cube((x, y, z), True).translate((cx, cy, z0 + z / 2))

def frustum(b0, b1, h, z0):   # square frustum from side b0 (bottom) to b1 (top)
    cs = mf.CrossSection.square((b0, b0), True)
    return mf.Manifold.extrude(cs, h, scale_top=(b1 / b0, b1 / b0)).translate((0, 0, z0))

# lid with chamfered top edge (top face is on the bed at z=0)
lid = frustum(LID - 2 * CHAMF, LID, CHAMF, 0) + box(LID, LID, LID_T - CHAMF, z0=CHAMF)
# hollow plug with lead-in chamfer at the tip
z1 = LID_T
plug = box(PLUG, PLUG, DEPTH - TIP, z0=z1) + frustum(PLUG, PLUG - 2 * TIP, TIP, z1 + DEPTH - TIP)
inner = PLUG - 2 * WALL
plug = plug - box(inner, inner, DEPTH + 1, z0=z1 + 0.01)   # open-ended inside, lid closes it
# crush ribs: 2 per side, vertical, ending before the tip chamfer
ribs = []
for s in (-1, 1):
    for off in (-PLUG / 4, PLUG / 4):
        c = PLUG / 2 + RIB_PROUD - RIB_R
        r = mf.Manifold.cylinder(DEPTH - TIP - 0.5, RIB_R, RIB_R, 24).translate((0, 0, z1))
        ribs += [r.translate((s * c, off, 0)), r.translate((off, s * c, 0))]
cap = lid + plug + mf.Manifold.batch_boolean(ribs, mf.OpType.Add)
# pry notch on the underside of one lid edge (open to the outside)
cap = cap - box(PRY_W, (LID - OPEN) / 2 + 0.5, PRY_D, cy=-(LID / 2) + ((LID - OPEN) / 2 + 0.5) / 2 - 0.25, z0=LID_T - PRY_D)

g = cap.to_mesh()
t = trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=False)
t.merge_vertices()
print('cap watertight', t.is_watertight, 'bodies', len(t.split(only_watertight=False)), 'bounds', t.bounds.round(2).tolist(), 'vol', round(t.volume, 1))
t.export(sys.argv[1])

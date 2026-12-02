import sys, numpy as np, trimesh, manifold3d as mf
sys.path.insert(0,'.')
from load import load
from shapely.geometry import Point, box, Polygon
src=sys.argv[1]; out=sys.argv[2]; bar=float(sys.argv[3]); hole=float(sys.argv[4]) if len(sys.argv)>4 else 5.556
MIN_OPEN=float(sys.argv[5]) if len(sys.argv)>5 else 6.0
m=load(src)
Z0,Z1=-42.8624992,-39.6874993
R_IN=31.21
def to_mf(t): return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices,np.float32),tri_verts=np.asarray(t.faces,np.uint32)))
def to_tm(M):
    g=M.to_mesh(); return trimesh.Trimesh(np.asarray(g.vert_properties)[:,:3],np.asarray(g.tri_verts),process=False)
F=to_mf(m)
F=F-mf.Manifold.cylinder(Z1-Z0+0.2, R_IN-0.05, R_IN-0.05, 256).translate((0,0,Z0-0.1))
pitch=hole+bar; disc=Point(0,0).buffer(R_IN+0.3,resolution=128)
open_disc=Point(0,0).buffer(R_IN,resolution=128)
n=int(R_IN/pitch)+2; holes=[]
for i in range(-n,n+1):
    for j in range(-n,n+1):
        cx,cy=(i+0.5)*pitch,(j+0.5)*pitch
        h=box(cx-hole/2,cy-hole/2,cx+hole/2,cy+hole/2).intersection(open_disc)
        if h.area>=MIN_OPEN: holes.append(h)
g=disc
for h in holes: g=g.difference(h)
polys=[g] if g.geom_type=='Polygon' else list(g.geoms)
contours=[]
for pg in polys:
    contours.append(np.array(pg.exterior.coords[:-1]))
    for it in pg.interiors: contours.append(np.array(it.coords[:-1]))
cs=mf.CrossSection(contours, mf.FillRule.EvenOdd)
G=mf.Manifold.extrude(cs, Z1-Z0).translate((0,0,Z0))
F=F+G
F=F.simplify(1e-4)
t=to_tm(F); t.merge_vertices(); t.update_faces(t.nondegenerate_faces(height=1e-6)); t.remove_unreferenced_vertices()
print(f'bar {bar} hole {hole}: watertight',t.is_watertight,'manifold status',F.status(),'vol',round(t.volume,1),'genus',F.genus())
print('openings',len(holes),'open area',round(sum(h.area for h in holes),1),'smallest',round(min(h.area for h in holes),2))
t.export(out)

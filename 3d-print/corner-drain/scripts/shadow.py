import trimesh, numpy as np, pickle
from trimesh.path.polygons import projected
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
out={}
for name,f in [('h1','bay/half1.stl'),('h2','bay/half2.stl'),('fn','bay/funnel_bayonet.stl')]:
    t=trimesh.load(f)
    # union of projected triangles (exact silhouette, no simplification)
    tris=t.vertices[t.faces][:,:,:2]
    polys=[Polygon(tr) for tr in tris if Polygon(tr).area>1e-9]
    sh=unary_union(polys).buffer(0)
    out[name]=sh
    print(name, 'shadow bounds',np.round(sh.bounds,2),'area',round(sh.area,1), sh.geom_type)
pickle.dump(out,open('shadows.pkl','wb'))

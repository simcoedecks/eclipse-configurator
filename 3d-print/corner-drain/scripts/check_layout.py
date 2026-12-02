import json, numpy as np, trimesh, manifold3d as mf, itertools
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import sys; P=json.load(open(sys.argv[1]))
src={'cap':('bay/cap.stl',0.0),'h1':('bay/half1.stl',27.78125),'h2':('bay/half2.stl',22.7684326),'fn':('bay/funnel_bayonet.stl',42.862499)}
def M(t): return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices,np.float32),tri_verts=np.asarray(t.faces,np.uint32)))
base={k:M(trimesh.load(f)) for k,(f,_) in src.items()}
objs=[(l,base[k].rotate((0,0,r)).translate((x,y,src[k][1]))) for l,k,r,x,y in P]
for l,o in objs:
    b=o.bounding_box(); print(f'{l:15s} x {b[0]:6.1f}..{b[3]:6.1f}  y {b[1]:6.1f}..{b[4]:6.1f}  z {b[2]:.2f}..{b[5]:.1f}')
mn=99
for (a,oa),(b,ob) in itertools.combinations(objs,2):
    g=oa.min_gap(ob,30); mn=min(mn,g)
    if g<29: print(f'   3D gap {a} <-> {b}: {g:.1f}')
print('min 3D gap',round(mn,2))
fig,ax=plt.subplots(figsize=(7.5,7))
ax.plot([25,350,350,25,25],[0,0,320,320,0],'k--',lw=1,label='right-nozzle printable area'); ax.plot([0,350,350,0,0],[0,0,320,320,0],'k-',lw=.5)
for (l,o),(lab,k,*_) in zip(objs,P):
    t=o.to_mesh(); V=np.asarray(t.vert_properties)[:,:3]; T=np.asarray(t.tri_verts)
    tm=trimesh.Trimesh(V,T,process=False)
    from trimesh.path.polygons import projected
    from shapely.geometry import Polygon; from shapely.ops import unary_union
    sh=unary_union([Polygon(tr) for tr in V[T][:,:,:2] if Polygon(tr).area>1e-9])
    geoms=[sh] if sh.geom_type=='Polygon' else list(sh.geoms)
    col='#d19a3b' if k=='cap' else '#3b6fd1' if k=='fn' else ('#8a8a8a' if k=='h1' else '#5e5e5e')
    for g in geoms:
        x,y=g.exterior.xy; ax.fill(x,y,color=col,alpha=.85,lw=0)
    c=sh.centroid.coords[0]; ax.text(*c,lab,ha='center',va='center',fontsize=8,color='w',weight='bold')
ax.set_aspect('equal'); ax.set_xlim(-5,355); ax.set_ylim(-5,325); ax.legend(loc='upper left',fontsize=7)
ax.set_title(sys.argv[3])
plt.savefig(sys.argv[2],dpi=95,bbox_inches='tight')

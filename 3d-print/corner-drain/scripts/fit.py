import numpy as np, trimesh, manifold3d as mf
def M(t): return mf.Manifold(mf.Mesh(vert_properties=np.asarray(t.vertices,np.float32),tri_verts=np.asarray(t.faces,np.uint32)))
HALVES={1:(42.86,4.762,-27.78125),2:(-38.50,4.763,-22.7684326)}
plate=None
for k,o in HALVES.items():
    h=M(trimesh.load(f'bay/half{k}.stl')).translate((-o[0],-o[1],-o[2]))
    plate=h if plate is None else plate+h
print('plate genus/vol',plate.genus(),round(plate.volume(),1))
def use_frame(f):
    t=trimesh.load(f); V=t.vertices.copy(); V[:,2]=3.175+(-39.6875-V[:,2]); V[:,1]=-V[:,1]
    return M(trimesh.Trimesh(V,t.faces,process=False))
Fb=use_frame('bay/funnel_bayonet.stl'); Fo=use_frame('funnel_16.stl')
def inter(F,ang,dz=0): return (plate ^ F.rotate((0,0,ang)).translate((0,0,dz))).volume()
print('old funnel seated (any angle) overlap:', round(inter(Fo,0),3))
print('bayonet funnel, lugs aligned to slots (72.5):')
for dz in [8,5,3,1.5,0.5,0]: print('   drop height',dz,'overlap',round(inter(Fb,72.5,dz),3))
print('twist clockwise while seated:')
for a in [72.5,65,60,55,50,47.5,45,40]: print('   angle',a,'(turned',72.5-a,') overlap',round(inter(Fb,a),3))
print('locked (47.5) lift test:')
for dz in [0.05,0.1,0.15,0.2,0.3,0.5]: print('   lift',dz,'overlap',round(inter(Fb,47.5,dz),3))
print('not aligned (0 deg) seated overlap', round(inter(Fb,0),2))

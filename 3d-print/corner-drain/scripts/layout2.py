import pickle, numpy as np, itertools, json
from shapely.geometry import Polygon, box, Point
from shapely import affinity
SH=pickle.load(open('shadows.pkl','rb')); SH={k:Polygon(v.exterior) for k,v in SH.items()}
BED=box(25,0,350,320); EDGE=2.0
def place(k,r,x,y): return affinity.translate(affinity.rotate(SH[k],r,origin=(0,0)),x,y)
best=None
for G in [6]:
  for gx in np.arange(6,30,2):
    for gy in np.arange(6,30,2):
      X0,Y0=25+EDGE+0.05+90.13,EDGE+0.05+90.09
      fixed=[('Set A - half 1','h1',0,X0-42.86,Y0-4.762),('Set A - half 2','h2',0,X0+38.50+G,Y0-4.763)]
      xr=X0+80.61+G+gx
      fixed.append(('Set B - half 1','h1',0,xr+47.27,Y0-4.762))
      fixed.append(('Set B - half 2','h2',90,25+EDGE+85.33,Y0+80.57+gy+42.11))
      shp=[place(*f[1:]) for f in fixed]
      if not all(BED.buffer(-EDGE).contains(s) for s in shp): continue
      base=min(shp[2].distance(shp[0]),shp[2].distance(shp[1]),shp[3].distance(shp[0]),shp[3].distance(shp[1]),shp[3].distance(shp[2]))
      # funnel candidate centers
      cands=[(x,y) for x in np.arange(25+EDGE+40,350-EDGE-40,3) for y in np.arange(40+EDGE,320-EDGE-38.2,3)]
      ok=[]
      for c in cands:
          f=place('fn',0,*c)
          if not BED.buffer(-EDGE).contains(f): continue
          d=min(f.distance(s) for s in shp)
          if d>=6: ok.append((c,d))
      for (c1,d1),(c2,d2) in itertools.combinations(ok,2):
          dd=np.hypot(c1[0]-c2[0],c1[1]-c2[1])-79.8
          m=min(base,d1,d2,dd,gx)
          if best is None or m>best[0]:
              best=(m,G,gx,gy,c1,c2,fixed)
m,G,gx,gy,c1,c2,fixed=best
print('best min gap',round(m,1),'G',G,'gx',gx,'gy',gy,'funnels',c1,c2)
P=fixed+[('Funnel A','fn',0,*map(float,c1)),('Funnel B','fn',0,*map(float,c2))]
json.dump([[l,k,float(r),float(x),float(y)] for l,k,r,x,y in P],open('layout.json','w'))

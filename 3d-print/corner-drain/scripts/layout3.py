import pickle, json, numpy as np, itertools, trimesh
from shapely.geometry import Polygon, box
from shapely import affinity
from shapely.ops import unary_union
SH=pickle.load(open('shadows.pkl','rb')); SH={k:Polygon(v.exterior) for k,v in SH.items()}
SH['cap']=box(-28.2,-28.2,28.2,28.2)
BED=box(25,0,350,320).buffer(-2.0)
def place(k,r,x,y): return affinity.translate(affinity.rotate(SH[k],r,origin=(0,0)),x,y)
P=json.load(open('layout.json'))
fixed=[p for p in P if p[1]!='fn']
fs=[place(*p[1:]) for p in fixed]
cf=[(x,y) for x in np.arange(60,350,2.0) for y in np.arange(40,320,2.0)]
def free(k,step=2.0):
    out=[]
    r=40 if k=='fn' else 28.3
    for x in np.arange(25+2+r,350-2-r+0.01,step):
        for y in np.arange(2+r,320-2-r+0.01,step):
            s=place(k,0,x,y)
            if not BED.contains(s): continue
            d=min(s.distance(f) for f in fs)
            if d>=5: out.append(((x,y),d,s))
    return out
FN=free('fn'); CP=free('cap')
print(len(FN),len(CP))
best=None
FN.sort(key=lambda a:-a[1]); 
for (c1,d1,s1),(c2,d2,s2) in itertools.combinations(FN,2):
    dd=s1.distance(s2)
    m=min(d1,d2,dd)
    if best and m<=best[0]: continue
    if dd<5: continue
    caps=[(c,min(d,s.distance(s1),s.distance(s2)),s) for c,d,s in CP if s.distance(s1)>=5 and s.distance(s2)>=5]
    for (k1,e1,t1),(k2,e2,t2) in itertools.combinations(caps,2):
        mm=min(m,e1,e2,t1.distance(t2))
        if best is None or mm>best[0]: best=(mm,c1,c2,k1,k2)
print('best min gap',round(best[0],2),best[1:])
m,c1,c2,k1,k2=best
P2=fixed+[['Funnel A','fn',0.0,float(c1[0]),float(c1[1])],['Funnel B','fn',0.0,float(c2[0]),float(c2[1])],['Cap A','cap',0.0,float(k1[0]),float(k1[1])],['Cap B','cap',0.0,float(k2[0]),float(k2[1])]]
json.dump(P2,open('layout2.json','w'))

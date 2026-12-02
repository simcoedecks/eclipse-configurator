import re, numpy as np, trimesh, sys
def load(path):
    s=open(path).read()
    v=np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',s),float)
    t=np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"',s),int)
    return trimesh.Trimesh(v,t,process=False)
if __name__=="__main__":
    for p in sys.argv[1:]:
        m=load(p); print(p, m.bounds.round(2).tolist(), 'watertight',m.is_watertight,'vol',round(m.volume,1),'faces',len(m.faces))

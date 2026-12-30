import numpy as np, cv2
def specks(p):
    """flatten big light/dark blotches in grass, and paint out small specks (flowers, pebbles, mushrooms, bits)"""
    r,g,b=[p[...,i].astype(np.float32) for i in range(3)]
    hsv=cv2.cvtColor(p,cv2.COLOR_RGB2HSV); Hh,S,V=[hsv[...,i].astype(int) for i in range(3)]
    grass=((g>r+5)&(g>b+10)&(V>60)).astype(np.uint8)
    grass=cv2.morphologyEx(grass,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    # specks: small non-grass blobs sitting inside grass
    near=cv2.erode(cv2.morphologyEx(grass,cv2.MORPH_CLOSE,np.ones((15,15),np.uint8)),np.ones((3,3),np.uint8))
    sp=((1-grass)&near).astype(np.uint8)
    n,lab,st,_=cv2.connectedComponentsWithStats(sp,8)
    m=np.zeros_like(sp)
    for i in range(1,n):
        if 3<=st[i,4]<=140 and st[i,2]<=18 and st[i,3]<=18: m[lab==i]=1
    # leftover thin fence lines painted on the grass
    brown=((r>g+4)&(r>b+15)&(V<170)&(near>0)).astype(np.uint8)
    brown=cv2.morphologyEx(brown,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    n2,lab2,st2,_=cv2.connectedComponentsWithStats(brown,8)
    for i in range(1,n2):
        x,y,w,h,a=st2[i]
        if a>=10 and (min(w,h)<=10 or a<0.3*w*h) and a<6000: m[lab2==i]=1
    m=cv2.dilate(m,np.ones((3,3),np.uint8))
    return m

def flatten(out, tgt=None):
    r,g,b=[out[...,i].astype(np.float32) for i in range(3)]
    V=out.max(2).astype(int)
    grass=((g>r+5)&(g>b+10)&(V>60)).astype(np.uint8)
    grass=cv2.morphologyEx(grass,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    # flatten blotches: divide out the large-scale brightness of the grass
    of=out.astype(np.float32); w=cv2.dilate(grass,np.ones((3,3),np.uint8)).astype(np.float32)
    L=of.mean(2); blur=lambda a: cv2.GaussianBlur(a,(0,0),14)
    low=blur(L*w)/(blur(w)+1e-3)
    if tgt is None: tgt=np.median(L[grass>0]) if grass.any() else L.mean()
    k=np.clip((tgt/(low+1e-3))**1.0,0.7,1.45)
    ws=cv2.GaussianBlur(w,(0,0),2)[...,None]
    of=of*(1-ws)+of*k[...,None]*ws
    return np.clip(of,0,255).astype(np.uint8)

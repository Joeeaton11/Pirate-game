import numpy as np, cv2
def grass_mask(p):
    q=cv2.medianBlur(p,5); r,g,b=[q[...,i].astype(int) for i in range(3)]
    V=q.max(2).astype(int)
    return ((g>r+4)&(g>b+8)&(V>70)&(V<215)).astype(np.uint8)
def clutter(p, maxarea=30000):
    """everything inside the grass that is not grass: small non-grass islands (bushes, clumps, coconuts,
    mushrooms, puddles, flowers, bits). Big non-grass areas (paths, cobbles, sand, fields, water, rocks) stay."""
    gm=grass_mask(p)
    ng=(1-gm).astype(np.uint8)
    ng=cv2.morphologyEx(ng,cv2.MORPH_OPEN,np.ones((2,2),np.uint8))
    n,lab,st,_=cv2.connectedComponentsWithStats(ng,8)
    small=np.zeros(n,bool); small[1:]=st[1:,4]<maxarea
    # a component touching the chunk border may be part of something big: keep it
    H,W=ng.shape
    edge=np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])); small[edge]=False
    m=small[lab].astype(np.uint8)
    # also dark-green blob bushes that read as "grass" by colour (dark outlines inside)
    hsv=cv2.cvtColor(p,cv2.COLOR_RGB2HSV); r,g,b=[p[...,i].astype(int) for i in range(3)]
    Vf=hsv[...,2].astype(np.float32); loc=cv2.GaussianBlur(Vf*gm,(0,0),25)/np.maximum(cv2.GaussianBlur(gm.astype(np.float32),(0,0),25),1e-3)
    core=((Vf<loc*0.70)&(g>r)&(g>=b)).astype(np.uint8)
    core=cv2.morphologyEx(core,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    m=m|core
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((7,7),np.uint8))
    pad=np.pad(m,1); ff=pad.copy(); cv2.floodFill(ff,None,(0,0),1); holes=(1-ff)[1:-1,1:-1]
    # fill holes only where small (enclosed grass bits inside clumps)
    n2,l2,s2,_=cv2.connectedComponentsWithStats(holes.astype(np.uint8),8)
    hs=np.zeros(n2,bool); hs[1:]=s2[1:,4]<3000; m=m|hs[l2].astype(np.uint8)
    return cv2.dilate(m,np.ones((5,5),np.uint8))

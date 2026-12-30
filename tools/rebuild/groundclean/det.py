import numpy as np, cv2
def detect(p, vmax=100):
    hsv=cv2.cvtColor(p,cv2.COLOR_RGB2HSV); H,S,V=[hsv[...,i].astype(int) for i in range(3)]
    r,g,b=[p[...,i].astype(int) for i in range(3)]
    core=((V<vmax)&(g>r)&(g>=b)).astype(np.uint8)
    core=cv2.morphologyEx(core,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    pad=np.pad(core,1); ff=pad.copy(); cv2.floodFill(ff,None,(0,0),1); core=core|(1-ff)[1:-1,1:-1]
    core=cv2.morphologyEx(core,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    n,lab,st,_=cv2.connectedComponentsWithStats(core,8)
    keep=np.zeros_like(core)
    for i in range(1,n):
        x,y,w,h,a=st[i]
        if a>=40: keep[lab==i]=1
    near=cv2.dilate(keep,np.ones((9,9),np.uint8))
    fl=((S>110)&(((H<12)|(H>160))|((H>100)&(H<135)))).astype(np.uint8)
    keep=keep|(fl&near)
    keep=cv2.morphologyEx(keep,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    return cv2.dilate(keep,np.ones((5,5),np.uint8))

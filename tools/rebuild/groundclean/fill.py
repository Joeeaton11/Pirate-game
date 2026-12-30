import numpy as np, cv2
def fill(p, mask, rng=None, B=28, step=22):
    rng=rng or np.random.default_rng(1)
    out=p.copy().astype(np.float32); H,W=mask.shape
    r,g,b=[p[...,i].astype(int) for i in range(3)]
    hsv=cv2.cvtColor(p,cv2.COLOR_RGB2HSV)
    ok=((g>r)&(g>b)&(hsv[...,2]>95)).astype(np.uint8) & (1-cv2.dilate(mask,np.ones((5,5),np.uint8)))
    integ=cv2.integral(ok)
    ys,xs=np.mgrid[0:H-B:4,0:W-B:4]; ys=ys.ravel(); xs=xs.ravel()
    full=(integ[ys+B,xs+B]-integ[ys,xs+B]-integ[ys+B,xs]+integ[ys,xs])==B*B
    pool=np.stack([xs[full],ys[full]],1)
    if len(pool)==0: return p,0
    pm=np.array([p[y:y+B,x:x+B].reshape(-1,3).mean(0) for x,y in pool])
    soft=cv2.GaussianBlur(cv2.dilate(mask,np.ones((3,3),np.uint8)).astype(np.float32),(0,0),1.5)
    soft=np.clip(soft*1.5,0,1)
    # local target colour: grass around, blurred, ignoring the mask
    w=ok.astype(np.float32); big=lambda a: cv2.GaussianBlur(a,(0,0),18)
    tgt=np.dstack([big(p[...,c].astype(np.float32)*w) for c in range(3)])/(big(w)[...,None]+1e-3)
    n=0
    for y in range(0,H,step):
        for x in range(0,W,step):
            y1,x1=min(H,y+B),min(W,x+B)
            if not mask[y:y1,x:x1].any(): continue
            t=tgt[y:y1,x:x1].reshape(-1,3).mean(0)
            near=np.nonzero((np.abs(pool[:,0]-x)<350)&(np.abs(pool[:,1]-y)<350))[0]
            cand=near if len(near) else np.arange(len(pool))
            cand=rng.choice(cand,min(60,len(cand)),replace=False)
            j=cand[np.argmin(np.abs(pm[cand]-t).sum(1))]
            sx,sy=pool[j]; src=p[sy:sy+(y1-y),sx:sx+(x1-x)].astype(np.float32)
            src+= (t-pm[j])*0.8
            a=soft[y:y1,x:x1,None]
            out[y:y1,x:x1]=src*a+out[y:y1,x:x1]*(1-a); n+=1
    return np.clip(out,0,255).astype(np.uint8), n

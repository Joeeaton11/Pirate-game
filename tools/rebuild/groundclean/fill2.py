import numpy as np, cv2
def fill(p, mask, rng=None, B=32, step=12):
    """fill the mask with blocks of nearby clean grass, blended with soft windows so no block edges show"""
    rng=rng or np.random.default_rng(1)
    H,W=mask.shape; pf=p.astype(np.float32)
    r,g,b=[p[...,i].astype(int) for i in range(3)]
    V=p.max(2).astype(int)
    import clutter as _c
    ok=_c.grass_mask(p) & (1-cv2.dilate(mask,np.ones((9,9),np.uint8)))
    integ=cv2.integral(ok)
    ys,xs=np.mgrid[0:max(1,H-B):4,0:max(1,W-B):4]; ys=ys.ravel(); xs=xs.ravel()
    full=(integ[ys+B,xs+B]-integ[ys,xs+B]-integ[ys+B,xs]+integ[ys,xs])>=B*B*0.97
    pool=np.stack([xs[full],ys[full]],1)
    if len(pool)<5: return p,0
    pm=np.array([pf[y:y+B,x:x+B].reshape(-1,3).mean(0) for x,y in pool])
    gmean=np.median(pm,0)
    w=ok.astype(np.float32); big=lambda a: cv2.GaussianBlur(a,(0,0),30)
    den=big(w)[...,None]
    tgt=np.dstack([big(pf[...,c]*w) for c in range(3)])/np.maximum(den,1e-3)
    tgt=np.where(den>0.05,tgt,gmean)
    win=np.outer(np.hanning(B+2)[1:-1],np.hanning(B+2)[1:-1]).astype(np.float32)[...,None]
    acc=np.zeros_like(pf); wacc=np.zeros((H,W,1),np.float32)
    need=cv2.dilate(mask,np.ones((B//2,B//2),np.uint8))
    n=0
    for y in range(-B//2,H,step):
        for x in range(-B//2,W,step):
            ya,yb,xa,xb=max(0,y),min(H,y+B),max(0,x),min(W,x+B)
            if ya>=yb or xa>=xb or not need[ya:yb,xa:xb].any(): continue
            t=tgt[ya:yb,xa:xb].reshape(-1,3).mean(0)
            near=np.nonzero((np.abs(pool[:,0]-x)<400)&(np.abs(pool[:,1]-y)<400))[0]
            cand=near if len(near)>=8 else np.arange(len(pool))
            cand=rng.choice(cand,min(40,len(cand)),replace=False)
            j=cand[np.argmin(np.abs(pm[cand]-t).sum(1))]
            sx,sy=pool[j]
            src=pf[sy:sy+B,sx:sx+B]+(t-pm[j])
            oy,ox=ya-y,xa-x
            acc[ya:yb,xa:xb]+=src[oy:oy+yb-ya,ox:ox+xb-xa]*win[oy:oy+yb-ya,ox:ox+xb-xa]
            wacc[ya:yb,xa:xb]+=win[oy:oy+yb-ya,ox:ox+xb-xa]; n+=1
    filled=np.where(wacc>1e-4,acc/np.maximum(wacc,1e-4),pf)
    a=np.clip(cv2.GaussianBlur(mask.astype(np.float32),(0,0),1.5)*1.6,0,1)[...,None]
    return np.clip(filled*a+pf*(1-a),0,255).astype(np.uint8), n

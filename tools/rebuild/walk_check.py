import re, json, math, numpy as np, cv2
from PIL import Image
from collections import deque
ROOT='/home/claude/pirate-game/'
bp=open(ROOT+'src/blueprint/tortugaBlueprint.generated.ts').read()
X0,Y0,R=-620,-580,2   # 2 cells per unit
W,H=1240*R,1120*R
def c(x,y): return int((x-X0)*R), int((y-Y0)*R)
blk=np.zeros((H,W),np.uint8)
# water from the ground (6 px/unit)
g=np.array(Image.open('/tmp/ground0.png').convert('RGB')).astype(np.int16)
water=((g[...,2]>g[...,0]+25)&(g[...,2]>g[...,1]-40)).astype(np.uint8)
water=cv2.resize(water,(W,H),interpolation=cv2.INTER_NEAREST); blk|=water
# buildings
B=[]
for m in re.finditer(r"key: '(\w+)'.*?l: (-?[\d.]+), t: (-?[\d.]+), w: ([\d.]+), h: ([\d.]+), door: \[(-?[\d.]+), (-?[\d.]+)\]",bp):
    k,l,t,w,h,dx,dy=m.groups(); l,t,w,h,dx,dy=map(float,(l,t,w,h,dx,dy)); B.append((k,l,t,w,h,dx,dy))
    x0,y0=c(l,t); x1,y1=c(l+w,t+h); blk[y0:y1,x0:x1]=1
# fences
fs=open(ROOT+'src/blueprint/artFences.generated.ts').read()
FS=[tuple(map(float,m)) for m in re.findall(r"\[(-?[\d.]+), (-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\]",fs.split('FENCE_SOLIDS')[1])]
for l,t,r,b in FS:
    if r-l>b-t: cy=(t+b)/2; x0,y0=c(l,cy-1.6); x1,y1=c(r,cy+1.6)
    else: cx=(l+r)/2; x0,y0=c(cx-1.6,t); x1,y1=c(cx+1.6,b)
    blk[max(0,y0):y1,max(0,x0):x1]=2
# trunks
src=open(ROOT+'src/blueprint/artObjects.generated.ts').read(); feet=open(ROOT+'src/blueprint/artFeet.generated.ts').read()
asp={a:float(v) for a,v in re.findall(r"^  (\w+): \{ src: [^,]+, aspect: ([\d.]+)",src,re.M)}
FE={a:tuple(map(float,v)) for a,*v in re.findall(r"^  (\w+): \[([\d.]+), ([\d.]+), ([\d.]+)\]",feet,re.M)}
T=[]
for a,x,y,w in re.findall(r"\['(\w+)', (-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\]",src.split('OBJ_SLOTS')[1]):
    if a in FE and a in asp:
        x,y,w=float(x),float(y),float(w); f=FE[a]; h=w*asp[a]
        tx=x-w/2+f[1]*w; ty=y-f[0]*h; hw=max(0.7,f[2]*w*0.32); T.append((a,tx,ty))
        x0,y0=c(tx-hw,ty-1.65); x1,y1=c(tx+hw,ty+1.65); blk[max(0,y0):y1,max(0,x0):x1]=3
# roads
road=np.zeros((H,W),np.uint8)
for m in re.finditer(r"\{ name: [^,]+, kind: '(\w+)', w: ([\d.]+), pts: (\[\[.*?\]\]) \}",bp):
    w=float(m.group(2)); pts=np.array(json.loads(m.group(3)),np.float32)
    cv2.polylines(road,[((pts-[X0,Y0])*R).astype(np.int32)],False,1,max(1,int(w*R)))
street=json.loads('['+re.search(r"^  street: \[([^\]]*)\]",bp,re.M).group(1)+']')
for i in range(0,len(street),4):
    l,t,r,b=street[i:i+4]; x0,y0=c(l,t); x1,y1=c(r,b); road[y0:y1,x0:x1]=1
# road cells blocked by new things
nb=(road>0)&((blk==2)|(blk==3))
print('road cells blocked: fences',int(((road>0)&(blk==2)).sum()/R/R),'u²  trees',int(((road>0)&(blk==3)).sum()/R/R),'u²')
# door reachability
bad=[]
for k,l,t,w,h,dx,dy in B:
    sx,sy=c(dx,dy+1.5)
    if not(0<=sx<W and 0<=sy<H): continue
    seen=np.zeros((H,W),bool); q=deque([(sx,sy)]); seen[sy,sx]=True; found=False; n=0
    while q and n<400000:
        x,y=q.popleft(); n+=1
        if road[y,x]: found=True; break
        for ddx,ddy in ((1,0),(-1,0),(0,1),(0,-1)):
            nx,ny=x+ddx,y+ddy
            if 0<=nx<W and 0<=ny<H and not seen[ny,nx] and blk[ny,nx] in (0,):
                seen[ny,nx]=True; q.append((nx,ny))
    if not found: bad.append((k,dx,dy,int(blk[sy,sx]),n))
print(len(B),'doors,',len(bad),'cannot reach a road:'); 
for b in bad: print('  ',b)
np.save('/tmp/gb/blk.npy',blk); np.save('/tmp/gb/road.npy',road)
# all doors (BP_DOORS)
D=[(i,float(x),float(y)) for i,x,y in re.findall(r"\{ id: '(\w+)', x: (-?[\d.]+), y: (-?[\d.]+) \}",bp[bp.index('export const BP_DOORS'):])]
bad2=[]
for k,dx,dy in D:
    sx,sy=c(dx,dy+1.5)
    seen=np.zeros((H,W),bool); q=deque([(sx,sy)]); seen[sy,sx]=True; found=False; n=0
    if blk[sy,sx]: bad2.append((k,dx,dy,'door spot blocked by',int(blk[sy,sx]))); continue
    while q and n<600000:
        x,y=q.popleft(); n+=1
        if road[y,x]: found=True; break
        for ddx,ddy in ((1,0),(-1,0),(0,1),(0,-1)):
            nx,ny=x+ddx,y+ddy
            if 0<=nx<W and 0<=ny<H and not seen[ny,nx] and blk[ny,nx]==0:
                seen[ny,nx]=True; q.append((nx,ny))
    if not found: bad2.append((k,dx,dy,'no road reached',n))
print(len(D),'BP doors,',len(bad2),'problems'); [print('  ',b) for b in bad2]
n,lab,st,cen=cv2.connectedComponentsWithStats(nb.astype(np.uint8),8)
for i in range(1,n):
    if st[i,4]>=8: print('road blocked at', round(cen[i][0]/R+X0,1), round(cen[i][1]/R+Y0,1), 'size', st[i,4]/R/R, 'by', 'fence' if (blk[lab==i]==2).any() else 'tree')

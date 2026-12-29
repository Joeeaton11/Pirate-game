import numpy as np, glob, os
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, binary_dilation
R='/home/claude/pirate-game/assets/painted_plants/'
full=Image.open('/tmp/rb/full.png').convert('RGB'); g0=Image.open('/tmp/ground0.png').convert('RGB')
def spr(n):
    im=Image.open(R+n+'.png').convert('RGBA'); return im.resize((max(1,im.width//3),max(1,im.height//3)),Image.NEAREST)
KIND={'path':['hibiscus','bougainvillea','white_bush','round_shrub','grass_tuft','pebbles'],
      'house':['hibiscus','bougainvillea','white_bush','aloe','agave','round_shrub'],
      'water':['fern_low','fern_tall','reeds','banana','reeds'],
      'wild':['leafy_shrub','big_shrub','fern_tall','banana','boulder_small','boulder_mossy'],
      'sand':['agave','boulder_small']}
SP={k:[spr(n) for n in v] for k,v in KIND.items()}
rng=np.random.default_rng(3)
def mock(box,name):
    a=np.array(full.crop(box)).astype(int); b=np.array(g0.crop(box)).astype(int)
    r,g,bl=b[...,0],b[...,1],b[...,2]
    green=(g>=r)&(g>bl+12); water=(bl>r+25)
    sand=(r>g)&(r>bl+30)&~green
    lum=b.sum(-1)/3; dark=lum<62
    occ=binary_dilation(np.abs(a-b).sum(-1)>40,iterations=4)
    dn=distance_transform_edt(green)   # px to non-green
    dw=distance_transform_edt(~water)
    out=Image.fromarray(a.astype(np.uint8)).convert('RGBA'); H,W=a.shape[:2]
    placed=[];items=[]
    ys,xs=np.nonzero(green&~occ); idx=rng.permutation(len(xs))
    for i in idx[:6000]:
        x,y=xs[i],ys[i]
        if any((x-px)**2+(y-py)**2<34**2 for px,py in placed): continue
        if dw[y,x]<30: kind='water'
        elif dn[y,x]<10:
            near=occ[max(0,y-40):y+10,max(0,x-30):x+30].mean()>0.25
            kind='house' if near else 'path'
        else: continue
        if dn[y,x]<3: continue
        if dark[max(0,y-24):y+12,max(0,x-24):x+24].mean()>0.12: continue   # cliffs, rocks and deep forest
        s=SP[kind][rng.integers(len(SP[kind]))]
        x0,y0=x-s.width//2,y-s.height
        if x0<0 or y0<0 or x0+s.width>W or y-0>H: continue
        if occ[y0:y,x0:x0+s.width].mean()>0.05: continue
        placed.append((x,y)); items.append((y,x0,y0,s))
        for k in range(rng.integers(1,3)):
            nx,ny=x+int(rng.integers(-14,15)),y+int(rng.integers(-6,7))
            if not(0<=nx<W and 0<=ny<H) or not green[ny,nx] or occ[ny,nx]: continue
            s2=SP[kind][rng.integers(len(SP[kind]))]; a0,b0=nx-s2.width//2,ny-s2.height
            if a0<0 or b0<0 or a0+s2.width>W or occ[b0:ny,a0:a0+s2.width].mean()>0.05: continue
            items.append((ny,a0,b0,s2))
        # small group of 1-2 more
    for y,x0,y0,s in sorted(items,key=lambda t:t[0]): out.alpha_composite(s,(x0,y0))
    before=Image.fromarray(a.astype(np.uint8)); after=out.convert('RGB')
    Z=2; w,h=before.width*Z,before.height*Z
    c=Image.new('RGB',(w*2+16,h+40),(255,255,255)); d=ImageDraw.Draw(c)
    c.paste(before.resize((w,h),Image.NEAREST),(0,40)); c.paste(after.resize((w,h),Image.NEAREST),(w+16,40))
    f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',24) if os.path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf') else None
    d.text((8,6),'Now',fill=(20,20,20),font=f); d.text((w+24,6),f'With plants ({len(items)} painted plants)',fill=(20,20,20),font=f)
    c.save(f'/tmp/mk/{name}_painted.jpg',quality=92); print(name,len(items))
mock((3600,3150,4300,3600),'mock_town')
mock((6000,3200,6700,3800),'mock_river')
mock((1350,2500,2050,3000),'mock_village')

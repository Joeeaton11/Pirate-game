import re, json, os, glob, hashlib, numpy as np
from PIL import Image
L=open('mjs/m.js').read().split('\n')
A=json.load(open('A/index.json'))
mods={}
for l in L:
    m=re.search(r'uri:(__A\[(\d+)\]|"\./a/([0-9a-f]+\.\w+)"),width:(\d+),height:(\d+)',l)
    k=re.search(r'\},(\d+),\[\]\);$',l)
    if m and k:
        f = A[m.group(2)] if m.group(2) else '/home/claude/pirate-game/recovery/playtest_assets/'+m.group(3)
        mods[int(k.group(1))]={'file':f,'w':int(m.group(4)),'h':int(m.group(5))}
print('asset modules',len(mods))
# fingerprint: size + 16x16 grey thumbnail
def fp(p):
    try: im=Image.open(p).convert('RGBA')
    except Exception: return None
    return im.size, np.asarray(im.resize((16,16),Image.BILINEAR)).astype(np.int16)
repo={}
for p in glob.glob('/home/claude/pirate-game/assets/**/*.png',recursive=True)+glob.glob('/home/claude/pirate-game/assets/**/*.jpg',recursive=True):
    if '/v2/' in p or 'weave_tests' in p: continue
    r=fp(p)
    if r: repo.setdefault(r[0],[]).append((p,r[1]))
res={}
for mid,d in mods.items():
    r=fp(d['file'])
    if not r: res[mid]=None; continue
    best=None
    for p,t in repo.get(r[0],[]):
        diff=np.abs(t-r[1]).mean()
        if best is None or diff<best[1]: best=(p,diff)
    res[mid]= best[0].replace('/home/claude/pirate-game/','') if best and best[1]<2.0 else None
json.dump({'mods':mods,'repo':res},open('assetmap.json','w'))
print('matched',sum(1 for v in res.values() if v),'new',sum(1 for v in res.values() if not v))

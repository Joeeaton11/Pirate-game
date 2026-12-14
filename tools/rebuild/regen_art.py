import json,sys,re
sys.path.insert(0,'/home/claude/recover'); from emit import *
d=json.load(open('/home/claude/recover/mods.json'))
def regen(path, modid, order):
    old=open(R+path).read(); ex=d[str(modid)]
    head=old.split('export const')[0]
    parts=[head.rstrip('\n')]
    types={m.group(1):m.group(2) for m in re.finditer(r'export const (\w+)(: [^=]+)? =',old)}
    for name in order:
        v=ex[name]; t=types.get(name) or ''
        if isinstance(v,dict) and name.endswith('ASSETS'):
            parts.append(f"export const {name}{t} = {{\n"+'\n'.join(dict_lines(v))+"\n};")
        else:
            parts.append(f"export const {name}{t} = {lit(v,name.lower())};")
    open(R+path,'w').write('\n'.join(parts)+'\n')
regen('src/blueprint/tortugaArtSlots.generated.ts',1827,['ART_ASSETS','ART_WINDOWS','ART_CHIMNEYS','ART_SLOTS'])
regen('src/blueprint/artObjects.generated.ts',2253,['OBJ_ASSETS','OBJ_SLOTS'])
print('new recovered files', len(used))

"""Turn evaluated playtest module exports back into TypeScript source.
Assets ({"$asset": id}) become require('../../<path>'): the repo file when the image matches one,
otherwise the recovered image saved under assets/recovered/<hint>.<ext>."""
import json, os, re, shutil
R='/home/claude/pirate-game/'
AM=json.load(open('/home/claude/recover/assetmap.json')); MODS=AM['mods']; REPO=AM['repo']
used={}
def asset_path(aid, hint):
    aid=str(aid)
    if REPO.get(aid): return REPO[aid]
    if aid in used: return used[aid]
    src=MODS[aid]['file']; ext=os.path.splitext(src)[1]
    name=re.sub(r'[^\w.-]','_',hint)[:80] or f'a{aid}'
    rel=f'assets/recovered/{name}{ext}'; n=1
    while os.path.exists(R+rel) and open(R+rel,'rb').read()!=open(src,'rb').read():
        rel=f'assets/recovered/{name}_{n}{ext}'; n+=1
    os.makedirs(R+'assets/recovered',exist_ok=True); shutil.copy(src,R+rel); used[aid]=rel; return rel
def lit(v, hint='', depth=0, rel_prefix='../../'):
    if isinstance(v,dict):
        if set(v)=={'$asset'}: return f"require('{rel_prefix}{asset_path(v['$asset'],hint)}')"
        items=[]
        for k,x in v.items():
            key=k if re.match(r'^[A-Za-z_$][\w$]*$',k) else json.dumps(k)
            items.append(f"{key}: {lit(x, hint+('_' if hint else '')+k if isinstance(x,dict) and set(x)!={'$asset'} else (hint if k in ('src','code') else hint+'_'+k), depth+1, rel_prefix)}")
        return '{ '+', '.join(items)+' }'
    if isinstance(v,list): return '['+', '.join(lit(x,hint,depth+1,rel_prefix) for x in v)+']'
    if isinstance(v,float) and v.is_integer(): return str(int(v))
    if isinstance(v,str): return "'"+v.replace('\\','\\\\').replace("'","\\'")+"'"
    return json.dumps(v)
def dict_lines(d, prefix=''):
    out=[]
    for k,x in d.items():
        key=k if re.match(r'^[A-Za-z_$][\w$]*$',k) else json.dumps(k)
        out.append(f"  {key}: {lit(x, prefix+k)},")
    return out

"""Assemble artifact text files from all saved read_file results: by path, line ranges. Reports gaps."""
import json, glob, re, collections, sys
D='/tmp/claude-tool-results/3c6635b3-5d80-5044-8b69-dea238cf09b8/'
files=collections.defaultdict(dict); total={}
for f in glob.glob(D+'mcp-claude-artifacts-read_file-*.txt')+glob.glob(D+'toolu_*.json'):
    try: d=json.load(open(f)); meta=json.loads(d[0]['text']); body=d[1]['text']
    except Exception: continue
    m=re.match(r'<untrusted-document-([0-9a-f]+)>',body)
    if not m: continue
    body=body[m.end():]; e=body.rfind(f'</untrusted-document-{m.group(1)}>'); body=body[:e] if e>=0 else body
    lines=body.split('\n')
    if lines and lines[-1]=='': lines=lines[:-1]
    off=meta['offset']; total[meta['path']]=meta['total_lines']
    nxt=meta.get('next_offset') or meta['total_lines']+1
    for i,l in enumerate(lines[:nxt-off]): files[meta['path']][off+i]=l
for p,ls in files.items():
    miss=[i for i in range(1,total[p]+1) if i not in ls]
    print(p,total[p],'have',len(ls),'missing',(miss[0],miss[-1],len(miss)) if miss else 0)
    if not miss and len(sys.argv)>1:
        open(f'/home/claude/recover/dchunks/{p}','w').write('\n'.join(ls[i] for i in range(1,total[p]+1))+'\n')

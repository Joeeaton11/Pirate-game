// Evaluate selected modules of the playtest bundle without running the app.
const fs=require('fs');
const src=fs.readFileSync('mjs/m.js','utf8').split('\n');
const F={}, D={}, C={};
global.window=global; global.__A=new Proxy({}, {get:(t,k)=>'__A'+k});
global.__d=(f,id,deps)=>{F[id]=f;D[id]=deps};
for(const l of src){ if(l.startsWith('__d(')) { try{ eval(l) }catch(e){} } }
function req(id){
  if(C[id]) return C[id].exports;
  const f=F[id]; const m={exports:{}}; C[id]=m;
  if(!f) return m.exports;
  const body=f.toString();
  if(/m.exports=\{uri:|r.exports=\{uri:/.test(body.slice(0,120))) { m.exports={$asset:id}; return m.exports; }
  try { f(global, req, ()=>{}, ()=>{}, m, m.exports, D[id]); } catch(e) { m.exports.__error=String(e).slice(0,200); }
  return m.exports;
}
const ids=process.argv.slice(2).map(Number); const out={};
for(const id of ids){ const ex=req(id); const o={};
  for(const k of Object.keys(ex)){ try{ const v=ex[k]; if(typeof v!=='function') o[k]=v; else o[k]='<function>'; }catch(e){o[k]='<err>'} }
  out[id]=o; }
fs.writeFileSync('mods.json', JSON.stringify(out));
for(const id of ids) console.log(id, Object.keys(out[id]).join(','), JSON.stringify(out[id]).length);

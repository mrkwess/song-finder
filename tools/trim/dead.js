const fs=require('fs'),ac=require('acorn'),w=require('acorn-walk');const F=require('path').join(__dirname,'../../setlist/index.html');const del=process.argv.includes('--del');let html=fs.readFileSync(F,'utf8');
const m=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].sort((a,b)=>b[1].length-a[1].length)[0];let js=m[1],off=m.index+8,gone=[];
for(;;){const ast=ac.parse(js,{ecmaVersion:2023});let hit=null;const refs={};
 w.full(ast,n=>{ if(n.type==='Identifier'){(refs[n.name]=refs[n.name]||[]).push(n.start);} });
 for(const n of ast.body){const ds=n.type==='FunctionDeclaration'?[n]:n.type==='VariableDeclaration'&&n.declarations.length===1&&n.declarations[0].id.type==='Identifier'?n.declarations:[];
  for(const d of ds){const nm=d.id.name;if(nm!=='TABS'&&!(refs[nm]||[]).some(p=>p<n.start||p>=n.end)){hit=[nm,n.start,n.end];break;}} if(hit)break;}
 if(!hit)break;gone.push(hit[0]); let a=hit[1],b=hit[2]; const ln=js[b]==='\n'&&(a===0||js[a-1]==='\n'); js=js.slice(0,a)+(ln?js.slice(b+1):js.slice(b));}
console.log(gone.length,gone.join(' '));if(del)fs.writeFileSync(F,html.slice(0,off)+js+html.slice(off+m[1].length));

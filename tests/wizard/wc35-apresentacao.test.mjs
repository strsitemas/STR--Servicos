import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';import ts from 'typescript';
const REV='a'.repeat(64);
function setup({user={id:'conta-sessao',papel:'PROFISSIONAL'},enabled=true,status='salvo',error=null}={}){
 const calls=[],perfil={id:'perfil-proprio',apresentacao:'Texto salvo',revisao:REV};
 const mocks={
 '@/lib/wizard/dossie-seguranca':{mesmaOrigem:req=>req.headers.get('origin')===new URL(req.url).origin},
 '@/lib/wizard/session':{sessao:async()=>user},
 '@/lib/wizard/perfil':{vinculosHabilitados:()=>enabled},
 '@/lib/wizard/security':{jsonError:(status,erro)=>Response.json({erro},{status}),lerJson:async req=>{try{return await req.json();}catch{return null;}}},
 '@/lib/wizard/apresentacao-profissional':{
 minhaApresentacao:async id=>{calls.push(['GET',id]);if(error)throw error;return status==='ausente'?null:perfil;},
 salvarApresentacao:async(...args)=>{calls.push(['PUT',...args]);if(error)throw error;return {status,perfil};}}};
 const code=ts.transpileModule(readFileSync('src/app/api/wizard/apresentacao-profissional/route.ts','utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText;
 const module={exports:{}};new Function('require','module','exports',code)(n=>mocks[n],module,module.exports);
 const req=(body={apresentacao:' Minha experiência ',revisao:REV,conta_id:'alheia',id:'perfil-alheio',status:'APROVADO',ativo:true})=>new Request('https://hml.invalid/api?conta_id=alheia',{method:'PUT',headers:{origin:'https://hml.invalid'},body:JSON.stringify(body)});
 return {route:module.exports,req,calls};
}
test('WC35 gate e identidade profissional obrigatórios antes de consultar/gravar',async()=>{
 for(const [settings,expected] of [[{enabled:false},503],[{user:null},401],[{user:{id:'c',papel:'CLIENTE'}},403]]){
  const s=setup(settings);assert.equal((await s.route.GET(s.req())).status,expected);assert.equal((await s.route.PUT(s.req())).status,expected);assert.equal(s.calls.length,0);
 }
});
test('WC35 consulta e gravação usam exclusivamente a conta da sessão',async()=>{
 const s=setup();const r=await s.route.PUT(s.req());assert.equal(r.status,200);assert.deepEqual(s.calls,[['PUT','conta-sessao','Minha experiência',REV]]);
 assert.equal(r.headers.get('cache-control'),'private, no-store');assert.equal((await s.route.GET(s.req())).status,200);assert.deepEqual(s.calls[1],['GET','conta-sessao']);
});
test('WC35 valida revisão, tamanho, tipo e controles',async()=>{
 for(const body of [{apresentacao:'x',revisao:'inválida'},{apresentacao:'x'.repeat(2001),revisao:REV},{apresentacao:5,revisao:REV},{apresentacao:'x\u0000y',revisao:REV},null]){
  const s=setup();assert.equal((await s.route.PUT(s.req(body))).status,400);assert.equal(s.calls.length,0);
 }
});
test('WC35 permite limpar texto sem alterar status ou identidade',async()=>{
 const s=setup();assert.equal((await s.route.PUT(s.req({apresentacao:'  ',revisao:REV}))).status,200);assert.deepEqual(s.calls,[['PUT','conta-sessao','',REV]]);
});
test('WC35 ausência e edição concorrente têm respostas próprias',async()=>{
 for(const [status,expected] of [['ausente',404],['conflito',409]]){
 const s=setup({status});assert.equal((await s.route.PUT(s.req())).status,expected);if(status==='ausente')assert.equal((await s.route.GET(s.req())).status,404);}
});
test('WC35 falha interna não expõe dados privados',async()=>{
 const s=setup({error:new Error('CONEXAO_PRIVADA')});const r=await s.route.PUT(s.req());assert.equal(r.status,503);assert.ok(!(await r.text()).includes('CONEXAO_PRIVADA'));
});

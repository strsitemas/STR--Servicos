import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import ts from 'typescript';
const A='10000000-0000-0000-0000-000000000001', P='20000000-0000-0000-0000-000000000001';
function setup({enabled=true,user={id:A,papel:'CLIENTE',email_confirmado:true},permitido=true,profissionais=[{id:P,nome:'Profissional Fictícia'}],error=null}={}) {
 const calls=[];const mocks={
 '@/lib/wizard/session':{sessao:async()=>user},
 '@/lib/wizard/security':{jsonError:(status,erro)=>Response.json({erro},{status,headers:{'Cache-Control':'no-store'}})},
 '@/lib/wizard/perfil':{vinculosHabilitados:()=>enabled},
 '@/lib/wizard/profissionais':{profissionaisElegiveis:async(...args)=>{calls.push(args);if(error)throw error;return {permitido,profissionais};}}};
 const source=ts.transpileModule(readFileSync('src/app/api/wizard/profissionais/route.ts','utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText;
 const module={exports:{}};new Function('require','module','exports',source)(name=>mocks[name],module,module.exports);
 return {get:query=>module.exports.GET(new Request('https://hml.example.invalid/api/wizard/profissionais'+(query||''))),calls};
}
test('WC31 gate e sessão bloqueiam antes da consulta',async()=>{
 for(const [settings,status] of [[{enabled:false},503],[{user:null},401],[{user:{id:A,papel:'PROFISSIONAL',email_confirmado:true}},403],[{user:{id:A,papel:'CLIENTE',email_confirmado:false}},403]]){
 const s=setup(settings);assert.equal((await s.get()).status,status);assert.deepEqual(s.calls,[]);}
});
test('WC31 cadastro inexistente, inativo ou revogado bloqueia lista e seleção',async()=>{
 const s=setup({permitido:false});for(const q of ['', '?id='+P])assert.equal((await s.get(q)).status,403);
});
test('WC31 identidade da URL não substitui sessão; resultados privados',async()=>{
 const s=setup();const r=await s.get('?conta_id=outra&papel=ADMIN');assert.equal(r.status,200);assert.deepEqual(s.calls,[[A,null,null]]);
 assert.equal(r.headers.get('cache-control'),'private, no-store');assert.equal((await r.json()).profissionais[0].id,P);
});
test('WC31 identificadores inválidos, duplicados ou ambíguos não alcançam SQL',async()=>{
 for(const q of ['?id=','?id=conta','?cursor=abc','?id='+P+'&id='+P,'?cursor='+P+'&cursor='+P,'?id='+P+'&cursor='+P]){
 const s=setup();assert.equal((await s.get(q)).status,400);assert.equal(s.calls.length,0);}
});
test('WC31 paginação vinte por página e vazio explícito',async()=>{
 const profissionais=Array.from({length:21},(_,i)=>({id:`20000000-0000-0000-0000-${String(i).padStart(12,'0')}`}));
 const s=setup({profissionais});const j=await(await s.get('?cursor='+P)).json();assert.equal(j.profissionais.length,20);assert.equal(j.proximoCursor,profissionais[19].id);assert.deepEqual(s.calls,[[A,null,P]]);
 assert.deepEqual(await(await setup({profissionais:[]}).get()).json(),{profissionais:[],proximoCursor:null});
});
test('WC31 seleção reconsulta perfil canônico e ausente retorna 404',async()=>{
 const s=setup();const r=await s.get('?id='+P);assert.equal(r.status,200);assert.deepEqual(s.calls,[[A,P,null]]);assert.equal((await r.json()).profissional.id,P);
 assert.equal((await setup({profissionais:[]}).get('?id='+P)).status,404);
});
test('WC31 falha interna não revela dados privados',async()=>{
 const r=await setup({error:new Error('DSN_PRIVADO')}).get();assert.equal(r.status,503);assert.ok(!(await r.text()).includes('DSN_PRIVADO'));
});

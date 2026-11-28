import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import ts from 'typescript';
function setup({ enabled=true, user={ id:'conta-A',papel:'CLIENTE',email_confirmado:true }, perfil={ id:'perfil-A',nome:'Fictício',ativo:true }, error=null }={}) {
  const calls=[];
  const service={ vinculosHabilitados:()=>enabled,
    consultarPerfil:async conta=>{calls.push(['GET',conta]);if(error)throw error;return perfil;},
    vincularPerfil:async conta=>{calls.push(['POST',conta]);if(error)throw error;return perfil;} };
  const mocks={ '@/lib/wizard/session':{sessao:async()=>user}, '@/lib/wizard/security':{jsonError:(status,erro)=>Response.json({erro},{status})}, '@/lib/wizard/perfil':service };
  const source=ts.transpileModule(readFileSync('src/app/api/wizard/perfil/route.ts','utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText;
  const module={exports:{}};
  new Function('require','module','exports',source)(name=>mocks[name],module,module.exports);
  return {route:module.exports,calls};
}
const request=()=>new Request('https://hml.example.invalid/api/wizard/perfil?conta_id=outra-conta',{method:'POST',body:JSON.stringify({id:'outra-conta',papel:'PROFISSIONAL',status:'APROVADO'})});
test('WC29: funcionalidade desativada não chama vínculo',async()=>{
  const {route,calls}=setup({enabled:false});assert.equal((await route.POST(request())).status,503);assert.deepEqual(calls,[]);
});
test('WC29: sessão obrigatória e papel permitido',async()=>{
  for(const user of [null,{id:'x',papel:'ADMIN',email_confirmado:true}]){
    const {route,calls}=setup({user});assert.equal((await route.POST(request())).status,user?403:401);assert.deepEqual(calls,[]);
  }
});
test('WC29: cliente sem confirmação não cria perfil',async()=>{
  const {route,calls}=setup({user:{id:'x',papel:'CLIENTE',email_confirmado:false}});assert.equal((await route.POST(request())).status,403);assert.deepEqual(calls,[]);
});
test('WC29: corpo e URL não escolhem identidade ou papel',async()=>{
  const {route,calls}=setup();const response=await route.POST(request());assert.equal(response.status,200);
  assert.deepEqual(calls,[['POST',{id:'conta-A',papel:'CLIENTE',email_confirmado:true}]]);
  assert.equal(response.headers.get('cache-control'),'private, no-store');
});
test('WC29: consulta usa somente a conta da sessão',async()=>{
  const {route,calls}=setup();assert.equal((await route.GET(request())).status,200);assert.equal(calls[0][1].id,'conta-A');
});
test('WC29: profissional não confirmado pode vincular perfil pendente',async()=>{
  const {route}=setup({user:{id:'p',papel:'PROFISSIONAL',email_confirmado:false},perfil:{id:'perfil-p',status_validacao:'PENDENTE',ativo:false}});
  const r=await route.POST(request());assert.equal(r.status,200);assert.equal((await r.json()).perfil.ativo,false);
});
test('WC29: falta de perfil e conflito têm respostas próprias',async()=>{
  const {route}=setup({perfil:null});assert.equal((await route.GET(request())).status,404);assert.equal((await route.POST(request())).status,409);
  const conflict=setup({error:{code:'23505',message:'DADO PRIVADO'}});const r=await conflict.route.POST(request());assert.equal(r.status,409);assert.ok(!(await r.text()).includes('DADO PRIVADO'));
});
test('WC29: falha de banco não divulga conteúdo da exceção',async()=>{
  const {route}=setup({error:new Error('SEGREDO_FICTICIO')});const r=await route.POST(request());assert.equal(r.status,503);assert.ok(!(await r.text()).includes('SEGREDO_FICTICIO'));
});

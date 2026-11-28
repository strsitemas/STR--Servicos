import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';import ts from 'typescript';
function load(path,mocks){const code=ts.transpileModule(readFileSync(path,'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText;const m={exports:{}};new Function('require','module','exports',code)(n=>mocks[n],m,m.exports);return m.exports;}
test('WC32 destinos internos permitidos; URLs externas e caminhos arbitrários recusados',()=>{
 const {destinoSeguro}=load('src/lib/wizard/navegacao.ts',{});
 for(const next of ['https://evil.invalid','//evil.invalid','/admin','/contratar?x=1','javascript:alert(1)'])assert.equal(destinoSeguro('?next='+encodeURIComponent(next)),'/wizard/conta');
 assert.equal(destinoSeguro('?next=/contratar'),'/contratar');
});
test('WC32 catálogo sem sessão retorna somente serviços ativos; nenhuma informação profissional',async()=>{
 const calls=[];const route=load('src/app/api/catalogo/route.ts',{'@/lib/wizard/database':{bancoWizard:()=>async(parts,...args)=>{calls.push(parts.join('?'));return[{id:'s',nome:'Limpeza',descricao:null}];}}});
 const r=await route.GET();assert.equal(r.status,200);assert.deepEqual(await r.json(),{servicos:[{id:'s',nome:'Limpeza',descricao:null}],profissionais:[]});assert.equal(calls.length,1);assert.match(calls[0],/ativo = TRUE/);
});
test('WC32 catálogo fora de HML falha fechado sem divulgar conexão',async()=>{
 for(const value of [()=>null,()=>async()=>{throw new Error('DADO_PRIVADO')}]){
 const route=load('src/app/api/catalogo/route.ts',{'@/lib/wizard/database':{bancoWizard:value}});const r=await route.GET();assert.equal(r.status,503);assert.ok(!(await r.text()).includes('DADO_PRIVADO'));}
});
test('WC32 filtro de serviço validado e identidade sempre vem da sessão',async()=>{
 const id='30000000-0000-0000-0000-000000000001',calls=[];
 const route=load('src/app/api/wizard/profissionais/route.ts',{
 '@/lib/wizard/session':{sessao:async()=>({id:'conta-sessao',papel:'CLIENTE',email_confirmado:true})},
 '@/lib/wizard/perfil':{vinculosHabilitados:()=>true},'@/lib/wizard/security':{jsonError:(status,erro)=>Response.json({erro},{status})},
 '@/lib/wizard/profissionais':{profissionaisElegiveis:async(...args)=>{calls.push(args);return{permitido:true,profissionais:[]};}}});
 assert.equal((await route.GET(new Request('https://hml.invalid/api?servico='+id+'&conta_id=outra'))).status,200);assert.deepEqual(calls,[['conta-sessao',null,null,id]]);
 for(const q of ['?servico=abc','?servico='+id+'&servico='+id])assert.equal((await route.GET(new Request('https://hml.invalid/api'+q))).status,400);
 assert.equal(calls.length,1);
});
test('WC32 serviço oferecido só pode ser configurado pela identidade profissional da sessão',async()=>{
 const calls=[],service='30000000-0000-0000-0000-000000000001';let user={id:'pro-sessao',papel:'PROFISSIONAL'};
 const route=load('src/app/api/wizard/meus-servicos/route.ts',{
 '@/lib/wizard/session':{sessao:async()=>user},'@/lib/wizard/perfil':{vinculosHabilitados:()=>true},
 '@/lib/wizard/navegacao':{UUID_PERFIL:/^[0-9a-f-]{36}$/},
 '@/lib/wizard/security':{jsonError:(status,erro)=>Response.json({erro},{status}),lerJson:async r=>r.json()},
 '@/lib/wizard/meus-servicos':{meusServicos:async()=>({vinculado:true,servicos:[]}),definirMeuServico:async(...a)=>{calls.push(a);return true;}}});
 const req=()=>new Request('https://hml.invalid/api',{method:'POST',body:JSON.stringify({servico_id:service,selecionado:true,conta_id:'alheia',profissional_id:'alheio',status:'APROVADO'})});
 assert.equal((await route.POST(req())).status,200);assert.deepEqual(calls,[['pro-sessao',service,true]]);
 user={id:'cliente',papel:'CLIENTE'};assert.equal((await route.POST(req())).status,403);user=null;assert.equal((await route.POST(req())).status,401);assert.equal(calls.length,1);
});

import {test} from 'node:test';import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';import {createRequire} from 'node:module';
const require=createRequire(import.meta.url),ts=require('typescript'),crypto=require('node:crypto');
function load(path,mocks){const m={exports:{}};const code=ts.transpileModule(readFileSync(path,'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText;new Function('require','module','exports',code)(name=>{if(!(name in mocks))throw Error(name);return mocks[name];},m,m.exports);return m.exports;}
const security={jsonError:(status,erro)=>Response.json({erro},{status})};
const ds=load('src/lib/wizard/dossie-seguranca.ts',{'node:crypto':crypto,'./session':{sessao:async()=>null},'./perfil':{vinculosHabilitados:()=>true},'./database':{bancoWizard:()=>null},'./security':{sha256:s=>crypto.createHash('sha256').update(s).digest('hex')}});
test('WC35 cifra autenticada isola contas e rejeita adulteração e chave incorreta',()=>{
 process.env.STR_DOCUMENTS_ENCRYPTION_KEY='ab'.repeat(32);const original=Buffer.from('Documento privado fixture'),sealed=ds.cifrar(original,'anexo:A:FOTO');
 assert.deepEqual(ds.decifrar(sealed,'anexo:A:FOTO'),original);assert.ok(!sealed.includes('Documento'));assert.throws(()=>ds.decifrar(sealed,'anexo:B:FOTO'));
 const changed=Buffer.from(sealed,'base64');changed[20]^=1;assert.throws(()=>ds.decifrar(changed.toString('base64'),'anexo:A:FOTO'));
 process.env.STR_DOCUMENTS_ENCRYPTION_KEY='cd'.repeat(32);assert.throws(()=>ds.decifrar(sealed,'anexo:A:FOTO'));
});
test('WC35 origem obrigatória e leitura de corpo limitada por streaming',async()=>{
 process.env.STR_PUBLIC_BASE_URL='https://hml.invalid';assert.equal(ds.mesmaOrigem(new Request('https://hml.invalid/api',{headers:{origin:'https://evil.invalid'}})),false);assert.equal(ds.mesmaOrigem(new Request('https://hml.invalid/api')),false);assert.equal(ds.mesmaOrigem(new Request('https://hml.invalid/api',{headers:{origin:'https://hml.invalid'}})),true);
 await assert.rejects(ds.corpoLimitado(new Request('https://hml.invalid',{method:'POST',body:'0123456789'}),5));
});
test('WC35 anexos não aceitam HTML, SVG, PDF como foto nem tamanho acima do limite',()=>{
 assert.equal(ds.tipoArquivo(Buffer.from('<svg><script>fixture</script></svg>'),'FOTO'),null);
 const pdf=Buffer.from('%PDF-1.4 fixture\n%%EOF');assert.equal(ds.tipoArquivo(pdf,'FOTO'),null);assert.equal(ds.tipoArquivo(pdf,'ANTECEDENTES').mime,'application/pdf');assert.equal(ds.tipoArquivo(Buffer.alloc(1048577),'ANTECEDENTES'),null);
});
test('WC35 ficha exige campos próprios, aviso de privacidade e data válida',()=>{
 const d=load('src/lib/wizard/dossie.ts',{'./database':{bancoWizard:()=>null},'./dossie-seguranca':ds,'./security':{sha256:()=>''}});
 const base={nomeCompleto:'Pessoa fictícia',telefone:'11999990000',nascimento:'1980-01-02',cidade:'Salto',uf:'SP',cep:'13320000',endereco:'Rua fixture, 1',bairro:'Fixture',regioes:'Salto',experiencia:'Experiência fictícia',qualificacoes:'',privacidade:true,conta_id:'outra-conta',status:'APROVADO'};
 const safe=d.validarFicha(base);assert.ok(!('conta_id' in safe));assert.ok(!('status' in safe));assert.equal(safe.avisoVersao,'STR-CANDIDATURA-1');
 for(const invalid of [{privacidade:false},{nascimento:'1980-02-31'},{nascimento:'2020-01-02'},{telefone:'1'},{uf:'ZZ'}])assert.throws(()=>d.validarFicha({...base,...invalid}));
});
test('WC35 candidato é identificado pela sessão; cliente e visitante não chegam ao serviço',async()=>{
 let account=null,calls=0,last='';
 class Recusa extends Error{};
 const route=load('src/app/api/wizard/dossie/route.ts',{'@/lib/wizard/session':{sessao:async()=>account},'@/lib/wizard/security':security,'@/lib/wizard/dossie-seguranca':{...ds,habilitado:()=>true},'@/lib/wizard/dossie':{Recusa,consultarDossie:async id=>{last=id;calls++;return {dados:null};}}});
 assert.equal((await route.GET(new Request('https://hml.invalid/api'))).status,401);account={id:'cliente',papel:'CLIENTE'};assert.equal((await route.GET(new Request('https://hml.invalid/api'))).status,403);assert.equal(calls,0);
 account={id:'profissional-A',papel:'PROFISSIONAL'};assert.equal((await route.GET(new Request('https://hml.invalid/api?conta=profissional-B'))).status,200);assert.equal(last,'profissional-A');
});
test('WC35 painel exige autorização individual antes de listar ou decidir',async()=>{
 let calls=0;const route=load('src/app/api/wizard/str/route.ts',{'@/lib/wizard/security':security,'@/lib/wizard/dossie-seguranca':{...ds,habilitado:()=>true,administrador:async()=>null},'@/lib/wizard/dossie':{Recusa:class extends Error{},listarCandidatos:async()=>{calls++;}},'@/lib/wizard/navegacao':{UUID_PERFIL:/^[0-9a-f-]{36}$/}});
 for(const method of ['GET','PATCH'])assert.equal((await route[method](new Request('https://hml.invalid/api',{method}))).status,403);assert.equal(calls,0);
});

test('WC35 administração nova exige confirmação e troca da senha inicial; revogação é imediata',async()=>{
 process.env.STR_DOCUMENTS_ENCRYPTION_KEY='ab'.repeat(32);let confirmed=false,rows=[{senha_inicial_hash:crypto.createHash('sha256').update('initial-disabled').digest('hex'),senha_hash:'initial-disabled'}];
 const guard=load('src/lib/wizard/dossie-seguranca.ts',{'node:crypto':crypto,'./session':{sessao:async()=>({id:'admin-fixture',email_confirmado:confirmed})},'./perfil':{vinculosHabilitados:()=>true},'./database':{bancoWizard:()=>async()=>rows},'./security':{sha256:s=>crypto.createHash('sha256').update(s).digest('hex')}});
 const req=new Request('https://hml.invalid');assert.equal(await guard.administrador(req),null);confirmed=true;assert.equal(await guard.administrador(req),null);
 rows[0].senha_hash='changed-through-recovery';assert.equal((await guard.administrador(req)).id,'admin-fixture');rows=[];assert.equal(await guard.administrador(req),null);
});

import test from 'node:test';import assert from 'node:assert/strict';import ts from 'typescript';import {readFileSync} from 'node:fs';
const m={exports:{}};new Function('module','exports',ts.transpileModule(readFileSync('src/lib/wizard/fila-avaliacao.ts','utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText)(m,m.exports);
const {FilaAvaliacao,pendenciasAprovacao}=m.exports,turn=()=>new Promise(r=>setImmediate(r));
test('WC36 um clique executa somente a ação do documento selecionado',async()=>{
 const calls=[],states=[];let release;const fila=new FilaAvaliacao(async a=>{calls.push(a);await new Promise(r=>release=r);},s=>states.push(s),()=>assert.fail());
 assert.equal(fila.adicionar({acao:'ACEITAR_ANEXO',tipo:'FOTO',nota:''}),true);assert.equal(fila.adicionar({acao:'ACEITAR_ANEXO',tipo:'FOTO',nota:''}),false);
 assert.deepEqual(calls,[{acao:'ACEITAR_ANEXO',tipo:'FOTO',nota:''}]);assert.equal(states.at(-1).ativa,'FOTO');assert.deepEqual(states.at(-1).pendentes,['FOTO']);release();await turn();assert.equal(states.at(-1).ativa,null);
});
test('WC36 dois cliques em documentos diferentes são serializados com a revisão mais recente',async()=>{
 const calls=[];let release,revision=7;const fila=new FilaAvaliacao(async a=>{calls.push({tipo:a.tipo,revisao:revision});if(a.tipo==='FOTO')await new Promise(r=>release=r);revision++;},()=>{},()=>assert.fail());
 fila.adicionar({acao:'ACEITAR_ANEXO',tipo:'FOTO',nota:''});fila.adicionar({acao:'ACEITAR_ANEXO',tipo:'ANTECEDENTES',nota:''});assert.equal(calls.length,1);release();await turn();assert.deepEqual(calls,[{tipo:'FOTO',revisao:7},{tipo:'ANTECEDENTES',revisao:8}]);
});
test('WC36 erro cancela as ações ainda não enviadas e exige consulta antes de retomar',async()=>{
 const calls=[],states=[];let reject;const errors=[];const fila=new FilaAvaliacao(async a=>{calls.push(a.tipo);await new Promise((_,r)=>reject=r);},s=>states.push(s),e=>errors.push(e));
 fila.adicionar({acao:'ACEITAR_ANEXO',tipo:'FOTO',nota:''});fila.adicionar({acao:'ACEITAR_ANEXO',tipo:'ANTECEDENTES',nota:''});reject(Error('conflito'));await turn();assert.deepEqual(calls,['FOTO']);assert.equal(errors.length,1);assert.equal(states.at(-1).bloqueada,true);assert.equal(fila.adicionar({acao:'ACEITAR_ANEXO',tipo:'ANTECEDENTES',nota:''}),false);assert.equal(fila.reiniciar(),true);
});
test('WC36 decisão final não é enviada enquanto há conferência em andamento',async()=>{
 let release,calls=0;const fila=new FilaAvaliacao(async()=>{calls++;await new Promise(r=>release=r);},()=>{},()=>assert.fail());fila.adicionar({acao:'ACEITAR_ANEXO',tipo:'FOTO',nota:''});assert.equal(fila.adicionar({acao:'APROVADO',nota:'Conferido'}),false);assert.equal(calls,1);release();await turn();
});
test('WC36 pendências identificam exatamente o anexo faltante e o motivo obrigatório',()=>{
 const d={etapa:'ENVIADO',dados:{},anexos:['FOTO','IDENTIDADE_FRENTE','IDENTIDADE_VERSO','ANTECEDENTES'].map(tipo=>({tipo,verificacao:tipo==='ANTECEDENTES'?'PENDENTE':'ACEITO'}))};assert.deepEqual(pendenciasAprovacao(d,'Conferido'),['Certidão de antecedentes: ainda não conferido.']);d.anexos[3].verificacao='ACEITO';assert.deepEqual(pendenciasAprovacao(d,''),['Preencha o motivo da decisão abaixo.']);assert.deepEqual(pendenciasAprovacao(d,'Conferido'),[]);
});

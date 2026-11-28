import test from 'node:test';import assert from 'node:assert/strict';import ts from 'typescript';import {readFileSync} from 'node:fs';
const m={exports:{}};new Function('module','exports',ts.transpileModule(readFileSync('src/lib/wizard/fila-avaliacao.ts','utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText)(m,m.exports);
const {FilaAvaliacao,ErroAvaliacao}=m.exports,turn=()=>new Promise(r=>setImmediate(r));
test('WC37 consulta atualizada cancela fila sem reenviar e permite novo clique explícito',async()=>{
 const calls=[],states=[];let rejeitar;let falhar=true;
 const f=new FilaAvaliacao(async a=>{calls.push(a.tipo);if(falhar)await new Promise((_,r)=>rejeitar=r);},s=>states.push(s),()=>{});
 f.adicionar({acao:'ACEITAR_ANEXO',tipo:'ANTECEDENTES',nota:''});f.adicionar({acao:'ACEITAR_ANEXO',tipo:'FOTO',nota:''});rejeitar(new ErroAvaliacao('Baixe a versão atual',true));await turn();
 assert.deepEqual(calls,['ANTECEDENTES']);assert.equal(states.at(-1).bloqueada,false);assert.deepEqual(states.at(-1).pendentes,[]);falhar=false;f.adicionar({acao:'ACEITAR_ANEXO',tipo:'ANTECEDENTES',nota:''});await turn();assert.deepEqual(calls,['ANTECEDENTES','ANTECEDENTES']);
});
test('WC37 leitura não confirmada mantém a proteção contra repetir mutação incerta',async()=>{
 let calls=0;const states=[];const f=new FilaAvaliacao(async()=>{calls++;throw new ErroAvaliacao('Sem conexão',false);},s=>states.push(s),()=>{});f.adicionar({acao:'ACEITAR_ANEXO',tipo:'ANTECEDENTES',nota:''});await turn();assert.equal(states.at(-1).bloqueada,true);assert.equal(f.adicionar({acao:'ACEITAR_ANEXO',tipo:'ANTECEDENTES',nota:''}),false);assert.equal(calls,1);
});

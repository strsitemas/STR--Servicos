import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHmac} from 'node:crypto';
import {assinatura,configuracaoStripe} from '../../src/lib/wizard/pagamentos.ts';
test('assinatura autentica e impede adulteracao ou replay antigo',()=>{
 const raw='{}',secret='whsec_fixture',ts=123456;
 const sig=createHmac('sha256',secret).update(`${ts}.${raw}`).digest('hex');
 const header=`t=${ts},v1=${sig}`;
 assert.equal(assinatura(raw,header,secret,ts),true);
 assert.equal(assinatura('[]',header,secret,ts),false);
 assert.equal(assinatura(raw,header,secret,ts+301),false);
 assert.equal(assinatura(raw,'',secret,ts),false);
});
test('gate bloqueia ambiente de producao',()=>{
 const old=process.env.VERCEL_ENV;try{process.env.VERCEL_ENV='production';assert.equal(configuracaoStripe(),null);}finally{if(old===undefined)delete process.env.VERCEL_ENV;else process.env.VERCEL_ENV=old;}
});

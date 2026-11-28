import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read = (p) => readFileSync(`${process.cwd()}/${p}`, 'utf8');

test('WC-M03B: tabela transacional com índice de conflito', () => {
  const sql = read('db/migrations/20261127_wc_004_antiabuso.sql');
  assert.match(sql, /PRIMARY KEY \(chave_hash, janela\)/);
  assert.match(sql, /BEGIN;/);
  assert.match(sql, /COMMIT;/);
});
test('WC-M03B: HMAC, janela, resposta 429 e falha fechada', () => {
  const src = read('src/lib/wizard/rate-limit.ts');
  for (const p of ['createHmac','STR_RATE_LIMIT_SECRET','STR_RATE_LIMIT_ENABLED',
    'VERCEL_ENV','ON CONFLICT','429','503','x-vercel-forwarded-for']) assert.ok(src.includes(p), p);
});
test('WC-M03B: rate limit conectado em quatro rotas', () => {
  for (const p of ['cadastrar','entrar','solicitar-confirmacao','solicitar-recuperacao']) {
    const src = read(`src/app/api/wizard/${p}/route.ts`);
    assert.match(src, /limitarTentativas\(/, p);
  }
});
test('WC-M03B: e-mail exige rate limit ativado', () => {
  const src = read('src/lib/wizard/email-workflow.ts');
  assert.match(src, /STR_RATE_LIMIT_ENABLED/);
  assert.match(src, /STR_RATE_LIMIT_SECRET/);
});

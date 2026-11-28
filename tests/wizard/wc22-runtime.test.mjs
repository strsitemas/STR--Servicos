import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import ts from 'typescript';
const nativeRequire = createRequire(import.meta.url);
function load(path, mocks) {
  const source = ts.transpileModule(readFileSync(path, 'utf8'), { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText;
  const module = { exports: {} };
  new Function('require', 'module', 'exports', source)(name => name in mocks ? mocks[name] : nativeRequire(name), module, module.exports);
  return module.exports;
}
const env = { VERCEL_ENV: 'preview', STR_EMAIL_WORKFLOWS_ENABLED: 'true', STR_EMAIL_ANTIABUSE_READY: 'true', STR_RATE_LIMIT_ENABLED: 'true', STR_RATE_LIMIT_SECRET: 'x'.repeat(32), RESEND_API_KEY: 'ficticio', STR_EMAIL_FROM: 'teste@example.invalid', STR_PUBLIC_BASE_URL: 'https://ficticio.vercel.app' };
const original = { ...process.env };
const originalFetch = globalThis.fetch;
test.afterEach(() => { process.env = { ...original }; globalThis.fetch = originalFetch; });
function workflow(sql) { process.env = { ...original, ...env }; return load('src/lib/wizard/email-workflow.ts', { './database': { bancoWizard: () => sql } }); }
test('gate exige Preview, base HTTPS válida, segredo e provedor', () => {
  const w = workflow(null); assert.equal(w.emailHabilitado(), true);
  for (const [key, value] of [['VERCEL_ENV','production'], ['STR_PUBLIC_BASE_URL','http://ficticio.vercel.app'], ['STR_PUBLIC_BASE_URL','https://ficticio.vercel.app.evil.invalid'], ['STR_RATE_LIMIT_SECRET','curto'], ['RESEND_API_KEY',''], ['STR_EMAIL_ANTIABUSE_READY','false']]) {
    process.env = { ...original, ...env, [key]: value }; assert.equal(w.emailHabilitado(), false, key);
  }
});
test('Resend recebe token em link; banco recebe somente hash e falha remove pendência', async () => {
  const queries = []; let enviado;
  const w = workflow(async (parts, ...args) => { queries.push({ sql: parts.join('?'), args }); return queries.length === 1 ? [{ token_hash: 'hash' }] : []; });
  globalThis.fetch = async (url, init) => { assert.equal(url, 'https://api.resend.com/emails'); enviado = JSON.parse(init.body); return { ok: false }; };
  assert.equal(await w.solicitarToken('ficticio', 'REDEFINIR_SENHA', 'teste@example.invalid'), false);
  const token = new URL(enviado.text.split('acesse: ')[1]).searchParams.get('token');
  assert.match(token, /^[a-f0-9]{64}$/);
  assert.ok(queries[0].args.includes(w.hashToken(token)));
  assert.ok(!queries[0].args.includes(token));
  assert.match(queries[1].sql, /DELETE FROM/);
});
test('token pendente não provoca reenvio', async () => {
  const w = workflow(async () => []); globalThis.fetch = async () => { throw new Error('não deve chamar'); };
  assert.equal(await w.solicitarToken('ficticio', 'CONFIRMAR_EMAIL', 'teste@example.invalid'), true);
});
test('antiabuso bloqueia limite, configuração inválida e falha de banco', async () => {
  process.env = { ...original, ...env };
  const error = (status, erro) => Response.json({ erro }, { status });
  let totals = [{ ip_total: 1, conta_total: 1 }];
  const r = load('src/lib/wizard/rate-limit.ts', { './database': { bancoWizard: () => async () => { if (totals === null) throw new Error('ficticio'); return totals; } }, './security': { jsonError: error } });
  const req = new Request('https://ficticio.vercel.app', { headers: { 'x-vercel-forwarded-for': '192.0.2.1' } });
  assert.equal(await r.limitarTentativas(req, 'RECUPERACAO', 'ficticio'), null);
  totals = [{ ip_total: 1, conta_total: 6 }];
  assert.equal((await r.limitarTentativas(req, 'RECUPERACAO', 'ficticio')).status, 429);
  totals = null;
  assert.equal((await r.limitarTentativas(req, 'LOGIN', 'ficticio')).status, 503);
  assert.equal((await r.limitarTentativas(new Request('https://ficticio.vercel.app'), 'LOGIN', 'ficticio')).status, 503);
});

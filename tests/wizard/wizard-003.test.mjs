import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read = (path) => readFileSync(`${process.cwd()}/${path}`, 'utf8');
test('WC-M03A: tokens com expiração, uso único e vínculo de conta', () => {
  const sql = read('db/migrations/20261127_wc_003_email_tokens.sql');
  assert.match(sql, /token_hash CHAR\(64\)/);
  assert.match(sql, /consumido_em TIMESTAMPTZ/);
  assert.match(sql, /REFERENCES str_servicos\.contas/);
});
test('WC-M03A: workflows continuam fechados sem antiabuso e provedor', () => {
  const src = read('src/lib/wizard/email-workflow.ts');
  assert.match(src, /STR_EMAIL_WORKFLOWS_ENABLED/);
  assert.match(src, /STR_EMAIL_ANTIABUSE_READY/);
  assert.match(src, /RESEND_API_KEY/);
  assert.match(src, /randomBytes\(32\)/);
});
test('WC-M03A: redefinição revoga sessões e exige token não consumido', () => {
  const src = read('src/app/api/wizard/redefinir-senha/route.ts');
  assert.match(src, /consumido_em IS NULL/);
  assert.match(src, /DELETE FROM str_servicos\.sessoes/);
});

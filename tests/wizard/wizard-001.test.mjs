import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
const root = process.cwd();
const read = f => readFileSync(`${root}/${f}`, 'utf8');
test('migração cria contas, sessões, candidatos e auditoria', () => {
  const sql = read('db/migrations/20261124_wc_001_identidade.sql');
  for (const t of ['contas', 'sessoes', 'candidaturas_profissionais', 'auditoria_aprovacoes']) assert.match(sql, new RegExp(`CREATE TABLE IF NOT EXISTS str_servicos\\.${t}`));
});
test('gates de ambiente impedem uso fora da homologação', () => {
  const src = read('src/lib/wizard/database.ts');
  for (const k of ['VERCEL_ENV', 'NEON_BRANCH_ID', 'NEON_BRANCH', 'DATABASE_URL_UNPOOLED']) assert.ok(src.includes(k));
});
test('rotas de cadastro, sessão e administração geradas', () => {
  for (const f of ['cadastrar', 'entrar', 'sair', 'eu', 'profissionais', 'admin/candidaturas']) assert.ok(existsSync(`${root}/src/app/api/wizard/${f}/route.ts`));
});

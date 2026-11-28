import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const read = path => readFileSync(`${process.cwd()}/${path}`, 'utf8');
test('cadastro profissional é uma sentença SQL atômica', () => {
  const src = read('src/app/api/wizard/cadastrar/route.ts');
  assert.match(src, /WITH nova_conta AS\s*\(/);
  assert.match(src, /candidatura AS\s*\(/);
  assert.match(src, /SELECT id FROM candidatura/);
});
test('mudança de status e auditoria são atômicas', () => {
  const src = read('src/app/api/wizard/admin/candidaturas/route.ts');
  assert.match(src, /WITH atualizada AS\s*\(/);
  assert.match(src, /trilha AS\s*\(/);
  assert.match(src, /SELECT candidatura_id FROM trilha/);
});
test('credencial não libera catálogo sem confirmação', () => {
  const src = read('src/app/api/wizard/profissionais/route.ts');
  assert.match(src, /!user\.email_confirmado/);
  const consulta = read('src/lib/wizard/profissionais.ts');
  assert.match(consulta, /ca\.status = 'APROVADO'/);
  assert.match(consulta, /cl\.ativo = TRUE/);
});

import { test, expect } from '@playwright/test';
const token = 'a'.repeat(64);
test('link inválido não envia requisição nem permite confirmação', async ({ page }) => {
  let chamadas = 0;
  await page.route('**/api/wizard/confirmar-email', async r => { chamadas++; await r.fulfill({ json: {} }); });
  await page.goto('/wizard/confirmar-email?token=invalido');
  await expect(page.getByText('Link inválido ou incompleto.', { exact: false })).toBeVisible();
  await expect(page.getByRole('button')).toHaveCount(0);
  expect(chamadas).toBe(0);
  expect(page.url()).not.toContain('token=');
});
test('confirmação requer clique e envia token somente no corpo', async ({ page }) => {
  let chamadas = 0;
  await page.route('**/api/wizard/confirmar-email', async r => {
    chamadas++; expect(r.request().postDataJSON()).toEqual({ token });
    await r.fulfill({ json: { confirmado: true } });
  });
  await page.goto(`/wizard/confirmar-email?token=${token}`);
  await expect(page.getByRole('button', { name: 'Confirmar e-mail' })).toBeVisible();
  expect(chamadas).toBe(0);
  await page.getByRole('button', { name: 'Confirmar e-mail' }).click();
  await expect(page.getByRole('status')).toContainText('E-mail confirmado');
  expect(chamadas).toBe(1);
  expect(page.url()).not.toContain(token);
});
test('recuperação exibe mensagem neutra', async ({ page }) => {
  await page.route('**/api/wizard/solicitar-recuperacao', async r => {
    expect(r.request().postDataJSON()).toEqual({ email: 'ficticio@example.invalid' });
    await r.fulfill({ json: { mensagem: 'Se houver conta elegível, enviaremos instruções' } });
  });
  await page.goto('/wizard/recuperar-senha');
  await page.getByLabel('E-mail', { exact: true }).fill('ficticio@example.invalid');
  await page.getByRole('button', { name: 'Recuperar acesso' }).click();
  await expect(page.getByRole('status')).toContainText('Se houver conta elegível');
});
test('senhas divergentes não enviam pedido; redefinição limpa formulário', async ({ page }) => {
  let chamadas = 0;
  await page.route('**/api/wizard/redefinir-senha', async r => {
    chamadas++; expect(r.request().postDataJSON()).toEqual({ token, senha: 'FicticiaTeste123!' });
    await r.fulfill({ json: { redefinida: true } });
  });
  await page.goto(`/wizard/redefinir-senha?token=${token}`);
  await page.getByLabel('Nova senha', { exact: true }).fill('FicticiaTeste123!');
  await page.getByLabel('Repita a nova senha').fill('OutraSenha123!');
  await page.getByRole('button', { name: 'Redefinir senha' }).click();
  await expect(page.getByRole('status')).toContainText('precisam ser iguais');
  expect(chamadas).toBe(0);
  await page.getByLabel('Repita a nova senha').fill('FicticiaTeste123!');
  await page.getByRole('button', { name: 'Redefinir senha' }).click();
  await expect(page.getByRole('status')).toContainText('Entre novamente');
  await expect(page.getByLabel('Nova senha', { exact: true })).toHaveCount(0);
  expect(chamadas).toBe(1);
});
for (const status of [400, 429, 503]) {
  test(`confirmação trata HTTP ${status}`, async ({ page }) => {
    await page.route('**/api/wizard/confirmar-email', r => r.fulfill({ status, json: { erro: 'Token inválido ou expirado' } }));
    await page.goto(`/wizard/confirmar-email?token=${token}`);
    await page.getByRole('button', { name: 'Confirmar e-mail' }).click();
    await expect(page.getByRole('status')).toContainText(status === 429 ? 'Muitas tentativas' : status === 503 ? 'temporariamente indisponível' : 'Token inválido');
  });
}
test('minha conta permite solicitar confirmação e trata falha de conexão', async ({ page }) => {
  await page.route('**/api/wizard/eu', r => r.fulfill({ json: { conta: { nome: 'Pessoa Fictícia', papel: 'CLIENTE', email_confirmado: false } } }));
  await page.route('**/api/wizard/solicitar-confirmacao', r => r.abort());
  await page.goto('/wizard/conta');
  await page.getByRole('button', { name: 'Enviar confirmação de e-mail' }).click();
  await expect(page.getByRole('status')).toContainText('Não foi possível conectar');
});

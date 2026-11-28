import { test, expect } from '@playwright/test';
async function conta(page: import('@playwright/test').Page, papel: string, confirmado: boolean) {
  await page.route('**/api/wizard/eu', r => r.fulfill({ json: { conta: { nome:'Pessoa Fictícia',papel,email_confirmado:confirmado } } }));
}
test('WC29 cliente completa o próprio cadastro', async ({ page }) => {
  await conta(page,'CLIENTE',true);let criacoes=0;
  await page.route('**/api/wizard/perfil', r => {
    if(r.request().method()==='POST') { criacoes++;return r.fulfill({json:{tipo:'CLIENTE',perfil:{id:'fixture',nome:'Pessoa Fictícia',ativo:true}}}); }
    return r.fulfill({status:404,json:{erro:'Cadastro ainda não vinculado'}});
  });
  await page.goto('/wizard/conta');const area=page.getByRole('region',{name:'Meu cadastro'});
  await area.getByRole('button',{name:'Completar meu cadastro'}).click();
  await expect(area.getByText('Cadastro vinculado à sua conta.')).toBeVisible();
  await expect(area.getByRole('button')).toHaveCount(0);expect(criacoes).toBe(1);
});
test('WC29 cliente sem confirmação não completa o vínculo', async ({ page }) => {
  await conta(page,'CLIENTE',false);
  await page.route('**/api/wizard/perfil',r=>r.fulfill({status:404,json:{erro:'Cadastro ainda não vinculado'}}));
  await page.goto('/wizard/conta');const area=page.getByRole('region',{name:'Meu cadastro'});
  await expect(area.getByRole('button',{name:'Completar meu cadastro'})).toBeDisabled();
  await expect(page.getByRole('button',{name:'Enviar confirmação de e-mail'})).toBeVisible();
});
test('WC29 profissional vinculado pendente continua em análise', async ({ page }) => {
  await conta(page,'PROFISSIONAL',false);
  await page.route('**/api/wizard/perfil',r=>r.fulfill({json:{tipo:'PROFISSIONAL',perfil:{id:'fixture',nome:'Pessoa Fictícia',cidade:'Salto',uf:'SP',ativo:false,status_validacao:'PENDENTE'}}}));
  await page.goto('/wizard/conta');const area=page.getByRole('region',{name:'Meu cadastro'});
  await expect(area).toContainText('Situação: Em análise');
  await expect(area).toContainText('A participação depende da análise da STR');
  await expect(area.getByRole('button')).toHaveCount(0);
});

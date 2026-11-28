import {test,expect} from '@playwright/test';
const REV='a'.repeat(64),NEW='b'.repeat(64);
async function profissional(page:import('@playwright/test').Page){
 await page.route('**/api/wizard/eu',r=>r.fulfill({json:{conta:{nome:'Profissional fictício',papel:'PROFISSIONAL',email_confirmado:true}}}));
 await page.route('**/api/wizard/perfil',r=>r.fulfill({json:{perfil:{id:'perfil-ficticio',nome:'Profissional fictício',ativo:false,status_validacao:'PENDENTE'}}}));
 await page.route('**/api/wizard/meus-servicos',r=>r.fulfill({json:{servicos:[]}}));
}
test('WC35 profissional salva apresentação sem aprovar o próprio cadastro',async({page})=>{
 await profissional(page);let payload:unknown;
 await page.route('**/api/wizard/apresentacao-profissional',r=>{
  if(r.request().method()==='PUT'){payload=r.request().postDataJSON();return r.fulfill({json:{perfil:{id:'p',apresentacao:'Tenho experiência em limpeza e organização.',revisao:NEW}}});}
  return r.fulfill({json:{perfil:{id:'p',apresentacao:'',revisao:REV}}});
 });
 await page.goto('/wizard/conta');const area=page.getByRole('region',{name:'Minha apresentação profissional',exact:true});
 await area.getByLabel('Experiência e apresentação',{exact:true}).fill('Tenho experiência em limpeza e organização.');
 await area.getByRole('button',{name:'Salvar apresentação',exact:true}).click();
 await expect(area.getByText('Apresentação salva. Sua situação na análise da STR não foi alterada.')).toBeVisible();
 expect(payload).toEqual({apresentacao:'Tenho experiência em limpeza e organização.',revisao:REV});
 await expect(page.getByRole('region',{name:'Meu cadastro',exact:true})).toContainText('Cadastro pendente');
});
test('WC35 conflito preserva rascunho e exige escolha antes de substituí-lo',async({page})=>{
 await profissional(page);let saved=false;
 await page.route('**/api/wizard/apresentacao-profissional',r=>{
  if(r.request().method()==='PUT'){saved=true;return r.fulfill({status:409,json:{erro:'A apresentação mudou. Consulte a versão atual antes de salvar novamente'}});}
  return r.fulfill({json:{perfil:{id:'p',apresentacao:saved?'Versão salva em outra aba.':'Texto inicial.',revisao:saved?NEW:REV}}});
 });
 await page.goto('/wizard/conta');const area=page.getByRole('region',{name:'Minha apresentação profissional',exact:true}),campo=area.getByLabel('Experiência e apresentação',{exact:true});
 await campo.fill('Meu rascunho não deve sumir.');await area.getByRole('button',{name:'Salvar apresentação',exact:true}).click();
 await expect(area.getByRole('button',{name:'Salvar apresentação',exact:true})).toBeDisabled();await expect(campo).toHaveValue('Meu rascunho não deve sumir.');
 await area.getByRole('button',{name:'Consultar versão salva',exact:true}).click();await expect(area.getByText('Versão salva em outra aba.',{exact:true})).toBeVisible();await expect(campo).toHaveValue('Meu rascunho não deve sumir.');
 await area.getByRole('button',{name:'Usar versão salva para editar',exact:true}).click();await expect(campo).toHaveValue('Versão salva em outra aba.');await expect(area.getByRole('button',{name:'Salvar apresentação',exact:true})).toBeEnabled();
});
test('WC35 cliente lê declaração como texto, sem interpretar HTML',async({page})=>{
 await page.route('**/api/wizard/profissionais**',r=>r.fulfill({json:{profissionais:[{id:'p',nome:'Profissional fictício',cidade:'Salto',uf:'SP',especialidade:'Limpeza',apresentacao:'Experiência declarada <b>sem HTML</b>.'}],proximoCursor:null}}));
 await page.goto('/wizard/profissionais');await page.getByText('Experiência e apresentação',{exact:true}).click();
 const detalhes=page.locator('main details');await expect(detalhes).toContainText('Experiência declarada <b>sem HTML</b>.');await expect(detalhes.locator('b')).toHaveCount(0);await expect(detalhes).toContainText('Informações declaradas pelo profissional.');
});

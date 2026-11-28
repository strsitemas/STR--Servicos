import {test,expect} from '@playwright/test';
const service='30000000-0000-0000-0000-000000000001';
async function catalogo(page:import('@playwright/test').Page){
 await page.route('**/api/catalogo',r=>r.fulfill({json:{servicos:[{id:service,nome:'Limpeza de teste',descricao:'Serviço fictício do teste visual'}],profissionais:[]}}));
 await page.route('**/api/wizard/eu',r=>r.fulfill({status:401,json:{erro:'Sessão necessária'}}));
}
test('WC33 desktop: imagem carrega, navegação pública e escolha de serviço preservadas',async({page})=>{
 await catalogo(page);await page.setViewportSize({width:1366,height:900});await page.goto('/');
 await expect(page.getByRole('heading',{level:1})).toContainText('Sua casa bem cuidada.');
 const imagem=page.getByRole('img',{name:/Imagem ilustrativa de uma profissional/});
 await expect(imagem).toBeVisible();await expect.poll(()=>imagem.evaluate((img:HTMLImageElement)=>img.complete&&img.naturalWidth>0),{timeout:20000}).toBe(true);
 await page.getByRole('link',{name:'Conhecer os serviços',exact:true}).click();await expect(page).toHaveURL(/\/servicos$/);
 await page.getByRole('link',{name:'Escolher Limpeza de teste',exact:true}).click();await expect(page.getByLabel('Serviço',{exact:true})).toHaveValue(service);
 await expect(page.getByRole('link',{name:'Criar conta de cliente',exact:true})).toBeVisible();
});
for(const width of [390,320]){
 test('WC33 mobile '+width+': menu acessível e página sem rolagem horizontal',async({page})=>{
  await catalogo(page);await page.setViewportSize({width,height:844});await page.goto('/');
  await expect(page.getByRole('heading',{level:1})).toBeVisible();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
  await page.locator('summary[aria-label="Abrir menu de navegação"]').click();
  const nav=page.getByRole('navigation',{name:'Navegação principal'});
  await nav.getByRole('link',{name:'Quero contratar',exact:true}).click();await expect(page).toHaveURL(/\/contratar$/);
  await expect(page.getByRole('link',{name:'Criar conta de cliente',exact:true})).toBeVisible();
 });
}
test('WC33 respeita redução de movimento e mantém acesso ao cadastro profissional',async({page})=>{
 await page.emulateMedia({reducedMotion:'reduce'});await page.goto('/');
 expect(await page.locator('.str-hero-copy').evaluate(e=>getComputedStyle(e).animationName)).toBe('none');
 await page.getByRole('link',{name:'Quero trabalhar com a STR',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Cadastro de profissional',exact:true})).toBeVisible();
});

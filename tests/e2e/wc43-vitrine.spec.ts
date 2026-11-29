import {test,expect} from '@playwright/test';
for(const item of [{url:'/contratar',cta:'Escolher meu serviço',heading:'Uma casa bem cuidada.',control:'Serviço'},{url:'/wizard/profissional',cta:'Quero me cadastrar',heading:'Seu talento merece',control:'Nome'}]){
 test('WC43 vitrine responsiva '+item.url,async({page})=>{
  await page.route('**/api/**',r=>{if(r.request().method()!=='GET')return r.abort();if(r.request().url().includes('/api/catalogo'))return r.fulfill({json:{servicos:[{id:'22222222-2222-4222-8222-222222222222',nome:'Limpeza'}]}});return r.fulfill({status:401,json:{}});});
  for(const width of [390,1280]){await page.setViewportSize({width,height:900});await page.goto(item.url);await expect(page.getByRole('heading',{name:new RegExp(item.heading)})).toBeVisible();await page.getByRole('link',{name:item.cta,exact:true}).click();await expect(page.getByLabel(item.control,{exact:true})).toBeVisible();await expect(page.getByRole('heading',{name:'Como funciona'})).toBeVisible();expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1)).toBeTruthy();}
 });
}

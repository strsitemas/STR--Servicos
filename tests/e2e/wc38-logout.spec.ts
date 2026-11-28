import {test,expect} from '@playwright/test';
for(const admin of [false,true])test(`WC38 logout ${admin?'admin':'candidato'}: falha e sucesso`,async({page})=>{
 let calls=0;
 await page.route('**/api/wizard/str**',r=>r.fulfill({json:{candidaturas:[],proximo:null}}));
 await page.route('**/api/wizard/dossie**',r=>r.fulfill({json:{dossie:{revisao:1,etapa:'RASCUNHO',dados:{},anexos:[],historico:[]}}}));
 await page.route('**/api/wizard/sair',r=>{expect(r.request().method()).toBe('POST');calls++;return r.fulfill({status:calls===1?503:200,json:{}});});
 await page.goto(admin?'/str':'/wizard/documentos');
 const sair=page.getByRole('button',{name:'Sair',exact:true});await expect(sair).toBeVisible();await sair.click();await expect(page.getByRole('alert').filter({hasText:'Não foi possível confirmar o encerramento'})).toBeVisible();expect(calls).toBe(1);await sair.click();await expect(page).toHaveURL(admin?/\/wizard\/entrar\?next=\/str$/:/\/wizard\/entrar$/);expect(calls).toBe(2);
});

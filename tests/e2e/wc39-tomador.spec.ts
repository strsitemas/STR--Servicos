import {test,expect} from '@playwright/test';
const id='11111111-1111-4111-8111-111111111111';
const servico='22222222-2222-4222-8222-222222222222';
const p={id,nome:'Profissional teste',cidade:'Salto',uf:'SP',especialidade:'Limpesa pós Obra',apresentacao:null};
test('WC39 sessão recusada não permite selecionar',async({page})=>{
 await page.route('**/api/wizard/eu',r=>r.fulfill({status:401,json:{}}));
 await page.route('**/api/wizard/profissionais**',r=>r.fulfill({status:401,json:{erro:'Entre com sua conta'}}));
 await page.goto('/wizard/profissionais?servico='+servico);
 await expect(page.getByText('Entre com sua conta',{exact:true})).toBeVisible();
 await expect(page.getByRole('button',{name:/Selecionar/})).toHaveCount(0);
 await expect(page.getByRole('heading',{name:'Preferência de atendimento'})).toHaveCount(0);
});
test('WC39 tomador seleciona e confere preferência sem gravar',async({page})=>{
 await page.route('**/api/wizard/eu',r=>r.fulfill({json:{conta:{papel:'CLIENTE'}}}));
 await page.route('**/api/wizard/profissionais**',r=>{expect(r.request().method()).toBe('GET');const u=new URL(r.request().url());expect(u.searchParams.get('servico')).toBe(servico);return r.fulfill({json:u.searchParams.has('id')?{profissional:p}:{profissionais:[p],proximoCursor:null}});});
 await page.goto('/wizard/profissionais?servico='+servico);
 await expect(page.getByText('Limpeza pós-obra',{exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Selecionar Profissional teste'}).click();
 const d=new Date();d.setDate(d.getDate()+2);const date=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
 await page.getByLabel('Data preferida').fill(date);await page.getByLabel('Horário preferido').fill('09:00');
 await page.getByRole('button',{name:'Conferir preferência'}).click();
 await expect(page.getByText(/Não salva, sem reserva ou contratação/)).toBeVisible();
});

import {test,expect} from '@playwright/test';
const id='20000000-0000-0000-0000-000000000001';
const profissional={id,nome:'Profissional Fictícia',cidade:'Salto',uf:'SP',especialidade:'Limpeza',apresentacao:'Apresentação de teste.'};
test('WC31 escolha revalidada sem criar solicitação',async({page})=>{
 const calls:string[]=[];await page.route('**/api/wizard/profissionais**',r=>{
 calls.push(r.request().method()+' '+r.request().url());return r.fulfill({json:new URL(r.request().url()).searchParams.has('id')?{profissional}:{profissionais:[profissional],proximoCursor:null}});});
 await page.goto('/wizard/profissionais');await page.getByRole('button',{name:'Selecionar '+profissional.nome}).click();
 await expect(page.getByRole('region',{name:'Profissional selecionado'})).toContainText(profissional.nome);
 await expect(page.getByRole('status')).toContainText('Nenhuma solicitação foi criada');
 expect(calls.filter(c=>c.includes('?id='+id))).toHaveLength(1);expect(calls.every(c=>c.startsWith('GET '))).toBe(true);
});
test('WC31 retirada de elegibilidade impede escolha',async({page})=>{
 await page.route('**/api/wizard/profissionais**',r=>r.fulfill(new URL(r.request().url()).searchParams.has('id')?{status:404,json:{erro:'Profissional indisponível para seleção'}}:{json:{profissionais:[profissional],proximoCursor:null}}));
 await page.goto('/wizard/profissionais');await page.getByRole('button',{name:'Selecionar '+profissional.nome}).click();
 await expect(page.getByRole('status')).toContainText('indisponível');await expect(page.getByRole('region',{name:'Profissional selecionado'})).toHaveCount(0);
 await expect(page.getByRole('button',{name:'Selecionar '+profissional.nome})).toHaveCount(0);
});
test('WC31 erro orienta cadastro e permite nova consulta',async({page})=>{
 let acessoLiberado=false;await page.route('**/api/wizard/profissionais**',r=>r.fulfill(!acessoLiberado?{status:403,json:{erro:'Complete e mantenha ativo seu cadastro de cliente'}}:{json:{profissionais:[],proximoCursor:null}}));
 await page.goto('/wizard/profissionais');await expect(page.getByRole('status')).toContainText('cadastro');
 await expect(page.getByRole('link',{name:'Minha conta e cadastro'})).toHaveAttribute('href','/wizard/conta');
 acessoLiberado=true;
 await page.getByRole('button',{name:'Tentar novamente'}).click();await expect(page.getByText('Nenhum profissional elegível encontrado.')).toBeVisible();
});
test('WC31 próxima página preserva primeira',async({page})=>{
 await page.route('**/api/wizard/profissionais**',r=>r.fulfill({json:new URL(r.request().url()).searchParams.has('cursor')?{profissionais:[{...profissional,id:'20000000-0000-0000-0000-000000000002',nome:'Segunda Fictícia'}],proximoCursor:null}:{profissionais:[profissional],proximoCursor:id}}));
 await page.goto('/wizard/profissionais');await page.getByRole('button',{name:'Carregar mais profissionais'}).click();
 await expect(page.getByRole('button',{name:'Selecionar '+profissional.nome})).toBeVisible();await expect(page.getByRole('button',{name:'Selecionar Segunda Fictícia'})).toBeVisible();
 await expect(page.getByRole('button',{name:'Carregar mais profissionais'})).toHaveCount(0);
});

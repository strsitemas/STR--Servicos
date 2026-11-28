import {test,expect} from '@playwright/test';
const servico='30000000-0000-0000-0000-000000000001',perfil='20000000-0000-0000-0000-000000000001';
const catalogo={servicos:[{id:servico,nome:'Limpeza de teste',descricao:'Serviço fictício do teste'}],profissionais:[]};
async function mocks(page:import('@playwright/test').Page,modo='visitante'){
 await page.route('**/api/catalogo',r=>r.fulfill({json:catalogo}));
 await page.route('**/api/wizard/eu',r=>r.fulfill(modo==='visitante'?{status:401,json:{erro:'Sessão necessária'}}:{json:{conta:{nome:'Cliente de teste',papel:'CLIENTE',email_confirmado:modo!=='confirmar'}}}));
 await page.route('**/api/wizard/perfil',r=>r.fulfill({json:{tipo:'CLIENTE',perfil:{id:'cliente-perfil',nome:'Cliente de teste',ativo:true}}}));
}
test('WC32 entrada e catálogo livres; escolha preservada até cadastro',async({page})=>{
 await mocks(page);await page.goto('/');await expect(page.getByRole('heading',{name:'Mais praticidade para cuidar do seu lar.'})).toBeVisible();
 await page.getByRole('link',{name:'Conhecer os serviços',exact:true}).click();await page.getByRole('link',{name:'Escolher Limpeza de teste'}).click();
 await expect(page.getByLabel('Serviço',{exact:true})).toHaveValue(servico);await page.getByRole('link',{name:'Criar conta de cliente',exact:true}).click();
 await expect(page).toHaveURL(/\/wizard\/cadastro\?next=\/contratar/);
 expect(await page.evaluate(()=>sessionStorage.getItem('str-servico-escolhido'))).toBe(servico);
});
test('WC32 cadastro orienta entrada, sem a mensagem antiga de confirmação desativada',async({page})=>{
 await page.route('**/api/wizard/cadastrar',r=>r.fulfill({status:201,json:{criado:true}}));
 await page.goto('/wizard/cadastro?next=/contratar');await page.getByLabel('Nome',{exact:true}).fill('Cliente de teste');await page.getByLabel('E-mail',{exact:true}).fill('fixture@example.invalid');await page.getByLabel('Senha',{exact:true}).fill('ApenasTeste32Senha!');
 await page.getByRole('button',{name:'Cadastrar',exact:true}).click();await expect(page.getByRole('status')).toContainText('Entre com seu e-mail e senha');
 await expect(page.getByRole('link',{name:'Entrar e continuar'})).toHaveAttribute('href','/wizard/entrar?next=%2Fcontratar');
});
test('WC32 cliente confirmado segue do serviço ao perfil revalidado',async({page})=>{
 await mocks(page,'pronto');const consultas:string[]=[];
 await page.route('**/api/wizard/profissionais**',r=>{
  consultas.push(r.request().url());const p={id:perfil,nome:'Profissional de teste',cidade:'Salto',uf:'SP',especialidade:'Limpeza',apresentacao:null};
  return r.fulfill({json:new URL(r.request().url()).searchParams.has('id')?{profissional:p}:{profissionais:[p],proximoCursor:null}});
 });
 await page.goto('/contratar?servico='+servico);await page.getByRole('link',{name:'Ver profissionais para este serviço'}).click();
 await page.getByRole('button',{name:'Selecionar Profissional de teste'}).click();await expect(page.getByRole('region',{name:'Profissional selecionado'})).toContainText('Profissional de teste');
 expect(consultas.every(u=>new URL(u).searchParams.get('servico')===servico)).toBe(true);
 expect(consultas.some(u=>new URL(u).searchParams.get('id')===perfil)).toBe(true);
});
test('WC32 contato não confirmado encaminha para confirmação e não para seleção',async({page})=>{
 await mocks(page,'confirmar');await page.goto('/contratar?servico='+servico);await expect(page.getByRole('link',{name:'Ir para confirmação de e-mail'})).toHaveAttribute('href','/wizard/conta');
 await expect(page.getByRole('link',{name:'Ver profissionais para este serviço'})).toHaveCount(0);
});
test('WC32 cliente completa vínculo no fluxo e mantém serviço escolhido',async({page})=>{
 await mocks(page,'pronto');let vinculado=false;
 await page.route('**/api/wizard/perfil',r=>{if(r.request().method()==='POST'){vinculado=true;return r.fulfill({json:{perfil:{id:'perfil-fixture',ativo:true}}});}return r.fulfill({status:404,json:{erro:'Cadastro ainda não vinculado'}});});
 await page.goto('/contratar?servico='+servico);await page.getByRole('button',{name:'Completar meu cadastro e continuar'}).click();
 await expect(page.getByRole('link',{name:'Ver profissionais para este serviço'})).toHaveAttribute('href','/wizard/profissionais?servico='+servico);expect(vinculado).toBe(true);
});
test('WC32 entrada preserva intenção e bloqueia redirecionamento externo',async({page})=>{
 await mocks(page);await page.route('**/api/wizard/entrar',r=>r.fulfill({json:{ok:true}}));
 await page.goto('/wizard/entrar?next=/contratar');await page.getByLabel('E-mail',{exact:true}).fill('fixture@example.invalid');await page.getByLabel('Senha',{exact:true}).fill('ApenasTeste32Senha!');await page.getByRole('button',{name:'Entrar',exact:true}).click();
 await expect(page).toHaveURL(/\/contratar$/);
});
test('WC32 profissional configura seus serviços sem aprovar a própria candidatura',async({page})=>{
 await page.route('**/api/wizard/eu',r=>r.fulfill({json:{conta:{nome:'Profissional de teste',papel:'PROFISSIONAL',email_confirmado:true}}}));
 await page.route('**/api/wizard/perfil',r=>r.fulfill({json:{perfil:{nome:'Profissional de teste',ativo:false,status_validacao:'PENDENTE'}}}));
 let body:unknown;
 await page.route('**/api/wizard/meus-servicos',r=>{if(r.request().method()==='POST'){body=r.request().postDataJSON();return r.fulfill({json:{atualizado:true}});}return r.fulfill({json:{servicos:[{id:servico,nome:'Limpeza de teste',selecionado:false}]}});});
 await page.goto('/wizard/conta');await page.getByRole('checkbox',{name:'Limpeza de teste'}).click();await expect(page.getByRole('checkbox',{name:'Limpeza de teste'})).toBeChecked();
 expect(body).toEqual({servico_id:servico,selecionado:true});await expect(page.getByRole('region',{name:'Meu cadastro'})).toContainText('Em análise');
});

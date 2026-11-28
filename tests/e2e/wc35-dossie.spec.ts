import {test,expect} from '@playwright/test';
const dados={nomeCompleto:'Pessoa fictícia',nascimento:'1980-01-02',telefone:'11999990000',cep:'13320000',endereco:'Rua fixture, 1',bairro:'Fixture',cidade:'Salto',uf:'SP',regioes:'Salto',experiencia:'Experiência fictícia',qualificacoes:'',privacidade:true};
const tipos=['FOTO','IDENTIDADE_FRENTE','IDENTIDADE_VERSO','ANTECEDENTES'];
function dossier(etapa='RASCUNHO'){return {revisao:1,etapa,dados,mensagem:null,anexos:[],historico:[]};}
test('WC35 candidato encontra ficha e link documental na conta sem permissão administrativa',async({page})=>{
 await page.route('**/api/wizard/eu',r=>r.fulfill({json:{conta:{nome:'Pessoa fictícia',papel:'PROFISSIONAL',email_confirmado:true}}}));
 await page.route('**/api/wizard/perfil',r=>r.fulfill({json:{perfil:{nome:'Pessoa fictícia',ativo:false,status_validacao:'PENDENTE'}}}));
 await page.route('**/api/wizard/apresentacao-profissional',r=>r.fulfill({json:{perfil:{apresentacao:'',revisao:'a'.repeat(64)}}}));
 await page.route('**/api/wizard/meus-servicos',r=>r.fulfill({json:{servicos:[]}}));
 await page.goto('/wizard/conta');await expect(page.getByRole('link',{name:'Completar ficha e enviar documentos'})).toHaveAttribute('href','/wizard/documentos');
 await page.route('**/api/wizard/str',r=>r.fulfill({status:403,json:{erro:'Acesso exclusivo da administração STR'}}));
 await page.goto('/str');await expect(page.getByRole('link',{name:'Entrar na administração'})).toHaveAttribute('href','/wizard/entrar?next=/str');await expect(page.getByRole('button',{name:'Aprovar candidatura'})).toHaveCount(0);
});
test('WC35 ficha mantém rascunho após conflito e só envia anexos depois de salvar',async({page})=>{
 await page.route('**/api/wizard/dossie',r=>r.request().method()==='PUT'?r.fulfill({status:409,json:{erro:'O cadastro mudou. Recarregue'}}):r.fulfill({json:{dossie:dossier()}}));
 await page.goto('/wizard/documentos');await page.locator('textarea[name="experiencia"]').fill('Meu rascunho deve continuar aqui.');
 await expect(page.getByLabel('Foto de apresentação',{exact:true})).toBeDisabled();await page.getByRole('button',{name:'Salvar ficha',exact:true}).click();
 await expect(page.getByRole('status')).toContainText('O cadastro mudou');await expect(page.locator('textarea[name="experiencia"]')).toHaveValue('Meu rascunho deve continuar aqui.');
});
test('WC35 envio protege ficha e mostra pedido de correção sem expor documento publicamente',async({page})=>{
 const d={...dossier('ENVIADO'),mensagem:'Aguardando análise',anexos:tipos.map(tipo=>({tipo,verificacao:'PENDENTE',motivo:null,tamanho:100}))};
 await page.route('**/api/wizard/dossie',r=>r.fulfill({json:{dossie:d}}));await page.goto('/wizard/documentos');await expect(page.getByLabel('Nome completo',{exact:true})).toBeDisabled();await expect(page.getByRole('button',{name:'Enviar cadastro para análise'})).toBeDisabled();
 await expect(page.getByText('Seus dados são privados',{exact:true})).toBeVisible();await expect(page.getByRole('link',{name:'Baixar meu arquivo'})).toHaveCount(4);
});
test('WC35 administrador confere anexos antes da aprovação e registra retorno ao candidato',async({page})=>{
 const conta='11111111-1111-4111-8111-111111111111';let d={...dossier('ENVIADO'),anexos:tipos.map(tipo=>({tipo,verificacao:'PENDENTE',motivo:null,tamanho:100}))};let patch:Record<string,unknown>|null=null;
 await page.route('**/api/wizard/str**',r=>{
  if(r.request().method()==='PATCH'){patch=r.request().postDataJSON();d={...d,revisao:d.revisao+1,etapa:'CORRECAO'};return r.fulfill({json:{dossie:d}});}
  if(r.request().url().includes('?conta='))return r.fulfill({json:{dossie:d}});
  return r.fulfill({json:{candidaturas:[{id:conta,conta_id:conta,nome:'Pessoa fictícia',email:'fixture@example.invalid',email_confirmado:true,cidade:'Salto',uf:'SP',status:'PENDENTE',etapa:d.etapa}],proximo:null}});
 });
 await page.goto('/str');await page.getByRole('button',{name:/Pessoa fictícia/}).click();await page.getByLabel('Motivo ou orientação ao candidato').fill('Reenvie a foto legível.');
 await expect(page.getByRole('button',{name:'Aprovar candidatura'})).toBeDisabled();await page.getByRole('button',{name:'Solicitar correções'}).click();
 await expect(page.getByText('Etapa: CORRECAO',{exact:true})).toBeVisible();expect(patch).toMatchObject({acao:'CORRECAO',nota:'Reenvie a foto legível.',revisao:1});
});

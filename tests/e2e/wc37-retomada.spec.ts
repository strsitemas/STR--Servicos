import {test,expect} from '@playwright/test';
const conta='11111111-1111-4111-8111-111111111111';
function estado(){return {revisao:7,etapa:'ENVIADO',dados:{nomeCompleto:'Antonia fictícia'},anexos:['FOTO','IDENTIDADE_FRENTE','IDENTIDADE_VERSO','ANTECEDENTES'].map(tipo=>({tipo,verificacao:tipo==='ANTECEDENTES'?'PENDENTE':'ACEITO',motivo:null})),historico:[]};}
test('WC37 certidão recusada mostra motivo no documento e aceita só após nova consulta e clique',async({page})=>{
 const d=estado();let baixou=false,patches=0;
 await page.route('**/api/wizard/str**',r=>{
  if(r.request().url().includes('&anexo=ANTECEDENTES')){baixou=true;return r.fulfill({contentType:'image/png',body:Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aG2kAAAAASUVORK5CYII=','base64')});}
  if(r.request().method()==='PATCH'){patches++;if(!baixou)return r.fulfill({status:409,json:{erro:'Baixe e confira esta versão do anexo antes de marcá-lo como conferido'}});d.revisao++;d.anexos[3].verificacao='ACEITO';return r.fulfill({json:{dossie:d}});}
  return r.fulfill({json:r.request().url().includes('?conta=')?{dossie:d}:{candidaturas:[{id:conta,conta_id:conta,nome:'Antonia fictícia',email:'teste@example.invalid',email_confirmado:true,cidade:'Salto',uf:'SP',status:'PENDENTE',etapa:d.etapa}],proximo:null}});
 });
 await page.goto('/str');await page.getByRole('button',{name:/Antonia fictícia/}).click();const artigo=page.getByRole('article',{name:'Certidão de antecedentes',exact:true});await artigo.getByRole('button',{name:'Marcar conferido',exact:true}).click();await expect(artigo.getByRole('alert')).toContainText('Baixe e confira esta versão');await expect(artigo.getByRole('button',{name:'Marcar conferido',exact:true})).toBeEnabled();expect(patches).toBe(1);
 await artigo.getByRole('button',{name:'Baixar para conferir',exact:true}).click();await expect(artigo.getByText('Download concluído. Examine este arquivo antes de marcar como conferido.',{exact:true})).toBeVisible();expect(patches).toBe(1);
 await artigo.getByRole('button',{name:'Marcar conferido',exact:true}).click();await expect(artigo.getByRole('button',{name:'Conferido',exact:true})).toBeDisabled();expect(patches).toBe(2);await page.getByLabel('Motivo ou orientação ao candidato',{exact:true}).fill('Documentos conferidos.');await expect(page.getByRole('button',{name:'Aprovar candidatura',exact:true})).toBeEnabled();
});
test('WC37 resposta perdida consulta a persistência e não repete uma conferência já salva',async({page})=>{
 const d=estado();let patches=0;
 await page.route('**/api/wizard/str**',r=>{
  if(r.request().method()==='PATCH'){patches++;d.revisao++;d.anexos[3].verificacao='ACEITO';return r.fulfill({status:503,json:{erro:'Resposta não concluída'}});}
  return r.fulfill({json:r.request().url().includes('?conta=')?{dossie:d}:{candidaturas:[{id:conta,conta_id:conta,nome:'Antonia fictícia',email:'teste@example.invalid',email_confirmado:true,cidade:'Salto',uf:'SP',status:'PENDENTE',etapa:d.etapa}],proximo:null}});
 });await page.goto('/str');await page.getByRole('button',{name:/Antonia fictícia/}).click();const artigo=page.getByRole('article',{name:'Certidão de antecedentes',exact:true});await artigo.getByRole('button',{name:'Marcar conferido',exact:true}).click();await expect(artigo.getByRole('button',{name:'Conferido',exact:true})).toBeDisabled();await expect(artigo.getByText(/A consulta confirmou a situação salva/)).toBeVisible();expect(patches).toBe(1);
});

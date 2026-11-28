import {test,expect} from '@playwright/test';
const conta='11111111-1111-4111-8111-111111111111';
const inicial=()=>({revisao:1,etapa:'ENVIADO',dados:{nomeCompleto:'Antonia fictícia'},mensagem:null,anexos:['FOTO','IDENTIDADE_FRENTE','IDENTIDADE_VERSO','ANTECEDENTES'].map(tipo=>({tipo,verificacao:'PENDENTE',motivo:null})),historico:[]});
async function abrir(page:import('@playwright/test').Page,executar:(body:Record<string,unknown>,d:ReturnType<typeof inicial>)=>Promise<void>){
 const d=inicial();await page.route('**/api/wizard/str**',async r=>{
  if(r.request().method()==='PATCH'){await executar(r.request().postDataJSON(),d);return r.fulfill({json:{dossie:d}});}
  return r.fulfill({json:r.request().url().includes('?conta=')?{dossie:d}:{candidaturas:[{id:conta,conta_id:conta,nome:'Antonia fictícia',email:'teste@example.invalid',email_confirmado:true,cidade:'Salto',uf:'SP',status:'PENDENTE',etapa:d.etapa}],proximo:null}});
 });await page.goto('/str');await page.getByRole('button',{name:/Antonia fictícia/}).click();await expect(page.getByRole('heading',{name:'Antonia fictícia',exact:true})).toBeVisible();return d;
}
test('WC36 apenas o botão escolhido salva e a orientação geral permanece',async({page})=>{
 const calls:Record<string,unknown>[]=[];let liberar:()=>void=()=>{};
 await abrir(page,async(body,d)=>{calls.push(body);await new Promise<void>(r=>liberar=r);const a=d.anexos.find(a=>a.tipo===body.tipo)!;a.verificacao='ACEITO';d.revisao++;});
 await page.getByLabel('Motivo ou orientação ao candidato',{exact:true}).fill('Orientação que deve permanecer.');
 const foto=page.getByRole('article',{name:'Foto',exact:true}),verso=page.getByRole('article',{name:'Identidade — verso',exact:true});
 await foto.getByRole('button',{name:'Marcar conferido',exact:true}).click();await expect(foto.getByRole('button',{name:'Salvando…',exact:true})).toBeVisible();await expect(verso.getByRole('button',{name:'Marcar conferido',exact:true})).toBeEnabled();
 await expect.poll(()=>calls.length).toBe(1);expect(calls[0]).toMatchObject({acao:'ACEITAR_ANEXO',tipo:'FOTO',nota:'',revisao:1});liberar();
 await expect(foto.getByRole('button',{name:'Conferido',exact:true})).toBeDisabled();await expect(verso).toContainText('Conferência: PENDENTE');await expect(page.getByLabel('Motivo ou orientação ao candidato',{exact:true})).toHaveValue('Orientação que deve permanecer.');
});
test('WC36 cliques em dois documentos aguardam a própria vez e não confirmam os demais',async({page})=>{
 const calls:Record<string,unknown>[]=[];let liberar:()=>void=()=>{};
 await abrir(page,async(body,d)=>{calls.push(body);if(body.tipo==='FOTO')await new Promise<void>(r=>liberar=r);d.anexos.find(a=>a.tipo===body.tipo)!.verificacao='ACEITO';d.revisao++;});
 const foto=page.getByRole('article',{name:'Foto',exact:true}),verso=page.getByRole('article',{name:'Identidade — verso',exact:true}),frente=page.getByRole('article',{name:'Identidade — frente',exact:true});
 await foto.getByRole('button',{name:'Marcar conferido',exact:true}).click();await verso.getByRole('button',{name:'Marcar conferido',exact:true}).click();await expect(verso.getByRole('button',{name:'Aguardando vez…',exact:true})).toBeVisible();await expect.poll(()=>calls.length).toBe(1);liberar();await expect(verso.getByRole('button',{name:'Conferido',exact:true})).toBeVisible();expect(calls.map(c=>[c.tipo,c.revisao])).toEqual([['FOTO',1],['IDENTIDADE_VERSO',2]]);await expect(frente).toContainText('Conferência: PENDENTE');
});
test('WC36 aprovação mostra pendências e só libera com quatro anexos e motivo',async({page})=>{
 await abrir(page,async(body,d)=>{d.anexos.find(a=>a.tipo===body.tipo)!.verificacao='ACEITO';d.revisao++;});
 for(const nome of ['Foto','Identidade — frente','Identidade — verso','Certidão de antecedentes']){const artigo=page.getByRole('article',{name:nome,exact:true});await artigo.getByRole('button',{name:'Marcar conferido',exact:true}).click();await expect(artigo.getByRole('button',{name:'Conferido',exact:true})).toBeDisabled();}
 await expect(page.getByRole('button',{name:'Aprovar candidatura',exact:true})).toBeDisabled();await expect(page.getByText('Preencha o motivo da decisão abaixo.',{exact:true})).toBeVisible();await page.getByLabel('Motivo ou orientação ao candidato',{exact:true}).fill('Documentos conferidos.');await expect(page.getByRole('button',{name:'Aprovar candidatura',exact:true})).toBeEnabled();
});

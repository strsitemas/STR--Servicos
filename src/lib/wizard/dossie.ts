import {bancoWizard} from './database';
import {cifrar,decifrar,TIPOS,tipoArquivo,type TipoAnexo} from './dossie-seguranca';
import {sha256} from './security';
export class Recusa extends Error{constructor(public status:number,message:string){super(message);}}
function banco(){const sql=bancoWizard();if(!sql)throw Error('Indisponível');return sql;}
const abrir=(v:unknown,c:string)=>v?JSON.parse(decifrar(String(v),c).toString()):null;
const fechar=(v:unknown,c:string)=>cifrar(Buffer.from(JSON.stringify(v)),c);
const texto=(v:unknown,min:number,max:number)=>typeof v==='string'&&v.trim().length>=min&&v.trim().length<=max&&!/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/.test(v)?v.trim():null;
export function validarFicha(d:Record<string,unknown>){
 const limites:Record<string,[number,number]>={nomeCompleto:[5,160],telefone:[10,20],nascimento:[10,10],cidade:[2,120],uf:[2,2],cep:[8,9],endereco:[5,200],bairro:[2,120],regioes:[2,500],experiencia:[10,2000],qualificacoes:[0,1000]};
 const out:Record<string,string|boolean>={};
 for(const [key,limits] of Object.entries(limites)){const v=texto(d[key],...limits);if(v===null)throw new Recusa(400,'Confira o campo '+key);out[key]=v;}
 if(!/^\d{10,13}$/.test(String(out.telefone).replace(/\D/g,''))||!/^\d{5}-?\d{3}$/.test(String(out.cep))||!['AC','AL','AP','AM','BA','CE','DF','ES','GO','MA','MT','MS','MG','PA','PB','PR','PE','PI','RJ','RN','RS','RO','RR','SC','SP','SE','TO'].includes(String(out.uf)))throw new Recusa(400,'Confira telefone, CEP e UF');
 const n=String(out.nascimento),date=new Date(n+'T12:00:00Z'),today=new Date(),adult=new Date(Date.UTC(today.getUTCFullYear()-18,today.getUTCMonth(),today.getUTCDate(),23,59,59));
 if(!/^\d{4}-\d{2}-\d{2}$/.test(n)||!Number.isFinite(date.getTime())||date.toISOString().slice(0,10)!==n||date>adult||date.getUTCFullYear()<1900)throw new Recusa(400,'Informe a data de nascimento; cadastro disponível a maiores de 18 anos');
 if(d.privacidade!==true)throw new Recusa(400,'Leia o aviso de privacidade antes de enviar');
 out.privacidade=true;out.referenciasDisponiveis=d.referenciasDisponiveis===true;out.avisoVersao='STR-CANDIDATURA-1';return out;
}
async function editar(id:string,revisao:number){
 const sql=banco();const rows=await sql`SELECT revisao,etapa FROM str_servicos.dossies_profissionais WHERE conta_id=${id}::uuid`;
 if(!rows.length)throw new Recusa(404,'Salve sua ficha antes de anexar documentos');
 if(rows[0].revisao!==revisao)throw new Recusa(409,'O cadastro mudou. Recarregue para continuar');
 if(!['RASCUNHO','CORRECAO'].includes(rows[0].etapa))throw new Recusa(409,'Cadastro enviado; aguarde a avaliação da STR');
}
export async function consultarDossie(id:string){
 const sql=banco();const rows=await sql`SELECT revisao,etapa,dados_cifrados,mensagem_cifrada FROM str_servicos.dossies_profissionais WHERE conta_id=${id}::uuid`;
 if(!rows.length)return {revisao:0,etapa:'RASCUNHO',dados:null,mensagem:null,anexos:[],historico:[]};
 const r=rows[0],anexos=await sql`SELECT tipo,mime,tamanho,verificacao,motivo_cifrado FROM str_servicos.anexos_profissionais WHERE conta_id=${id}::uuid ORDER BY tipo`;
 const eventos=await sql`SELECT acao,detalhe_cifrado,criado_em FROM str_servicos.eventos_dossie WHERE conta_id=${id}::uuid ORDER BY id DESC LIMIT 40`;
 return {revisao:r.revisao,etapa:r.etapa,dados:abrir(r.dados_cifrados,'ficha:'+id),mensagem:abrir(r.mensagem_cifrada,'mensagem:'+id),anexos:anexos.map(a=>({tipo:a.tipo,mime:a.mime,tamanho:a.tamanho,verificacao:a.verificacao,motivo:abrir(a.motivo_cifrado,'motivo:'+id+':'+a.tipo)})),historico:eventos.map(e=>({acao:e.acao,criado_em:e.criado_em,detalhe:abrir(e.detalhe_cifrado,'evento:'+id)}))};
}
export async function salvarFicha(id:string,dados:Record<string,unknown>,revisao:number){
 const valid=validarFicha(dados),sql=banco(),encrypted=fechar(valid,'ficha:'+id);
 const rows=await sql`WITH alterada AS (
 INSERT INTO str_servicos.dossies_profissionais(conta_id,dados_cifrados,revisao)
 SELECT c.id,${encrypted},1 FROM str_servicos.contas c JOIN str_servicos.candidaturas_profissionais p ON p.conta_id=c.id WHERE c.id=${id}::uuid AND c.papel='PROFISSIONAL' AND ${revisao}::int=0
 ON CONFLICT(conta_id) DO UPDATE SET dados_cifrados=EXCLUDED.dados_cifrados,revisao=str_servicos.dossies_profissionais.revisao+1,atualizado_em=now()
 WHERE str_servicos.dossies_profissionais.revisao=${revisao} AND str_servicos.dossies_profissionais.etapa IN('RASCUNHO','CORRECAO') RETURNING conta_id
 ), evento AS (INSERT INTO str_servicos.eventos_dossie(conta_id,ator_id,acao) SELECT conta_id,conta_id,'FICHA_SALVA' FROM alterada RETURNING id) SELECT count(*)::int AS n FROM evento`;
 // Existing rows with revisions >0 use a separate CAS because INSERT's SELECT intentionally only creates revision zero.
 if(!rows[0]?.n && revisao>0){
  const updated=await sql`WITH a AS(UPDATE str_servicos.dossies_profissionais SET dados_cifrados=${encrypted},revisao=revisao+1,atualizado_em=now() WHERE conta_id=${id}::uuid AND revisao=${revisao} AND etapa IN('RASCUNHO','CORRECAO') RETURNING conta_id),e AS(INSERT INTO str_servicos.eventos_dossie(conta_id,ator_id,acao) SELECT conta_id,conta_id,'FICHA_SALVA' FROM a RETURNING id) SELECT count(*)::int AS n FROM e`;
  if(!updated[0]?.n)throw new Recusa(409,'O cadastro mudou ou está em análise. Recarregue');
 }else if(!rows[0]?.n)throw new Recusa(409,'O cadastro mudou. Recarregue');
}
export async function salvarAnexo(id:string,tipo:TipoAnexo,b:Buffer,revisao:number){
 await editar(id,revisao);const format=tipoArquivo(b,tipo);if(!format)throw new Recusa(400,'Envie JPG, PNG ou PDF válido, até 1 MB; a foto deve ser JPG ou PNG');
 const sql=banco(),enc=cifrar(b,'anexo:'+id+':'+tipo),hash=sha256(b.toString('base64'));
 const rows=await sql`WITH a AS(UPDATE str_servicos.dossies_profissionais SET revisao=revisao+1,atualizado_em=now() WHERE conta_id=${id}::uuid AND revisao=${revisao} AND etapa IN('RASCUNHO','CORRECAO') AND (SELECT count(*) FROM str_servicos.eventos_dossie WHERE conta_id=${id}::uuid AND acao='ANEXO_ENVIADO' AND criado_em>now()-interval '15 minutes')<12 RETURNING conta_id),f AS(
 INSERT INTO str_servicos.anexos_profissionais(conta_id,tipo,conteudo_cifrado,mime,tamanho,sha256) SELECT conta_id,${tipo},${enc},${format.mime},${b.length},${hash} FROM a ON CONFLICT(conta_id,tipo) DO UPDATE SET conteudo_cifrado=EXCLUDED.conteudo_cifrado,mime=EXCLUDED.mime,tamanho=EXCLUDED.tamanho,sha256=EXCLUDED.sha256,verificacao='PENDENTE',motivo_cifrado=NULL,atualizado_em=now() RETURNING conta_id),e AS(INSERT INTO str_servicos.eventos_dossie(conta_id,ator_id,acao) SELECT conta_id,conta_id,'ANEXO_ENVIADO' FROM f RETURNING id) SELECT count(*)::int AS n FROM e`;
 if(!rows[0]?.n)throw new Recusa(409,'Cadastro mudou ou limite de 12 envios em 15 minutos atingido. Consulte novamente');
}
export async function removerAnexo(id:string,tipo:TipoAnexo,revisao:number){
 await editar(id,revisao);const sql=banco();const rows=await sql`WITH a AS(UPDATE str_servicos.dossies_profissionais SET revisao=revisao+1,atualizado_em=now() WHERE conta_id=${id}::uuid AND revisao=${revisao} AND etapa IN('RASCUNHO','CORRECAO') RETURNING conta_id),f AS(DELETE FROM str_servicos.anexos_profissionais f USING a WHERE f.conta_id=a.conta_id AND tipo=${tipo} RETURNING f.conta_id),e AS(INSERT INTO str_servicos.eventos_dossie(conta_id,ator_id,acao) SELECT conta_id,conta_id,'ANEXO_REMOVIDO' FROM f RETURNING id) SELECT count(*)::int AS n FROM a`;
 if(!rows[0]?.n)throw new Recusa(409,'Cadastro mudou. Recarregue');
}
export async function lerAnexo(id:string,tipo:TipoAnexo,ator:string){
 const sql=banco(),rows=await sql`SELECT conteudo_cifrado,mime FROM str_servicos.anexos_profissionais WHERE conta_id=${id}::uuid AND tipo=${tipo}`;
 if(!rows.length)throw new Recusa(404,'Anexo não encontrado');
 await sql`INSERT INTO str_servicos.eventos_dossie(conta_id,ator_id,acao) VALUES(${id}::uuid,${ator}::uuid,${'ANEXO_CONSULTADO_'+tipo})`;
 return {raw:decifrar(rows[0].conteudo_cifrado,'anexo:'+id+':'+tipo),mime:String(rows[0].mime)};
}
export async function enviarDossie(id:string,revisao:number){
 await editar(id,revisao);const d=await consultarDossie(id);if(!d.dados)throw new Recusa(400,'Complete a ficha');validarFicha(d.dados);
 if(TIPOS.some(t=>!d.anexos.some(a=>a.tipo===t)))throw new Recusa(400,'Envie foto, identidade frente e verso e certidão de antecedentes');
 const sql=banco();const rows=await sql`WITH a AS(UPDATE str_servicos.dossies_profissionais d SET etapa='ENVIADO',revisao=revisao+1,atualizado_em=now() WHERE conta_id=${id}::uuid AND revisao=${revisao} AND etapa IN('RASCUNHO','CORRECAO') AND EXISTS(SELECT 1 FROM str_servicos.contas c WHERE c.id=d.conta_id AND c.email_confirmado=true) AND EXISTS(SELECT 1 FROM str_servicos.profissionais p JOIN str_servicos.profissional_servicos ps ON ps.profissional_id=p.id JOIN str_servicos.servicos s ON s.id=ps.servico_id AND s.ativo=true WHERE p.conta_id=d.conta_id) RETURNING conta_id),e AS(INSERT INTO str_servicos.eventos_dossie(conta_id,ator_id,acao) SELECT conta_id,conta_id,'ENVIADO_PARA_ANALISE' FROM a RETURNING id) SELECT count(*)::int AS n FROM e`;
 if(!rows[0]?.n)throw new Recusa(409,'Confirme o e-mail, escolha ao menos um serviço e recarregue a ficha');
}
export async function listarCandidatos(cursor:string|null){
 const sql=banco();return sql`SELECT p.id,c.id AS conta_id,c.nome,c.email,c.email_confirmado,p.cidade,p.uf,p.status,COALESCE(d.etapa,'INCOMPLETO') AS etapa FROM str_servicos.candidaturas_profissionais p JOIN str_servicos.contas c ON c.id=p.conta_id LEFT JOIN str_servicos.dossies_profissionais d ON d.conta_id=c.id WHERE (${cursor}::uuid IS NULL OR p.id<${cursor}::uuid) ORDER BY p.id DESC LIMIT 50`;
}
export async function revisar(id:string,ator:string,acao:string,revisao:number,nota:string,tipo?:TipoAnexo){
 if(id===ator)throw new Recusa(403,'Não é permitido avaliar o próprio cadastro');
 const sql=banco(),d=await consultarDossie(id);
 if(d.revisao!==revisao)throw new Recusa(409,'O cadastro mudou. Consulte novamente');
 if(acao==='ACEITAR_ANEXO'||acao==='RECUSAR_ANEXO'){
  if(d.etapa!=='ENVIADO'||!tipo||!d.anexos.some(a=>a.tipo===tipo))throw new Recusa(409,'Anexo não disponível para avaliação');
  if(acao==='RECUSAR_ANEXO'&&!nota.trim())throw new Recusa(400,'Explique a pendência do documento');
  if(acao==='ACEITAR_ANEXO'){
   const opened=await sql`SELECT 1 FROM str_servicos.eventos_dossie e JOIN str_servicos.anexos_profissionais f ON f.conta_id=e.conta_id AND f.tipo=${tipo} WHERE e.conta_id=${id}::uuid AND e.ator_id=${ator}::uuid AND e.acao=${'ANEXO_CONSULTADO_'+tipo} AND e.criado_em>=f.atualizado_em LIMIT 1`;
   if(!opened.length)throw new Recusa(409,'Baixe e confira esta versão do anexo antes de marcá-lo como conferido');
  }
  const rows=await sql`WITH a AS(UPDATE str_servicos.dossies_profissionais SET revisao=revisao+1 WHERE conta_id=${id}::uuid AND revisao=${revisao} AND etapa='ENVIADO' RETURNING conta_id),f AS(UPDATE str_servicos.anexos_profissionais f SET verificacao=${acao==='ACEITAR_ANEXO'?'ACEITO':'RECUSADO'},motivo_cifrado=${fechar(nota,'motivo:'+id+':'+tipo)} FROM a WHERE f.conta_id=a.conta_id AND f.tipo=${tipo} RETURNING f.conta_id),e AS(INSERT INTO str_servicos.eventos_dossie(conta_id,ator_id,acao,detalhe_cifrado) SELECT conta_id,${ator}::uuid,${acao},${fechar(tipo+': '+nota,'evento:'+id)} FROM f RETURNING id) SELECT count(*)::int AS n FROM e`;
  if(!rows[0]?.n)throw new Recusa(409,'Cadastro mudou');return;
 }
 if(!['APROVADO','REJEITADO','SUSPENSO','CORRECAO'].includes(acao))throw new Recusa(400,'Decisão inválida');
 if(!nota.trim())throw new Recusa(400,'Registre o motivo da decisão');
 if(acao==='APROVADO'){
  if(d.etapa!=='ENVIADO'||!d.dados||TIPOS.some(t=>!d.anexos.some(a=>a.tipo===t&&a.verificacao==='ACEITO')))throw new Recusa(409,'Confira e aceite todos os anexos antes da aprovação');validarFicha(d.dados);
 }else if(acao==='REJEITADO'&&d.etapa!=='ENVIADO')throw new Recusa(409,'O cadastro precisa estar enviado para análise');
 const status=acao==='CORRECAO'?'PENDENTE':acao;
 const rows=await sql`WITH a AS(UPDATE str_servicos.dossies_profissionais d SET etapa=${acao},mensagem_cifrada=${fechar(nota,'mensagem:'+id)},revisao=revisao+1,atualizado_em=now() WHERE conta_id=${id}::uuid AND revisao=${revisao} AND (${acao}<>'APROVADO' OR (EXISTS(SELECT 1 FROM str_servicos.contas c WHERE c.id=d.conta_id AND c.email_confirmado=true) AND EXISTS(SELECT 1 FROM str_servicos.profissionais p JOIN str_servicos.profissional_servicos ps ON ps.profissional_id=p.id JOIN str_servicos.servicos s ON s.id=ps.servico_id AND s.ativo=true WHERE p.conta_id=d.conta_id))) RETURNING conta_id),p AS(UPDATE str_servicos.candidaturas_profissionais p SET status=${status},analisado_em=now() FROM a WHERE p.conta_id=a.conta_id RETURNING p.id,p.conta_id),legado AS(INSERT INTO str_servicos.auditoria_aprovacoes(candidatura_id,status_novo) SELECT id,${status} FROM p RETURNING id),e AS(INSERT INTO str_servicos.eventos_dossie(conta_id,ator_id,acao,detalhe_cifrado) SELECT conta_id,${ator}::uuid,${acao},${fechar(nota,'evento:'+id)} FROM p RETURNING id) SELECT count(*)::int AS n FROM e`;
 if(!rows[0]?.n)throw new Recusa(409,'Cadastro mudou ou deixou de cumprir os requisitos');
}

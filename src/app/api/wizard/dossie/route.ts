import {sessao} from '@/lib/wizard/session';
import {jsonError} from '@/lib/wizard/security';
import {habilitado,mesmaOrigem,jsonLimitado,corpoLimitado,TIPOS,type TipoAnexo} from '@/lib/wizard/dossie-seguranca';
import {consultarDossie,salvarFicha,salvarAnexo,removerAnexo,enviarDossie,lerAnexo,Recusa} from '@/lib/wizard/dossie';
async function atender(req:Request){
 if(!habilitado())return jsonError(503,'Cadastro documental temporariamente indisponível');
 try{
  const c=await sessao(req);if(!c)return jsonError(401,'Entre com sua conta');if(c.papel!=='PROFISSIONAL')return jsonError(403,'Área do prestador');
  const id=String(c.id),url=new URL(req.url),tipo=url.searchParams.get('anexo') as TipoAnexo;
  if(req.method==='GET'){
   if(tipo){if(!TIPOS.includes(tipo))return jsonError(400,'Anexo inválido');const f=await lerAnexo(id,tipo,id);return new Response(new Uint8Array(f.raw),{headers:{'Content-Type':f.mime,'Content-Disposition':'attachment; filename="'+tipo.toLowerCase()+'.'+(f.mime==='application/pdf'?'pdf':f.mime==='image/png'?'png':'jpg')+'"','Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff','Content-Security-Policy':"sandbox; default-src 'none'"}});}
   return Response.json({dossie:await consultarDossie(id)},{headers:{'Cache-Control':'private, no-store'}});
  }
  if(!mesmaOrigem(req))return jsonError(403,'Origem da operação não permitida');
  if(req.method==='POST'&&tipo){
   if(!TIPOS.includes(tipo))return jsonError(400,'Anexo inválido');
   const revisao=Number(req.headers.get('x-str-revisao'));if(!req.headers.has('x-str-revisao')||!Number.isSafeInteger(revisao)||revisao<0)return jsonError(400,'Revisão inválida');
   let b:Buffer;try{b=await corpoLimitado(req,1048576);}catch{return jsonError(413,'Arquivo acima de 1 MB');}
   await salvarAnexo(id,tipo,b,revisao);
  }else{
   const d=await jsonLimitado(req);if(!d||!Number.isSafeInteger(d.revisao)||d.revisao<0)return jsonError(400,'Revisão inválida');
   if(req.method==='PUT'&&d.dados&&typeof d.dados==='object'&&!Array.isArray(d.dados))await salvarFicha(id,d.dados,d.revisao);
   else if(req.method==='DELETE'&&TIPOS.includes(tipo))await removerAnexo(id,tipo,d.revisao);
   else if(req.method==='POST'&&d.acao==='ENVIAR')await enviarDossie(id,d.revisao);
   else return jsonError(400,'Operação inválida');
  }
  return Response.json({dossie:await consultarDossie(id)},{headers:{'Cache-Control':'private, no-store'}});
 }catch(e){return e instanceof Recusa?jsonError(e.status,e.message):jsonError(503,'Não foi possível concluir; consulte o cadastro antes de repetir');}
}
export const GET=atender,PUT=atender,POST=atender,DELETE=atender;

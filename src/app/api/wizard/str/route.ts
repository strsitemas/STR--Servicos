import {habilitado,administrador,mesmaOrigem,jsonLimitado,TIPOS,type TipoAnexo} from '@/lib/wizard/dossie-seguranca';
import {listarCandidatos,consultarDossie,lerAnexo,revisar,Recusa} from '@/lib/wizard/dossie';
import {jsonError} from '@/lib/wizard/security';
import {UUID_PERFIL} from '@/lib/wizard/navegacao';
async function atender(req:Request){
 if(!habilitado())return jsonError(503,'Painel temporariamente indisponível');
 try{
  const admin=await administrador(req);if(!admin)return jsonError(403,'Acesso exclusivo da administração STR. Entre com a conta autorizada e confirme o e-mail');
  const u=new URL(req.url),id=u.searchParams.get('conta'),tipo=u.searchParams.get('anexo') as TipoAnexo,cursor=u.searchParams.get('cursor');
  if((id&&!UUID_PERFIL.test(id))||(cursor&&!UUID_PERFIL.test(cursor)))return jsonError(400,'Identificador inválido');
  if(req.method==='GET'){
   if(tipo){if(!id||!TIPOS.includes(tipo))return jsonError(400,'Anexo inválido');const f=await lerAnexo(id,tipo,String(admin.id));return new Response(new Uint8Array(f.raw),{headers:{'Content-Type':f.mime,'Content-Disposition':'attachment; filename="'+tipo.toLowerCase()+'.'+(f.mime==='application/pdf'?'pdf':f.mime==='image/png'?'png':'jpg')+'"','Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff','Content-Security-Policy':"sandbox; default-src 'none'"}});}
   if(id)return Response.json({dossie:await consultarDossie(id)},{headers:{'Cache-Control':'private, no-store'}});
   const rows=await listarCandidatos(cursor);return Response.json({candidaturas:rows,proximo:rows.length===50?rows.at(-1)?.id:null},{headers:{'Cache-Control':'private, no-store'}});
  }
  if(!mesmaOrigem(req))return jsonError(403,'Origem da operação não permitida');
  const d=await jsonLimitado(req);
  if(!id||!d||typeof d.acao!=='string'||!Number.isSafeInteger(d.revisao)||d.revisao<0||typeof d.nota!=='string'||d.nota.length>1000||(d.tipo&&!TIPOS.includes(d.tipo)))return jsonError(400,'Decisão inválida');
  await revisar(id,String(admin.id),d.acao,d.revisao,d.nota.trim(),d.tipo);
  return Response.json({dossie:await consultarDossie(id)},{headers:{'Cache-Control':'private, no-store'}});
 }catch(e){return e instanceof Recusa?jsonError(e.status,e.message):jsonError(503,'Painel temporariamente indisponível; consulte antes de repetir');}
}
export const GET=atender,PATCH=atender;

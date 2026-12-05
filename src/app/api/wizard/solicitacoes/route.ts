import {bloquearSemAcesso} from '@/lib/wizard/acesso-comercial';
import {sessao} from '@/lib/wizard/session';
import {jsonError} from '@/lib/wizard/security';
import {bancoWizard} from '@/lib/wizard/database';
import {vinculosHabilitados} from '@/lib/wizard/perfil';
import {mesmaOrigem,jsonLimitado} from '@/lib/wizard/dossie-seguranca';
import {periodo,texto,uuid} from '@/lib/wizard/solicitacoes';
const headers={'Cache-Control':'private, no-store'};
async function atender(req:Request){
 if(!vinculosHabilitados())return jsonError(503,'Solicitações indisponíveis');
 try{
  const c=await sessao(req);if(!c)return jsonError(401,'Entre com sua conta');
  if(!c.email_confirmado||!['CLIENTE','PROFISSIONAL'].includes(c.papel))return jsonError(403,'Perfil confirmado necessário');
  const sql=bancoWizard();if(!sql)return jsonError(503,'Solicitações indisponíveis');const id=String(c.id);
  const admin=await sql`SELECT 1 FROM str_servicos.administradores_str WHERE conta_id=${id}::uuid AND ativo=true`;if(admin.length)return jsonError(403,'Área exclusiva de tomadores e prestadores');
  if(req.method==='GET'){
   const rows=await sql`SELECT x.id,x.profissional_id,x.servico_id,to_char(x.data,'YYYY-MM-DD') AS data,to_char(x.inicio,'HH24:MI') AS inicio,to_char(x.fim,'HH24:MI') AS fim,x.endereco,x.detalhes,x.status,x.revisao,x.criado_em, CASE WHEN ${c.papel}='CLIENTE' THEN p.nome ELSE t.nome END AS contraparte FROM str_servicos.solicitacoes_servico x JOIN str_servicos.contas p ON p.id=x.prestador_conta_id JOIN str_servicos.contas t ON t.id=x.cliente_conta_id WHERE (${c.papel}='CLIENTE' AND x.cliente_conta_id=${id}::uuid) OR (${c.papel}='PROFISSIONAL' AND x.prestador_conta_id=${id}::uuid) ORDER BY x.criado_em DESC,x.id LIMIT 100`;
   return Response.json({papel:c.papel,solicitacoes:rows},{headers});
  }
  if(!mesmaOrigem(req))return jsonError(403,'Origem inválida');
  let raw:unknown;try{raw=await jsonLimitado(req);}catch{return jsonError(400,'Dados inválidos');}if(!raw||typeof raw!=='object'||Array.isArray(raw))return jsonError(400,'Dados inválidos');const b=raw as Record<string,unknown>;
  if(!uuid(b.id))return jsonError(400,'Identificador inválido');let rows;
  if(b.acao==='criar'){
   if(c.papel!=='CLIENTE')return jsonError(403,'Área do tomador');
   const p=periodo(b),endereco=texto(b.endereco,5,300),detalhes=texto(b.detalhes,5,1000);
   if(!p||!endereco||!detalhes||!uuid(b.profissional)||!uuid(b.servico))return jsonError(400,'Confira os dados da solicitação');
   const bloqueio=await bloquearSemAcesso(id);if(bloqueio)return bloqueio;
   rows=await sql`SELECT str_servicos.wc42_criar(${id}::uuid,${b.id}::uuid,${b.profissional}::uuid,${b.servico}::uuid,${p.data}::date,${p.inicio}::time,${p.fim}::time,${endereco},${detalhes}) AS resultado`;
  }else{
   if(typeof b.acao!=='string'||!['aceitar','recusar','contrapropor','confirmar','cancelar'].includes(b.acao)||typeof b.revisao!=='number'||!Number.isSafeInteger(b.revisao)||b.revisao<1||b.revisao>=2147483647)return jsonError(400,'Ação ou revisão inválida');
   if((c.papel==='CLIENTE'&&['aceitar','contrapropor'].includes(b.acao))||(c.papel==='PROFISSIONAL'&&b.acao==='confirmar'))return jsonError(403,'Ação não permitida');
   const p=b.acao==='contrapropor'?periodo(b):null;if(b.acao==='contrapropor'&&!p)return jsonError(400,'Confira o período da contraproposta');
   rows=await sql`SELECT str_servicos.wc42_responder(${id}::uuid,${b.id}::uuid,${b.revisao}::integer,${b.acao},${p?.data??null}::date,${p?.inicio??null}::time,${p?.fim??null}::time) AS resultado`;
  }
  const r=rows[0]?.resultado;if(!r)return jsonError(503,'Solicitação indisponível');
  if(r.codigo==='OK')return Response.json(r,{headers});
  if(r.codigo==='NAO_ENCONTRADO')return jsonError(404,'Solicitação não encontrada');
  if(r.codigo==='PROIBIDO')return jsonError(403,'Ação não permitida');
  if(r.codigo==='CONFLITO'||r.codigo==='INDISPONIVEL')return jsonError(409,'Horário indisponível ou solicitação alterada; atualize e confira');
  return jsonError(503,'Solicitação indisponível');
 }catch{return jsonError(503,'Solicitações temporariamente indisponíveis');}
}
export const GET=atender,POST=atender;

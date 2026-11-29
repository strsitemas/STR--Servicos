import {sessao} from '@/lib/wizard/session';
import {jsonError} from '@/lib/wizard/security';
import {bancoWizard} from '@/lib/wizard/database';
import {vinculosHabilitados} from '@/lib/wizard/perfil';
import {mesmaOrigem,jsonLimitado} from '@/lib/wizard/dossie-seguranca';
import {uuid} from '@/lib/wizard/solicitacoes';
const headers={'Cache-Control':'private, no-store'};
const inteiro=(v:unknown,min=0,max=100000000):v is number=>typeof v==='number'&&Number.isSafeInteger(v)&&v>=min&&v<=max;
async function atender(req:Request){
 if(!vinculosHabilitados())return jsonError(503,'Orçamentos indisponíveis');
 try {
  const c=await sessao(req);if(!c)return jsonError(401,'Entre com sua conta');
  if(!c.email_confirmado||!['CLIENTE','PROFISSIONAL'].includes(c.papel))return jsonError(403,'Perfil confirmado necessário');
  const sql=bancoWizard();if(!sql)return jsonError(503,'Orçamentos indisponíveis');const id=String(c.id);
  if((await sql`SELECT 1 FROM str_servicos.administradores_str WHERE conta_id=${id}::uuid AND ativo`).length)return jsonError(403,'Área exclusiva de usuários');
  if(req.method==='GET'){
   const s=await sql`SELECT s.id,s.status,s.revisao,to_char(s.data,'YYYY-MM-DD') AS data,CASE WHEN ${c.papel}='CLIENTE' THEN p.nome ELSE t.nome END AS contraparte FROM str_servicos.solicitacoes_servico s JOIN str_servicos.contas p ON p.id=s.prestador_conta_id JOIN str_servicos.contas t ON t.id=s.cliente_conta_id WHERE (${c.papel}='CLIENTE' AND s.cliente_conta_id=${id}::uuid) OR (${c.papel}='PROFISSIONAL' AND s.prestador_conta_id=${id}::uuid) ORDER BY s.criado_em DESC LIMIT 100`;
   const historico=await sql`SELECT o.solicitacao_id,o.revisao,o.revisao_solicitacao,o.status,o.mao_obra,o.materiais,o.deslocamento,o.adicionais,o.desconto,o.total,to_char(o.validade,'YYYY-MM-DD') AS validade,o.observacao,o.criado_em FROM str_servicos.orcamentos_servico o JOIN str_servicos.solicitacoes_servico s ON s.id=o.solicitacao_id WHERE (${c.papel}='CLIENTE' AND s.cliente_conta_id=${id}::uuid) OR (${c.papel}='PROFISSIONAL' AND s.prestador_conta_id=${id}::uuid) ORDER BY o.criado_em DESC,o.revisao DESC LIMIT 1000`;
   return Response.json({papel:c.papel,solicitacoes:s,historico},{headers});
  }
  if(!mesmaOrigem(req))return jsonError(403,'Origem inválida');
  let raw:unknown;try{raw=await jsonLimitado(req);}catch{return jsonError(400,'Dados inválidos');}
  if(!raw||typeof raw!=='object'||Array.isArray(raw))return jsonError(400,'Dados inválidos');const b=raw as Record<string,unknown>;
  if(!uuid(b.id)||!inteiro(b.revisao,0,2147483646)||!inteiro(b.revisaoSolicitacao,1,2147483646)||typeof b.acao!=='string'||!['enviar','aceitar','recusar','alterar'].includes(b.acao)||typeof b.observacao!=='string'||b.observacao.length>1000)return jsonError(400,'Confira os dados');
  const envio=b.acao==='enviar';if(envio?c.papel!=='PROFISSIONAL':c.papel!=='CLIENTE')return jsonError(403,'Ação não permitida');
  if(envio&&(!inteiro(b.mao_obra,1)||!inteiro(b.materiais)||!inteiro(b.deslocamento)||!inteiro(b.adicionais)||!inteiro(b.desconto)||typeof b.validade!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(b.validade)||!Number.isFinite(Date.parse(b.validade))||new Date(b.validade).toISOString().slice(0,10)!==b.validade))return jsonError(400,'Valores ou validade inválidos');
  const rows=await sql`SELECT str_servicos.wc45_orcamento(${id}::uuid,${b.id}::uuid,${b.revisao}::integer,${b.revisaoSolicitacao}::integer,${b.acao},${envio?Number(b.mao_obra):null}::integer,${envio?Number(b.materiais):null}::integer,${envio?Number(b.deslocamento):null}::integer,${envio?Number(b.adicionais):null}::integer,${envio?Number(b.desconto):null}::integer,${envio?String(b.validade):null}::date,${b.observacao}) AS resultado`;
  const r=rows[0]?.resultado;if(r==='OK')return Response.json({codigo:r},{headers});
  return jsonError(r==='NAO_ENCONTRADO'?404:r==='PROIBIDO'?403:r==='INVALIDO'?400:r==='CONFLITO'?409:503,'Orçamento não alterado; confira os dados e a situação atual.');
 }catch{return jsonError(503,'Orçamentos temporariamente indisponíveis');}
}
export const GET=atender,POST=atender;

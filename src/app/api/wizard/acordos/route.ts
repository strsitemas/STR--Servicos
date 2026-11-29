import {sessao} from '@/lib/wizard/session';
import {jsonError} from '@/lib/wizard/security';
import {bancoWizard} from '@/lib/wizard/database';
import {vinculosHabilitados} from '@/lib/wizard/perfil';
import {mesmaOrigem,jsonLimitado} from '@/lib/wizard/dossie-seguranca';
import {uuid} from '@/lib/wizard/solicitacoes';
const headers={'Cache-Control':'private, no-store'};
const rev=(v:unknown,min:number):v is number=>typeof v==='number'&&Number.isSafeInteger(v)&&v>=min&&v<=2147483646;
async function atender(req:Request){
 if(!vinculosHabilitados())return jsonError(503,'Acordos indisponíveis');
 try{
 const c=await sessao(req);if(!c)return jsonError(401,'Entre com sua conta');
 if(!c.email_confirmado||!['CLIENTE','PROFISSIONAL'].includes(c.papel))return jsonError(403,'Perfil confirmado necessário');
 const sql=bancoWizard();if(!sql)return jsonError(503,'Acordos indisponíveis');const id=String(c.id);
 if((await sql`SELECT 1 FROM str_servicos.administradores_str WHERE conta_id=${id}::uuid AND ativo`).length)return jsonError(403,'Área exclusiva de usuários');
 if(req.method==='GET'){
 const itens=await sql`SELECT s.id,s.status,s.revisao,to_char(s.data,'YYYY-MM-DD') AS data,CASE WHEN ${c.papel}='CLIENTE' THEN p.nome ELSE t.nome END AS contraparte,o.revisao AS revisao_orcamento,o.total,o.status AS status_orcamento,o.revisao_solicitacao,s.endereco,s.detalhes,to_char(s.inicio,'HH24:MI') AS inicio,to_char(s.fim,'HH24:MI') AS fim FROM str_servicos.solicitacoes_servico s JOIN str_servicos.contas p ON p.id=s.prestador_conta_id JOIN str_servicos.contas t ON t.id=s.cliente_conta_id JOIN LATERAL (SELECT * FROM str_servicos.orcamentos_servico x WHERE x.solicitacao_id=s.id ORDER BY revisao DESC LIMIT 1) o ON true WHERE ((${c.papel}='CLIENTE' AND s.cliente_conta_id=${id}::uuid) OR (${c.papel}='PROFISSIONAL' AND s.prestador_conta_id=${id}::uuid)) AND (o.status='ACEITO' OR EXISTS(SELECT 1 FROM str_servicos.acordos_servico a WHERE a.solicitacao_id=s.id)) ORDER BY s.criado_em DESC LIMIT 100`;
 const historico=await sql`SELECT a.solicitacao_id,a.revisao,a.revisao_orcamento,a.status,a.snapshot,a.criado_em FROM str_servicos.acordos_servico a JOIN str_servicos.solicitacoes_servico s ON s.id=a.solicitacao_id WHERE (${c.papel}='CLIENTE' AND s.cliente_conta_id=${id}::uuid) OR (${c.papel}='PROFISSIONAL' AND s.prestador_conta_id=${id}::uuid) ORDER BY a.revisao DESC LIMIT 1000`;
 return Response.json({papel:c.papel,itens,historico},{headers});}
 if(!mesmaOrigem(req))return jsonError(403,'Origem inválida');
 let raw:unknown;try{raw=await jsonLimitado(req);}catch{return jsonError(400,'Dados inválidos');}
 if(!raw||typeof raw!=='object'||Array.isArray(raw))return jsonError(400,'Dados inválidos');const b=raw as Record<string,unknown>;
 if(!uuid(b.id)||!rev(b.revisao,0)||!rev(b.revisaoOrcamento,1)||typeof b.acao!=='string'||!['propor','confirmar','recusar'].includes(b.acao))return jsonError(400,'Confira os dados');
 const proposta=b.acao==='propor';if(proposta?c.papel!=='PROFISSIONAL':c.papel!=='CLIENTE')return jsonError(403,'Ação não permitida');
 const texto=(v:unknown):v is string=>typeof v==='string'&&v.trim().length>=5&&v.length<=2000;
 if(proposta&&(!texto(b.responsabilidades)||!texto(b.cancelamento)))return jsonError(400,'Informe responsabilidades e condições de cancelamento');
 if(b.aceite!==true)return jsonError(400,'Confirme expressamente sua decisão');
 const rows=await sql`SELECT str_servicos.wc46_acordo(${id}::uuid,${b.id}::uuid,${b.revisao}::integer,${b.revisaoOrcamento}::integer,${b.acao},${proposta?String(b.responsabilidades):null},${proposta?String(b.cancelamento):null}) AS resultado`;
 const r=rows[0]?.resultado;if(r==='OK')return Response.json({codigo:r},{headers});
 return jsonError(r==='NAO_ENCONTRADO'?404:r==='PROIBIDO'?403:r==='INVALIDO'?400:r==='CONFLITO'?409:503,'Acordo não alterado; confira a situação atual.');
 }catch{return jsonError(503,'Acordos temporariamente indisponíveis');}
}
export const GET=atender,POST=atender;

import {sessao} from '@/lib/wizard/session';
import {jsonError} from '@/lib/wizard/security';
import {bancoWizard} from '@/lib/wizard/database';
import {vinculosHabilitados} from '@/lib/wizard/perfil';
import {profissionaisElegiveis} from '@/lib/wizard/profissionais';
import {validar} from '@/lib/wizard/agenda';
import {subtrairOcupados} from '@/lib/wizard/solicitacoes';
const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
export async function GET(req:Request){
 if(!vinculosHabilitados())return jsonError(503,'Consulta indisponível');
 try{const c=await sessao(req);if(!c)return jsonError(401,'Entre com sua conta');if(c.papel!=='CLIENTE'||!c.email_confirmado)return jsonError(403,'Cliente confirmado necessário');
 const p=new URL(req.url).searchParams,id=p.get('id')||'',servico=p.get('servico')||'',data=p.get('data')||'';const d=new Date(data+'T12:00:00Z');
 if(!uuid.test(id)||!uuid.test(servico)||!/^\d{4}-\d{2}-\d{2}$/.test(data)||!Number.isFinite(d.getTime())||d.toISOString().slice(0,10)!==data)return jsonError(400,'Informe profissional, serviço e data válidos');
 const r=await profissionaisElegiveis(String(c.id),id,null,servico);if(!r.permitido)return jsonError(403,'Cadastro ativo necessário');if(!r.profissionais.length)return jsonError(404,'Profissional indisponível');
 const sql=bancoWizard();if(!sql)return jsonError(503,'Consulta indisponível');
 const rows=await sql`SELECT a.revisao,a.janelas,a.bloqueios,a.pausa FROM str_servicos.agendas_profissionais a JOIN str_servicos.profissionais p ON p.conta_id=a.conta_id JOIN str_servicos.contas cp ON cp.id=p.conta_id JOIN str_servicos.candidaturas_profissionais ca ON ca.conta_id=cp.id JOIN str_servicos.profissional_servicos ps ON ps.profissional_id=p.id JOIN str_servicos.servicos s ON s.id=ps.servico_id WHERE p.id=${id}::uuid AND s.id=${servico}::uuid AND s.ativo=true AND p.ativo=true AND p.status_validacao='APROVADO' AND ca.status='APROVADO' AND cp.papel='PROFISSIONAL' AND cp.email_confirmado=true AND EXISTS(SELECT 1 FROM str_servicos.clientes cl JOIN str_servicos.contas cc ON cc.id=cl.conta_id WHERE cc.id=${String(c.id)}::uuid AND cc.papel='CLIENTE' AND cc.email_confirmado=true AND cl.ativo=true)`;
 const a=validar(rows[0]);const hoje=new Intl.DateTimeFormat('sv-SE',{timeZone:'America/Sao_Paulo',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
 const agora=new Intl.DateTimeFormat('en-GB',{timeZone:'America/Sao_Paulo',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).format(new Date());
 const horarios=!a||a.pausa||a.bloqueios.includes(data)||data<hoje?[]:a.janelas.filter(j=>j.dia===d.getUTCDay()&&(data!==hoje||j.inicio>=agora)).map(({inicio,fim})=>({inicio,fim})).sort((x,y)=>x.inicio.localeCompare(y.inicio));
 const ocupados=horarios.length?await sql`SELECT to_char(x.inicio,'HH24:MI') AS inicio,to_char(x.fim,'HH24:MI') AS fim FROM str_servicos.solicitacoes_servico x JOIN str_servicos.profissionais p ON p.conta_id=x.prestador_conta_id WHERE p.id=${id}::uuid AND x.data=${data}::date AND x.status='ACEITA'`:[];
 const livres=subtrairOcupados(horarios,ocupados.map(x=>({inicio:String(x.inicio),fim:String(x.fim)})));
 return Response.json({data,horarios:livres,fuso:'America/Sao_Paulo'},{headers:{'Cache-Control':'private, no-store'}});
 }catch{return jsonError(503,'Consulta indisponível');}
}

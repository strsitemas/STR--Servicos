import {sessao} from '@/lib/wizard/session';
import {jsonError} from '@/lib/wizard/security';
import {bancoWizard} from '@/lib/wizard/database';
import {vinculosHabilitados} from '@/lib/wizard/perfil';
import {mesmaOrigem,jsonLimitado} from '@/lib/wizard/dossie-seguranca';
import {validar,vazia} from '@/lib/wizard/agenda';
const headers={'Cache-Control':'private, no-store'};
async function atender(req:Request){
 if(!vinculosHabilitados())return jsonError(503,'Agenda indisponível');
 try{const c=await sessao(req);if(!c)return jsonError(401,'Entre com sua conta');if(c.papel!=='PROFISSIONAL')return jsonError(403,'Área do prestador');const sql=bancoWizard();if(!sql)return jsonError(503,'Agenda indisponível');
 const id=String(c.id);const admin=await sql`SELECT 1 FROM str_servicos.administradores_str WHERE conta_id=${id}::uuid AND ativo=true`;if(admin.length)return jsonError(403,'Agenda exclusiva do prestador');
 if(req.method==='GET'){const rows=await sql`SELECT revisao,janelas,bloqueios,pausa FROM str_servicos.agendas_profissionais WHERE conta_id=${id}::uuid`;return Response.json({agenda:rows[0]||vazia()},{headers});}
 if(!mesmaOrigem(req))return jsonError(403,'Origem inválida');const a=validar(await jsonLimitado(req));if(!a)return jsonError(400,'Confira os períodos e datas');
 const rows=a.revisao===0?await sql`INSERT INTO str_servicos.agendas_profissionais(conta_id,revisao,janelas,bloqueios,pausa) VALUES(${id}::uuid,1,${JSON.stringify(a.janelas)}::jsonb,${JSON.stringify(a.bloqueios)}::jsonb,${a.pausa}) ON CONFLICT DO NOTHING RETURNING revisao,janelas,bloqueios,pausa`:await sql`UPDATE str_servicos.agendas_profissionais SET revisao=revisao+1,janelas=${JSON.stringify(a.janelas)}::jsonb,bloqueios=${JSON.stringify(a.bloqueios)}::jsonb,pausa=${a.pausa},atualizado_em=now() WHERE conta_id=${id}::uuid AND revisao=${a.revisao} RETURNING revisao,janelas,bloqueios,pausa`;
 if(!rows.length)return jsonError(409,'Agenda alterada; recarregue antes de salvar');return Response.json({agenda:rows[0]},{headers});
 }catch{return jsonError(503,'Agenda temporariamente indisponível');}
}
export const GET=atender,PUT=atender;

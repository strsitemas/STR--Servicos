import {administrador,mesmaOrigem,jsonLimitado} from '@/lib/wizard/dossie-seguranca';
import {bancoWizard} from '@/lib/wizard/database';
import {jsonError} from '@/lib/wizard/security';
import {planoValido} from '@/lib/wizard/planos';
const headers={'Cache-Control':'private, no-store'};
async function atender(req:Request){
 try{const admin=await administrador(req);if(!admin)return jsonError(403,'Acesso exclusivo da administração STR');
 const sql=bancoWizard();if(!sql)return jsonError(503,'Planos indisponíveis');
 if(req.method==='GET'){const planos=await sql`SELECT codigo,preco_centavos,dias,ativo,beneficios,revisao FROM str_servicos.planos_portal WHERE codigo IN ('AVULSO','MENSAL') ORDER BY dias`;return Response.json({planos,cobrancaDisponivel:false},{headers});}
 if(!mesmaOrigem(req))return jsonError(403,'Origem inválida');
 const p=await jsonLimitado(req);if(!planoValido(p))return jsonError(400,'Confira os valores, benefícios e a duração');
 const rows=await sql`WITH anterior AS MATERIALIZED (SELECT * FROM str_servicos.planos_portal WHERE codigo=${p.codigo} AND revisao=${p.revisao} FOR UPDATE),
 novo AS (UPDATE str_servicos.planos_portal t SET preco_centavos=${p.preco_centavos},dias=${p.dias},ativo=${p.ativo},beneficios=${p.beneficios.trim()},revisao=t.revisao+1,atualizado_em=now() FROM anterior a WHERE t.codigo=a.codigo AND t.revisao=a.revisao RETURNING t.*),
 evento AS (INSERT INTO str_servicos.planos_portal_historico(codigo,revisao,ator_conta_id,anterior,novo) SELECT n.codigo,n.revisao,${String(admin.id)}::uuid,to_jsonb(a),to_jsonb(n) FROM novo n JOIN anterior a USING(codigo) RETURNING revisao)
 SELECT n.codigo,n.preco_centavos,n.dias,n.ativo,n.beneficios,n.revisao FROM novo n JOIN evento e USING(revisao)`;
 if(rows.length!==1)return jsonError(409,'Configuração atualizada por outra sessão; recarregue');
 return Response.json({plano:rows[0],cobrancaDisponivel:false},{headers});
 }catch{return jsonError(503,'Não foi possível confirmar a configuração; recarregue antes de repetir');}
}
export const GET=atender,PATCH=atender;

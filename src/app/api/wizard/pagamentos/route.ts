import {sessao} from '@/lib/wizard/session';
import {jsonError} from '@/lib/wizard/security';
import {bancoWizard} from '@/lib/wizard/database';
import {vinculosHabilitados} from '@/lib/wizard/perfil';
import {mesmaOrigem,jsonLimitado} from '@/lib/wizard/dossie-seguranca';
import {uuid} from '@/lib/wizard/solicitacoes';
import {configuracaoStripe,stripe} from '@/lib/wizard/pagamentos';
const headers={'Cache-Control':'private, no-store'};
async function atender(req:Request){
 try{
 const cfg=configuracaoStripe();if(!cfg||!vinculosHabilitados())return jsonError(503,'Pagamentos indisponíveis');
 const c=await sessao(req);if(!c)return jsonError(401,'Entre com sua conta');
 if(!c.email_confirmado||!['CLIENTE','PROFISSIONAL'].includes(c.papel))return jsonError(403,'Perfil confirmado necessário');
 const sql=bancoWizard();if(!sql)return jsonError(503,'Pagamentos indisponíveis');const id=String(c.id);
 if((await sql`SELECT 1 FROM str_servicos.administradores_str WHERE conta_id=${id}::uuid AND ativo`).length)return jsonError(403,'Área exclusiva de usuários');
 if(req.method==='GET')return Response.json({acesso:(await sql`SELECT CASE WHEN bool_or(inicio<=now() AND fim>now()) THEN max(fim) ELSE NULL END AS valido_ate, COALESCE(bool_or(inicio<=now() AND fim>now()),false) AS ativo FROM str_servicos.acessos_pagamentos WHERE conta_id=${id}::uuid`)[0],pagamentos:await sql`SELECT id,plano,preco_centavos,status,criado_em FROM str_servicos.pagamentos_portal WHERE conta_id=${id}::uuid ORDER BY criado_em DESC LIMIT 100`},{headers});
 if(!mesmaOrigem(req))return jsonError(403,'Origem inválida');
 const b=await jsonLimitado(req) as Record<string,unknown>;if(!b||!uuid(b.id)||!['AVULSO','MENSAL'].includes(String(b.plano)))return jsonError(400,'Dados inválidos');
 const plano=String(b.plano), mensal=plano==='MENSAL', price=mensal?process.env.STRIPE_PRICE_MONTHLY:process.env.STRIPE_PRICE_SINGLE;
 if(!price?.startsWith('price_'))return jsonError(503,'Preço indisponível');
 const rows=await sql`SELECT preco_centavos FROM str_servicos.planos_portal WHERE codigo=${plano} AND ativo`;
 if(rows.length!==1)return jsonError(409,'Plano indisponível');const cents=Number(rows[0].preco_centavos);
 const p=await stripe('prices/'+encodeURIComponent(price),cfg.key);
 if(p.livemode!==false||!p.active||p.currency!=='brl'||p.unit_amount!==cents||p.type!==(mensal?'recurring':'one_time')||(mensal&&(p.recurring?.interval!=='month'||p.recurring?.interval_count!==1)))return jsonError(409,'Preço divergente do catálogo');
 await sql`INSERT INTO str_servicos.pagamentos_portal(id,conta_id,plano,preco_centavos,stripe_price) VALUES(${String(b.id)}::uuid,${id}::uuid,${plano},${cents},${price}) ON CONFLICT(id) DO NOTHING`;
 const r=(await sql`SELECT * FROM str_servicos.pagamentos_portal WHERE id=${String(b.id)}::uuid AND conta_id=${id}::uuid`)[0];
 if(!r||r.plano!==plano||r.stripe_price!==price||Number(r.preco_centavos)!==cents||r.status!=='PENDENTE')return jsonError(409,'Solicitação divergente');
 if(Date.now()-new Date(r.criado_em).getTime()>3600000)return jsonError(409,'Solicitação expirada');
 const checkout=r.checkout_id?await stripe('checkout/sessions/'+encodeURIComponent(r.checkout_id),cfg.key):await stripe('checkout/sessions',cfg.key,new URLSearchParams({mode:mensal?'subscription':'payment','line_items[0][price]':price,'line_items[0][quantity]':'1',success_url:cfg.base+'/planos',cancel_url:cfg.base+'/planos','metadata[pagamento_id]':String(b.id),client_reference_id:String(b.id)}),'wc48-'+String(b.id));
 if(checkout.livemode!==false||checkout.status!=='open'||typeof checkout.url!=='string'||new URL(checkout.url).hostname!=='checkout.stripe.com')return jsonError(409,'Checkout indisponível');
 await sql`UPDATE str_servicos.pagamentos_portal SET checkout_id=${checkout.id} WHERE id=${String(b.id)}::uuid AND conta_id=${id}::uuid AND (checkout_id IS NULL OR checkout_id=${checkout.id})`;
 return Response.json({url:checkout.url},{headers});
 }catch{return jsonError(503,'Pagamentos temporariamente indisponíveis');}
}
export const GET=atender,POST=atender;

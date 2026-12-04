import {configuracaoStripe,assinatura,stripe} from '@/lib/wizard/pagamentos';
import {bancoWizard} from '@/lib/wizard/database';
import {uuid} from '@/lib/wizard/solicitacoes';
export async function POST(req:Request){
 try{const cfg=configuracaoStripe();if(!cfg)return new Response(null,{status:503});
 const raw=await req.text();if(raw.length>262144)return new Response(null,{status:413});
 if(!assinatura(raw,req.headers.get('stripe-signature')??'',cfg.secret))return new Response(null,{status:400});
 const e=JSON.parse(raw);if(e.livemode!==false)return new Response(null,{status:400});
 if(!['checkout.session.completed','checkout.session.async_payment_succeeded','checkout.session.expired'].includes(e.type))return new Response(null,{status:200});
 const obj=e.data.object;const id=obj.metadata?.pagamento_id;if(!uuid(id))return new Response(null,{status:200});
 const sql=bancoWizard();if(!sql)return new Response(null,{status:503});
 const r=(await sql`SELECT * FROM str_servicos.pagamentos_portal WHERE id=${id}::uuid`)[0];if(!r||r.checkout_id!==obj.id)return new Response(null,{status:503});
 const s=await stripe('checkout/sessions/'+encodeURIComponent(obj.id)+'?expand[]=line_items',cfg.key);
 if(s.livemode!==false||s.metadata?.pagamento_id!==id||s.currency!=='brl'||s.amount_total!==Number(r.preco_centavos)||s.mode!==(r.plano==='MENSAL'?'subscription':'payment')||s.line_items?.data?.length!==1||s.line_items.data[0].price?.id!==r.stripe_price)return new Response(null,{status:400});
 const status=s.payment_status==='paid'?'PAGO':s.status==='expired'?'EXPIRADO':null;if(!status)return new Response(null,{status:200});
 if(typeof e.id!=='string'||!/^evt_[A-Za-z0-9_]+$/.test(e.id))return new Response(null,{status:400});
 await sql`SELECT str_servicos.wc48_confirmar_pagamento(${id}::uuid,${String(s.id)},${e.id},${String(e.type)},${status})`;
 return new Response(null,{status:200});}catch{return new Response(null,{status:503});}
}

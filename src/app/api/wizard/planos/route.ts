import {configuracaoStripe} from '@/lib/wizard/pagamentos';
import {bancoWizard} from '@/lib/wizard/database';
import {vinculosHabilitados} from '@/lib/wizard/perfil';
import {jsonError} from '@/lib/wizard/security';
const headers={'Cache-Control':'private, no-store'};
export async function GET(){
 if(!vinculosHabilitados())return jsonError(503,'Planos indisponíveis');
 try{const sql=bancoWizard();if(!sql)return jsonError(503,'Planos indisponíveis');
 const planos=await sql`SELECT codigo,preco_centavos,dias,ativo,beneficios FROM str_servicos.planos_portal WHERE codigo IN ('AVULSO','MENSAL') ORDER BY dias`;
 return Response.json({planos,cobrancaDisponivel:!!configuracaoStripe()},{headers});}catch{return jsonError(503,'Planos indisponíveis');}
}

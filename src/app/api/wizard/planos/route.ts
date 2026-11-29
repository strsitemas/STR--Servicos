import {bancoWizard} from '@/lib/wizard/database';
import {vinculosHabilitados} from '@/lib/wizard/perfil';
import {jsonError} from '@/lib/wizard/security';
const headers={'Cache-Control':'private, no-store'};
export async function GET(){
 if(!vinculosHabilitados())return jsonError(503,'Planos indisponíveis');
 try{const sql=bancoWizard();if(!sql)return jsonError(503,'Planos indisponíveis');
 const planos=await sql`SELECT codigo,preco_centavos,dias,ativo,beneficios FROM str_servicos.planos_portal ORDER BY CASE codigo WHEN 'EXPERIMENTAL' THEN 1 WHEN 'AVULSO' THEN 2 ELSE 3 END`;
 return Response.json({planos,cobrancaDisponivel:false},{headers});}catch{return jsonError(503,'Planos indisponíveis');}
}

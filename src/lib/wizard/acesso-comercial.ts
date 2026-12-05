import {bancoWizard} from './database';
import {jsonError} from './security';
// Somente o tomador paga para iniciar contato; pesquisa e histórico ficam livres.
export async function bloquearSemAcesso(contaId:string):Promise<Response|null>{
 const sql=bancoWizard();if(!sql)return jsonError(503,'Acesso indisponível');
 const r=await sql`SELECT EXISTS(SELECT 1 FROM str_servicos.acessos_pagamentos WHERE conta_id=${contaId}::uuid AND inicio<=now() AND fim>now()) AS ativo`;
 if(typeof r[0]?.ativo!=='boolean')return jsonError(503,'Acesso indisponível');
 return r[0].ativo?null:jsonError(402,'Escolha um plano de acesso em /planos');
}

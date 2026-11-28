import {bancoWizard} from "./database";
export async function meusServicos(contaId:string){
 const sql=bancoWizard();if(!sql)throw new Error('Indisponível');
 const rows=await sql`WITH dono AS (SELECT p.id FROM str_servicos.profissionais p JOIN str_servicos.contas c ON c.id=p.conta_id WHERE c.id=${contaId}::uuid AND c.papel='PROFISSIONAL')
 SELECT EXISTS(SELECT 1 FROM dono) AS vinculado,
 COALESCE((SELECT jsonb_agg(jsonb_build_object('id',s.id,'nome',s.nome,'selecionado',EXISTS(SELECT 1 FROM str_servicos.profissional_servicos ps WHERE ps.servico_id=s.id AND ps.profissional_id IN(SELECT id FROM dono))) ORDER BY s.nome,s.id) FROM str_servicos.servicos s WHERE s.ativo=TRUE),'[]'::jsonb) AS servicos`;
 return rows[0];
}
export async function definirMeuServico(contaId:string,servico:string,selecionado:boolean){
 const sql=bancoWizard();if(!sql)throw new Error('Indisponível');
 if(selecionado){
 const rows=await sql`INSERT INTO str_servicos.profissional_servicos(profissional_id,servico_id)
 SELECT p.id,s.id FROM str_servicos.profissionais p JOIN str_servicos.contas c ON c.id=p.conta_id CROSS JOIN str_servicos.servicos s
 WHERE c.id=${contaId}::uuid AND c.papel='PROFISSIONAL' AND s.id=${servico}::uuid AND s.ativo=TRUE
 FOR SHARE OF p,c,s
 ON CONFLICT(profissional_id,servico_id) DO UPDATE SET servico_id=EXCLUDED.servico_id RETURNING servico_id`;
 return rows.length>0;
 }
 const rows=await sql`WITH dono AS (SELECT p.id FROM str_servicos.profissionais p JOIN str_servicos.contas c ON c.id=p.conta_id WHERE c.id=${contaId}::uuid AND c.papel='PROFISSIONAL'),
 removido AS (DELETE FROM str_servicos.profissional_servicos ps USING dono WHERE ps.profissional_id=dono.id AND ps.servico_id=${servico}::uuid RETURNING ps.servico_id)
 SELECT EXISTS(SELECT 1 FROM dono) AS permitido,(SELECT count(*) FROM removido) AS removidos`;
 return rows[0]?.permitido===true;
}

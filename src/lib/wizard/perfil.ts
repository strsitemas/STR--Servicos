import { bancoWizard } from "./database";

export type ContaPerfil = { id: string; papel: string; email_confirmado: boolean };
export function vinculosHabilitados() {
  return process.env.VERCEL_ENV === "preview" && process.env.STR_PROFILE_LINKS_ENABLED === "true";
}
export async function consultarPerfil(conta: ContaPerfil) {
  const sql = bancoWizard();
  if (!sql) return null;
  if (conta.papel === "CLIENTE") {
    const rows = await sql`SELECT id, nome, ativo FROM str_servicos.clientes
      WHERE conta_id = ${conta.id}::uuid LIMIT 1`;
    return rows[0] ?? null;
  }
  if (conta.papel === "PROFISSIONAL") {
    const rows = await sql`SELECT id, nome_exibicao AS nome, cidade, uf, status_validacao, ativo
      FROM str_servicos.profissionais WHERE conta_id = ${conta.id}::uuid LIMIT 1`;
    return rows[0] ?? null;
  }
  return null;
}
export async function vincularPerfil(conta: ContaPerfil) {
  const sql = bancoWizard();
  if (!sql) return null;
  if (conta.papel === "CLIENTE") {
    const rows = await sql`
      INSERT INTO str_servicos.clientes(conta_id, nome, email)
      SELECT id, nome, email FROM str_servicos.contas
      WHERE id = ${conta.id}::uuid AND papel = 'CLIENTE' AND email_confirmado = TRUE
      FOR SHARE
      ON CONFLICT (conta_id) DO UPDATE SET conta_id = EXCLUDED.conta_id
      RETURNING id, nome, ativo`;
    return rows[0] ?? null;
  }
  if (conta.papel === "PROFISSIONAL") {
    const rows = await sql`
      INSERT INTO str_servicos.profissionais(conta_id, nome_exibicao, cidade, uf, status_validacao, ativo)
      SELECT c.id, c.nome, ca.cidade, ca.uf,
        CASE ca.status WHEN 'APROVADO' THEN 'APROVADO' WHEN 'REJEITADO' THEN 'REPROVADO'
          WHEN 'SUSPENSO' THEN 'SUSPENSO' ELSE 'PENDENTE' END,
        ca.status = 'APROVADO' AND c.email_confirmado
      FROM str_servicos.contas c
      JOIN str_servicos.candidaturas_profissionais ca ON ca.conta_id = c.id
      WHERE c.id = ${conta.id}::uuid AND c.papel = 'PROFISSIONAL'
      FOR SHARE OF c, ca
      ON CONFLICT (conta_id) DO UPDATE SET conta_id = EXCLUDED.conta_id
      RETURNING id, nome_exibicao AS nome, cidade, uf, status_validacao, ativo`;
    return rows[0] ?? null;
  }
  return null;
}

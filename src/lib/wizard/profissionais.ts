import { bancoWizard } from "./database";

export type ProfissionalSelecionavel = {
  id: string; nome: string; cidade: string; uf: string;
  apresentacao: string | null; especialidade: string;
};

// Cliente, triagem e contato são conferidos na mesma fotografia do banco.
// O ID publicado é o perfil de profissional, nunca o ID de conta/candidatura.
export async function profissionaisElegiveis(contaId: string, id: string | null, cursor: string | null, servico: string | null = null) {
  const sql = bancoWizard();
  if (!sql) throw new Error("Consulta indisponível");
  const rows = await sql`
    WITH cliente AS (
      SELECT cl.id FROM str_servicos.clientes cl
      JOIN str_servicos.contas c ON c.id = cl.conta_id
      WHERE c.id = ${contaId}::uuid AND c.papel = 'CLIENTE'
        AND c.email_confirmado = TRUE AND cl.ativo = TRUE
    ), elegiveis AS (
      SELECT p.id, p.nome_exibicao AS nome, p.cidade, p.uf, p.apresentacao, ca.especialidade
      FROM str_servicos.profissionais p
      JOIN str_servicos.contas c ON c.id = p.conta_id
      JOIN str_servicos.candidaturas_profissionais ca ON ca.conta_id = c.id
      WHERE EXISTS (SELECT 1 FROM cliente)
        AND p.ativo = TRUE AND p.status_validacao = 'APROVADO'
        AND c.papel = 'PROFISSIONAL' AND c.email_confirmado = TRUE AND ca.status = 'APROVADO'
        AND (${id}::uuid IS NULL OR p.id = ${id}::uuid)
        AND (${cursor}::uuid IS NULL OR p.id > ${cursor}::uuid)
        AND (${servico}::uuid IS NULL OR EXISTS (
          SELECT 1 FROM str_servicos.profissional_servicos ps
          JOIN str_servicos.servicos s ON s.id = ps.servico_id AND s.ativo = TRUE
          WHERE ps.profissional_id = p.id AND s.id = ${servico}::uuid
        ))
      ORDER BY p.id LIMIT 21
    )
    SELECT EXISTS (SELECT 1 FROM cliente) AS permitido,
      COALESCE((SELECT jsonb_agg(to_jsonb(e) ORDER BY e.id) FROM elegiveis e), '[]'::jsonb) AS profissionais`;
  const row = rows[0];
  if (!row || typeof row.permitido !== "boolean" || !Array.isArray(row.profissionais))
    throw new Error("Resposta indisponível");
  return { permitido: row.permitido, profissionais: row.profissionais as ProfissionalSelecionavel[] };
}

import { bancoWizard } from "@/lib/wizard/database";
import { isAdmin, jsonError } from "@/lib/wizard/security";

export async function GET(req: Request) {
  if (!isAdmin(req)) return jsonError(403, "Acesso negado");
  const sql = bancoWizard();
  if (!sql) return jsonError(503, "Indisponível");
  try {
    const rows = await sql`
      SELECT p.id, c.nome, c.email, c.email_confirmado,
             p.cidade, p.uf, p.especialidade, p.status, pr.id AS profissional_id, pr.apresentacao
      FROM str_servicos.candidaturas_profissionais p
      JOIN str_servicos.contas c ON c.id = p.conta_id
      LEFT JOIN str_servicos.profissionais pr ON pr.conta_id = c.id
      ORDER BY p.criado_em DESC LIMIT 100
    `;
    return Response.json({ candidaturas: rows },
      { headers: { "Cache-Control": "private, no-store" } });
  } catch { return jsonError(503, "Consulta indisponível"); }
}

// Aprovação exige ficha/anexos conferidos e identidade individual no painel integrado.
export async function PATCH(req: Request) {
  if (!isAdmin(req)) return jsonError(403, "Acesso negado");
  return jsonError(409, "Use o painel STR para analisar documentos e registrar a decisão");
}

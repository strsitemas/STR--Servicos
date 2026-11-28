import { bancoWizard } from "@/lib/wizard/database";
import { isAdmin, jsonError, lerJson } from "@/lib/wizard/security";

export async function GET(req: Request) {
  if (!isAdmin(req)) return jsonError(403, "Acesso negado");
  const sql = bancoWizard();
  if (!sql) return jsonError(503, "Indisponível");
  try {
    const rows = await sql`
      SELECT p.id, c.nome, c.email, c.email_confirmado,
             p.cidade, p.uf, p.especialidade, p.status
      FROM str_servicos.candidaturas_profissionais p
      JOIN str_servicos.contas c ON c.id = p.conta_id
      ORDER BY p.criado_em DESC LIMIT 100
    `;
    return Response.json({ candidaturas: rows },
      { headers: { "Cache-Control": "private, no-store" } });
  } catch { return jsonError(503, "Consulta indisponível"); }
}

export async function PATCH(req: Request) {
  if (!isAdmin(req)) return jsonError(403, "Acesso negado");
  const sql = bancoWizard();
  if (!sql) return jsonError(503, "Indisponível");
  const body = await lerJson(req);
  const id = body?.id;
  const novoStatus = body?.status;
  if (typeof id !== "string" || !/^[0-9a-f-]{36}$/i.test(id)
      || !["APROVADO", "REJEITADO", "SUSPENSO"].includes(String(novoStatus))) {
    return jsonError(400, "Dados inválidos");
  }
  try {
    // Atualização e auditoria em uma única sentença SQL atômica.
    const rows = await sql`
      WITH atualizada AS (
        UPDATE str_servicos.candidaturas_profissionais
        SET status = ${novoStatus}, analisado_em = now()
        WHERE id = ${id}::uuid AND status IS DISTINCT FROM ${novoStatus}
        RETURNING id
      ), trilha AS (
        INSERT INTO str_servicos.auditoria_aprovacoes
          (candidatura_id, status_novo)
        SELECT id, ${novoStatus} FROM atualizada
        RETURNING candidatura_id
      )
      SELECT candidatura_id FROM trilha
    `;
    if (!rows.length) return jsonError(409, "Candidatura inexistente ou inalterada");
    return Response.json({ atualizado: true },
      { headers: { "Cache-Control": "no-store" } });
  } catch { return jsonError(503, "Atualização indisponível"); }
}

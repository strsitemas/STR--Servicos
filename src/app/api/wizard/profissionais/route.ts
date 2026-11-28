import { bancoWizard } from "@/lib/wizard/database";
import { sessao } from "@/lib/wizard/session";
import { jsonError } from "@/lib/wizard/security";
export async function GET(req: Request) {
  try {
    const user = await sessao(req);
    if (!user || user.papel !== "CLIENTE" || !user.email_confirmado) return jsonError(403, "Cliente com contato confirmado necessário");
    const sql = bancoWizard(); if (!sql) return jsonError(503, "Indisponível");
    const rows = await sql`
      SELECT c.id, c.nome, p.cidade, p.uf, p.especialidade
      FROM str_servicos.candidaturas_profissionais p
      JOIN str_servicos.contas c ON c.id = p.conta_id
      WHERE p.status = 'APROVADO' AND c.email_confirmado = TRUE
      ORDER BY c.nome LIMIT 50`;
    return Response.json({ profissionais: rows }, { headers: { "Cache-Control": "private, no-store" } });
  } catch { return jsonError(503, "Consulta indisponível"); }
}

import { bancoWizard } from "@/lib/wizard/database";
import { hashToken, emailHabilitado } from "@/lib/wizard/email-workflow";
import { jsonError, lerJson } from "@/lib/wizard/security";
export async function POST(req: Request) {
  if (!emailHabilitado()) return jsonError(503, "Funcionalidade não habilitada");
  const data = await lerJson(req);
  const token = data?.token;
  if (typeof token !== "string" || !/^[0-9a-f]{64}$/.test(token)) return jsonError(400, "Token inválido");
  const sql = bancoWizard(); if (!sql) return jsonError(503, "Indisponível");
  try {
    const rows = await sql`
      WITH consumido AS (
        UPDATE str_servicos.tokens_conta SET consumido_em = now()
        WHERE token_hash = ${hashToken(token)} AND finalidade = 'CONFIRMAR_EMAIL'
          AND consumido_em IS NULL AND expira_em > now()
        RETURNING conta_id
      )
      UPDATE str_servicos.contas c SET email_confirmado = true
      FROM consumido WHERE c.id = consumido.conta_id
      RETURNING c.id
    `;
    if (!rows.length) return jsonError(400, "Token inválido ou expirado");
    return Response.json({ confirmado: true }, { headers: { "Cache-Control": "no-store" } });
  } catch { return jsonError(503, "Confirmação indisponível"); }
}

import { bancoWizard } from "@/lib/wizard/database";
import { hashToken, emailHabilitado } from "@/lib/wizard/email-workflow";
import { hashSenha, jsonError, lerJson, senhaForte } from "@/lib/wizard/security";
export async function POST(req: Request) {
  if (!emailHabilitado()) return jsonError(503, "Funcionalidade não habilitada");
  const data = await lerJson(req);
  const token = data?.token;
  const senha = data?.senha;
  if (typeof token !== "string" || !/^[0-9a-f]{64}$/.test(token)
      || typeof senha !== "string" || !senhaForte(senha)) return jsonError(400, "Dados inválidos");
  const sql = bancoWizard(); if (!sql) return jsonError(503, "Indisponível");
  try {
    const novoHash = hashSenha(senha);
    const rows = await sql`
      WITH consumido AS (
        UPDATE str_servicos.tokens_conta SET consumido_em = now()
        WHERE token_hash = ${hashToken(token)} AND finalidade = 'REDEFINIR_SENHA'
          AND consumido_em IS NULL AND expira_em > now()
        RETURNING conta_id
      ), alterada AS (
        UPDATE str_servicos.contas c SET senha_hash = ${novoHash}
        FROM consumido WHERE c.id = consumido.conta_id
        RETURNING c.id
      ), revogadas AS (
        DELETE FROM str_servicos.sessoes s USING alterada
        WHERE s.conta_id = alterada.id RETURNING s.token_hash
      )
      SELECT id FROM alterada
    `;
    if (!rows.length) return jsonError(400, "Token inválido ou expirado");
    return Response.json({ redefinida: true }, { headers: { "Cache-Control": "no-store" } });
  } catch { return jsonError(503, "Redefinição indisponível"); }
}

import { randomBytes, createHash } from "node:crypto";
import { bancoWizard } from "./database";

export type Finalidade = "CONFIRMAR_EMAIL" | "REDEFINIR_SENHA";
export const hashToken = (token: string) => createHash("sha256").update(token).digest("hex");
export const novoToken = () => randomBytes(32).toString("hex");

// Fail-closed: a ativação remota exige configuração de provedor e antiabuso.
export function emailHabilitado(): boolean {
  return process.env.VERCEL_ENV === "preview" && Boolean(baseSegura()) &&
    process.env.STR_EMAIL_WORKFLOWS_ENABLED === "true" &&
    process.env.STR_EMAIL_ANTIABUSE_READY === "true" &&
    process.env.STR_RATE_LIMIT_ENABLED === "true" &&
    (process.env.STR_RATE_LIMIT_SECRET?.length ?? 0) >= 32 &&
    Boolean(process.env.RESEND_API_KEY) &&
    Boolean(process.env.STR_EMAIL_FROM) &&
    Boolean(process.env.STR_PUBLIC_BASE_URL);
}

export function baseSegura(): string | null {
  const expected = process.env.STR_PUBLIC_BASE_URL;
  if (!expected) return null;
  try {
    const u = new URL(expected);
    if (u.protocol !== "https:" || u.username || u.password || u.search || u.hash ||
        u.pathname !== "/" || !u.hostname.endsWith(".vercel.app")) return null;
    return u.origin;
  } catch { return null; }
}

export async function solicitarToken(contaId: string, finalidade: Finalidade,
    email: string): Promise<boolean> {
  if (!emailHabilitado()) return false;
  const base = baseSegura();
  const sql = bancoWizard();
  if (!base || !sql) return false;
  const token = novoToken();
  const digest = hashToken(token);
  // Um token pendente por finalidade a cada 15 minutos, por conta.
  const rows = await sql`
    INSERT INTO str_servicos.tokens_conta(token_hash, conta_id, finalidade, expira_em)
    SELECT ${digest}, ${contaId}::uuid, ${finalidade},
      now() + CASE WHEN ${finalidade} = 'CONFIRMAR_EMAIL'
        THEN interval '24 hours' ELSE interval '30 minutes' END
    WHERE NOT EXISTS (
      SELECT 1 FROM str_servicos.tokens_conta t
      WHERE t.conta_id = ${contaId}::uuid AND t.finalidade = ${finalidade}
        AND t.criado_em > now() - interval '15 minutes'
        AND t.consumido_em IS NULL
    ) RETURNING token_hash
  `;
  if (!rows.length) return true; // resposta neutra; evita enumerar/reenviar
  const route = finalidade === "CONFIRMAR_EMAIL" ? "/wizard/confirmar-email" : "/wizard/redefinir-senha";
  const link = `${base}${route}?token=${encodeURIComponent(token)}`;
  const assunto = finalidade === "CONFIRMAR_EMAIL" ? "Confirme seu e-mail — STR Serviços" : "Recuperação de acesso — STR Serviços";
  const texto = finalidade === "CONFIRMAR_EMAIL"
    ? `Confirme seu contato acessando: ${link}`
    : `Para redefinir sua senha, acesse: ${link}`;
  let ok = false;
  try {
    const response = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: { Authorization: `Bearer ${process.env.RESEND_API_KEY}`,
        "Content-Type": "application/json" },
      body: JSON.stringify({ from: process.env.STR_EMAIL_FROM, to: [email],
        subject: assunto, text: texto }),
      signal: AbortSignal.timeout(10000),
    });
    ok = response.ok;
  } catch { ok = false; }
  if (!ok) {
    await sql`DELETE FROM str_servicos.tokens_conta WHERE token_hash = ${digest}`;
  }
  return ok;
}

import { bancoWizard } from "./database";
import { sha256, token } from "./security";

export const COOKIE = "str_wc_session";
export async function sessao(req: Request) {
  const sql = bancoWizard();
  if (!sql) return null;
  const cookie = req.headers.get("cookie")?.split(";").map((v) => v.trim()).find((v) => v.startsWith(`${COOKIE}=`));
  const raw = cookie?.slice(COOKIE.length + 1);
  if (!raw || !/^[0-9a-f]{64}$/.test(raw)) return null;
  const rows = await sql`
    SELECT c.id, c.nome, c.email, c.papel, c.email_confirmado
    FROM str_servicos.sessoes s
    JOIN str_servicos.contas c ON c.id = s.conta_id
    WHERE s.token_hash = ${sha256(raw)} AND s.expira_em > now()
    LIMIT 1
  `;
  return rows[0] ?? null;
}
export async function abrirSessao(contaId: string) {
  const sql = bancoWizard();
  if (!sql) return null;
  const raw = token();
  await sql`INSERT INTO str_servicos.sessoes (token_hash, conta_id, expira_em)
    VALUES (${sha256(raw)}, ${contaId}::uuid, now() + interval '7 days')`;
  return raw;
}
export function cookieSessao(raw: string) {
  return `${COOKIE}=${raw}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=604800`;
}

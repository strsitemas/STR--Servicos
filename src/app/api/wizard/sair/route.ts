import { bancoWizard } from "@/lib/wizard/database";
import { COOKIE } from "@/lib/wizard/session";
import { sha256, jsonError } from "@/lib/wizard/security";
export async function POST(req: Request) {
  const sql = bancoWizard(); if (!sql) return jsonError(503, "Indisponível");
  const entry = req.headers.get("cookie")?.split(";").map(v => v.trim()).find(v => v.startsWith(`${COOKIE}=`));
  const raw = entry?.slice(COOKIE.length + 1);
  if (raw && /^[0-9a-f]{64}$/.test(raw)) {
    try { await sql`DELETE FROM str_servicos.sessoes WHERE token_hash = ${sha256(raw)}`; }
    catch { return jsonError(503, "Não foi possível encerrar a sessão"); }
  }
  return new Response(JSON.stringify({ saiu: true }), { status: 200, headers: { "Content-Type": "application/json", "Cache-Control": "no-store", "Set-Cookie": `${COOKIE}=; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=0` } });
}

import { bancoWizard } from "@/lib/wizard/database";
import { limitarTentativas } from "@/lib/wizard/rate-limit";
import { abrirSessao, cookieSessao } from "@/lib/wizard/session";
import { conferirSenha, jsonError, lerJson, texto } from "@/lib/wizard/security";
export async function POST(req: Request) {
  const sql = bancoWizard(); if (!sql) return jsonError(503, "Login indisponível");
  const data = await lerJson(req); if (!data) return jsonError(400, "Dados inválidos");
  const email = texto(data.email, 254)?.toLowerCase();
  const senha = data.senha;
  if (!email || typeof senha !== "string" || senha.length > 128) return jsonError(400, "Dados inválidos");
  const bloqueio = await limitarTentativas(req, "LOGIN", email);
  if (bloqueio) return bloqueio;
  try {
    const rows = await sql`SELECT id, senha_hash, papel, email_confirmado FROM str_servicos.contas WHERE lower(email) = ${email} LIMIT 1`;
    const user = rows[0];
    if (!user || !conferirSenha(senha, String(user.senha_hash))) return jsonError(401, "Credenciais inválidas");
    const raw = await abrirSessao(String(user.id));
    if (!raw) return jsonError(503, "Sessão indisponível");
    return new Response(JSON.stringify({ autenticado: true, papel: user.papel, emailConfirmado: user.email_confirmado }), {
      status: 200, headers: { "Content-Type": "application/json", "Cache-Control": "no-store", "Set-Cookie": cookieSessao(raw) }
    });
  } catch { return jsonError(503, "Login indisponível"); }
}

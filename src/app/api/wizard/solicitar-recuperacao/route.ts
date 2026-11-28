import { bancoWizard } from "@/lib/wizard/database";
import { limitarTentativas } from "@/lib/wizard/rate-limit";
import { solicitarToken, emailHabilitado } from "@/lib/wizard/email-workflow";
import { jsonError, lerJson, texto } from "@/lib/wizard/security";
export async function POST(req: Request) {
  if (!emailHabilitado()) return jsonError(503, "Funcionalidade não habilitada");
  const data = await lerJson(req);
  const email = texto(data?.email, 254)?.toLowerCase();
  if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return jsonError(400, "Dados inválidos");
  const bloqueio = await limitarTentativas(req, "RECUPERACAO", email);
  if (bloqueio) return bloqueio;
  const neutra = () => Response.json({ mensagem: "Se houver conta elegível, enviaremos instruções" },
    { headers: { "Cache-Control": "no-store" } });
  const sql = bancoWizard(); if (!sql) return jsonError(503, "Indisponível");
  try {
    const rows = await sql`SELECT id FROM str_servicos.contas WHERE lower(email) = ${email} LIMIT 1`;
    if (rows.length) await solicitarToken(String(rows[0].id), "REDEFINIR_SENHA", email);
    return neutra();
  } catch { return neutra(); }
}

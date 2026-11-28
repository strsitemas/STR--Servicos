import { sessao } from "@/lib/wizard/session";
import { limitarTentativas } from "@/lib/wizard/rate-limit";
import { solicitarToken, emailHabilitado } from "@/lib/wizard/email-workflow";
import { jsonError } from "@/lib/wizard/security";
export async function POST(req: Request) {
  if (!emailHabilitado()) return jsonError(503, "Funcionalidade não habilitada");
  try {
    const conta = await sessao(req);
    if (!conta) return jsonError(401, "Não autenticado");
    const bloqueio = await limitarTentativas(req, "CONFIRMACAO", String(conta.id));
    if (bloqueio) return bloqueio;
    if (conta.email_confirmado) return Response.json({ mensagem: "Contato já confirmado" });
    const ok = await solicitarToken(String(conta.id), "CONFIRMAR_EMAIL", String(conta.email));
    if (!ok) return jsonError(503, "Envio indisponível");
    return Response.json({ mensagem: "Se permitido, o e-mail será enviado" },
      { headers: { "Cache-Control": "no-store" } });
  } catch { return jsonError(503, "Solicitação indisponível"); }
}

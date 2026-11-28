import { sessao } from "@/lib/wizard/session";
import { jsonError } from "@/lib/wizard/security";
import { consultarPerfil, vincularPerfil, vinculosHabilitados, type ContaPerfil } from "@/lib/wizard/perfil";

async function atender(req: Request, criar: boolean) {
  if (!vinculosHabilitados()) return jsonError(503, "Cadastro temporariamente indisponível");
  try {
    const user = await sessao(req);
    if (!user) return jsonError(401, "Entre com sua conta");
    if (!["CLIENTE", "PROFISSIONAL"].includes(String(user.papel))) return jsonError(403, "Perfil não permitido");
    if (criar && user.papel === "CLIENTE" && !user.email_confirmado)
      return jsonError(403, "Confirme seu e-mail para completar o cadastro");
    const conta: ContaPerfil = { id: String(user.id), papel: String(user.papel), email_confirmado: Boolean(user.email_confirmado) };
    // Identidade e papel vêm exclusivamente da sessão, nunca do corpo/URL.
    const perfil = criar ? await vincularPerfil(conta) : await consultarPerfil(conta);
    if (!perfil) return jsonError(criar ? 409 : 404,
      criar ? "Cadastro precisa de conferência pela STR" : "Cadastro ainda não vinculado");
    return Response.json({ tipo: conta.papel, perfil }, { headers: { "Cache-Control": "private, no-store" } });
  } catch (error) {
    if (error && typeof error === "object" && "code" in error && error.code === "23505")
      return jsonError(409, "Cadastro existente precisa de conferência pela STR");
    return jsonError(503, "Cadastro temporariamente indisponível");
  }
}
export async function GET(req: Request) { return atender(req, false); }
export async function POST(req: Request) { return atender(req, true); }

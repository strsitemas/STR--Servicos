import { sessao } from "@/lib/wizard/session";
import { jsonError } from "@/lib/wizard/security";
import { vinculosHabilitados } from "@/lib/wizard/perfil";
import { profissionaisElegiveis } from "@/lib/wizard/profissionais";
const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
export async function GET(req: Request) {
  if (!vinculosHabilitados()) return jsonError(503, "Consulta temporariamente indisponível");
  try {
    const user = await sessao(req);
    if (!user) return jsonError(401, "Entre com sua conta");
    if (user.papel !== "CLIENTE" || !user.email_confirmado)
      return jsonError(403, "Cliente com contato confirmado necessário");
    const params = new URL(req.url).searchParams;
    const id = params.get("id"), cursor = params.get("cursor"), servico = params.get("servico");
    if (params.getAll("servico").length > 1 || (servico !== null && !uuid.test(servico)) || params.getAll("id").length > 1 || params.getAll("cursor").length > 1 ||
        (id !== null && !uuid.test(id)) || (cursor !== null && !uuid.test(cursor)) || (id && cursor))
      return jsonError(400, "Identificador de profissional inválido");
    const resultado = servico ? await profissionaisElegiveis(String(user.id), id, cursor, servico) : await profissionaisElegiveis(String(user.id), id, cursor);
    if (!resultado.permitido) return jsonError(403, "Complete e mantenha ativo seu cadastro de cliente");
    const headers = { "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff" };
    if (id) {
      if (!resultado.profissionais.length) return jsonError(404, "Profissional indisponível para seleção");
      return Response.json({ profissional: resultado.profissionais[0] }, { headers });
    }
    const profissionais = resultado.profissionais.slice(0, 20);
    return Response.json({ profissionais, proximoCursor: resultado.profissionais.length > 20 ? profissionais.at(-1)!.id : null }, { headers });
  } catch { return jsonError(503, "Consulta temporariamente indisponível"); }
}

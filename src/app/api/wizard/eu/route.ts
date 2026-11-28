import { sessao } from "@/lib/wizard/session";
import { jsonError } from "@/lib/wizard/security";
export async function GET(req: Request) {
  try {
    const user = await sessao(req);
    if (!user) return jsonError(401, "Sessão necessária");
    return Response.json({ conta: user }, { headers: { "Cache-Control": "private, no-store" } });
  } catch { return jsonError(503, "Consulta indisponível"); }
}

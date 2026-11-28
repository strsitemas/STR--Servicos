import { createHmac } from "node:crypto";
import { bancoWizard } from "./database";
import { jsonError } from "./security";

type Operacao = "CADASTRO" | "LOGIN" | "CONFIRMACAO" | "RECUPERACAO";
const LIMITE: Record<Operacao, number> = {
  CADASTRO: 5, LOGIN: 10, CONFIRMACAO: 5, RECUPERACAO: 5,
};
const JANELA_SEGUNDOS = 900;

// Sem o gate habilitado, não altera as rotas já homologadas.
// A operação de e-mail continua fechada por outro gate.
export async function limitarTentativas(
  req: Request, operacao: Operacao, identidade: string
): Promise<Response | null> {
  if (process.env.STR_RATE_LIMIT_ENABLED !== "true") return null;
  const segredo = process.env.STR_RATE_LIMIT_SECRET || "";
  if (process.env.VERCEL_ENV !== "preview" || segredo.length < 32)
    return jsonError(503, "Proteção temporariamente indisponível");

  // x-vercel-forwarded-for é fornecido pela borda da Vercel; não confiar
  // em cabeçalho X-Client-IP arbitrário informado pelo visitante.
  const ip = req.headers.get("x-vercel-forwarded-for")?.split(",")[0]?.trim();
  if (!ip || ip.length > 80)
    return jsonError(503, "Proteção temporariamente indisponível");
  const normalizado = identidade.trim().toLowerCase().slice(0, 254);
  const digest = (valor: string) => createHmac("sha256", segredo).update(valor).digest("hex");
  const sql = bancoWizard();
  if (!sql) return jsonError(503, "Proteção temporariamente indisponível");
  const janela = Math.floor(Date.now() / (JANELA_SEGUNDOS * 1000));
  const chaveIp = digest(`ip:${operacao}:${ip}`);
  const chaveConta = digest(`identidade:${operacao}:${normalizado}`);
  try {
    // Um statement único: atualizações concorrentes são serializadas
    // pelo índice PRIMARY KEY de cada chave+janela.
    const rows = await sql`
      WITH entradas AS (
        SELECT ${chaveIp}::char(64) AS chave_hash, ${janela}::bigint AS janela
        UNION ALL
        SELECT ${chaveConta}::char(64), ${janela}::bigint
      ), contagem AS (
        INSERT INTO str_servicos.limites_requisicoes(chave_hash, janela, total)
        SELECT chave_hash, janela, 1 FROM entradas
        ON CONFLICT (chave_hash, janela)
        DO UPDATE SET total = str_servicos.limites_requisicoes.total + 1,
                      atualizado_em = now()
        RETURNING chave_hash, total
      )
      SELECT MAX(CASE WHEN chave_hash = ${chaveIp}::char(64) THEN total END) AS ip_total,
             MAX(CASE WHEN chave_hash = ${chaveConta}::char(64) THEN total END) AS conta_total
      FROM contagem
    `;
    const ipTotal = Number(rows[0]?.ip_total ?? 999999);
    const contaTotal = Number(rows[0]?.conta_total ?? 999999);
    if (ipTotal > 30 || contaTotal > LIMITE[operacao])
      return Response.json({ erro: "Muitas tentativas; tente mais tarde" },
        { status: 429, headers: { "Retry-After": "900", "Cache-Control": "no-store" } });
    return null;
  } catch {
    return jsonError(503, "Proteção temporariamente indisponível");
  }
}

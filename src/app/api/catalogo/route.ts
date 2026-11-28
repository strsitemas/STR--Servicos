import { bancoWizard } from "@/lib/wizard/database";
export async function GET() {
  const headers = { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" };
  try {
    const sql = bancoWizard();
    if (!sql) return Response.json({erro:"Catálogo temporariamente indisponível"},{status:503,headers});
    const servicos = await sql`SELECT id, nome, descricao FROM str_servicos.servicos WHERE ativo = TRUE ORDER BY nome, id LIMIT 100`;
    // O catálogo é público. Dados de profissionais ficam na seleção autenticada.
    return Response.json({servicos,profissionais:[]},{headers});
  } catch { return Response.json({erro:"Catálogo temporariamente indisponível"},{status:503,headers}); }
}

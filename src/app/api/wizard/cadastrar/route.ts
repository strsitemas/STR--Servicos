import { bancoWizard } from "@/lib/wizard/database";
import { limitarTentativas } from "@/lib/wizard/rate-limit";
import { hashSenha, jsonError, lerJson, senhaForte, texto } from "@/lib/wizard/security";

export async function POST(req: Request) {
  const sql = bancoWizard();
  if (!sql) return jsonError(503, "Cadastro indisponível fora da homologação");
  const data = await lerJson(req);
  if (!data) return jsonError(400, "JSON inválido ou excessivo");
  const nome = texto(data.nome, 160);
  const email = texto(data.email, 254)?.toLowerCase();
  const senha = data.senha;
  const papel = data.papel;
  if (!nome || nome.length < 2 || !email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)
      || typeof senha !== "string" || !senhaForte(senha)
      || !["CLIENTE", "PROFISSIONAL"].includes(String(papel))) {
    return jsonError(400, "Dados inválidos");
  }
  const cidade = texto(data.cidade, 120);
  const uf = texto(data.uf, 2)?.toUpperCase();
  const especialidade = texto(data.especialidade, 160);
  if (papel === "PROFISSIONAL" && (!cidade || !uf || !/^[A-Z]{2}$/.test(uf) || !especialidade)) {
    return jsonError(400, "Dados profissionais inválidos");
  }
  const bloqueio = await limitarTentativas(req, "CADASTRO", email);
  if (bloqueio) return bloqueio;
  try {
    // Uma única sentença SQL: cria conta e candidatura como uma operação atômica.
    // Não deixa conta órfã quando a gravação da candidatura falhar.
    const senhaHash = hashSenha(senha);
    if (papel === "PROFISSIONAL") {
      const rows = await sql`
        WITH nova_conta AS (
          INSERT INTO str_servicos.contas (nome, email, senha_hash, papel)
          VALUES (${nome}, ${email}, ${senhaHash}, 'PROFISSIONAL')
          ON CONFLICT DO NOTHING RETURNING id
        ), candidatura AS (
          INSERT INTO str_servicos.candidaturas_profissionais
            (conta_id, cidade, uf, especialidade)
          SELECT id, ${cidade}, ${uf}, ${especialidade} FROM nova_conta
          RETURNING id
        )
        SELECT id FROM candidatura
      `;
      if (!rows.length) return jsonError(409, "Cadastro existente");
    } else {
      const rows = await sql`
        INSERT INTO str_servicos.contas (nome, email, senha_hash, papel)
        VALUES (${nome}, ${email}, ${senhaHash}, 'CLIENTE')
        ON CONFLICT DO NOTHING RETURNING id
      `;
      if (!rows.length) return jsonError(409, "Cadastro existente");
    }
    // Não liberar acesso ao catálogo até a confirmação de e-mail ser implementada.
    return Response.json(
      { criado: true, status: "AGUARDANDO_CONFIRMACAO",
        mensagem: "Conta criada; confirmação de contato pendente" },
      { status: 201, headers: { "Cache-Control": "no-store" } }
    );
  } catch {
    return jsonError(503, "Cadastro temporariamente indisponível");
  }
}

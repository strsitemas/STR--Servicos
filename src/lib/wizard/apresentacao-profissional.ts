import { bancoWizard } from "./database";
import { sha256 } from "./security";
type Registro = {id: string; apresentacao: string | null};
function publicar(row: Registro) {
  return {id: String(row.id), apresentacao: row.apresentacao ?? "", revisao: sha256(row.apresentacao ?? "")};
}
export async function minhaApresentacao(contaId: string) {
  const sql = bancoWizard(); if (!sql) throw new Error("Indisponível");
  const rows = await sql`SELECT p.id, p.apresentacao FROM str_servicos.profissionais p
    JOIN str_servicos.contas c ON c.id = p.conta_id
    WHERE c.id = ${contaId}::uuid AND c.papel = 'PROFISSIONAL' LIMIT 1`;
  return rows[0] ? publicar(rows[0] as Registro) : null;
}
export async function salvarApresentacao(contaId: string, texto: string, revisao: string) {
  const sql = bancoWizard(); if (!sql) throw new Error("Indisponível");
  const current = await sql`SELECT p.id, p.apresentacao FROM str_servicos.profissionais p
    JOIN str_servicos.contas c ON c.id = p.conta_id
    WHERE c.id = ${contaId}::uuid AND c.papel = 'PROFISSIONAL' LIMIT 1`;
  if (!current[0]) return {status: "ausente" as const};
  const before = current[0] as Registro;
  if (sha256(before.apresentacao ?? "") !== revisao) return {status: "conflito" as const};
  // A condição no próprio UPDATE impede sobrescrever uma edição concorrente após a leitura.
  const rows = await sql`UPDATE str_servicos.profissionais p
    SET apresentacao = NULLIF(${texto}::text, ''), atualizado_em = now()
    FROM str_servicos.contas c
    WHERE p.conta_id = c.id AND c.id = ${contaId}::uuid AND c.papel = 'PROFISSIONAL'
      AND p.id = ${before.id}::uuid AND p.apresentacao IS NOT DISTINCT FROM ${before.apresentacao}::text
    RETURNING p.id, p.apresentacao`;
  return rows[0] ? {status: "salvo" as const, perfil: publicar(rows[0] as Registro)} : {status: "conflito" as const};
}
